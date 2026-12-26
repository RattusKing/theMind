"""The talk node: a ready-made voice loop for a robot that has none.

    ros2 run themind_ros talk --ros-args -p model_base_url:=http://localhost:11434/v1 \\
        -p model:=llama3.2 -p persona:="You are Pip, a small, curious house robot."

Your speech-to-text says what it heard on /themind/heard (or the perception
node does). The bridge answers with the mind's context. This node puts your
persona and that context in front of your model, and publishes the reply:

    /themind/say     the words to say, plain text, for your text-to-speech
    /themind/said    the same words, for the mind to learn from the exchange

When the mind has something it would bring up first (/themind/reach, only
with exactly one person in the room), it writes that too, and says it.

The timing a person has without thinking about it:

- In a room with others, it answers when it is named, or when the person it
  just spoke with goes on talking to it; what people say to each other is
  theirs.
- Someone speaking while it is still talking cuts it off: it publishes
  /themind/stop {"reason": "interrupted"} for your text-to-speech to stop,
  and drops what it was about to say. Told to stop ("stop", "be quiet"), it
  says nothing (the bridge publishes /themind/stop).
- With `stream` on, it starts speaking at the end of the first sentence,
  publishing each on /themind/say as the model writes it.
- With voice activity on `voice_activity_topic` (std_msgs/Bool, true while
  someone is talking), it says a small "Mm-hm." on /themind/ack now and then
  while the one person it is talking with goes on.
- Just before each line it publishes how to say it on /themind/voice_style:
  {"volume": "soft"|"normal", "pace": "slow"|"normal", "tone", "why"}: a hush
  at night, gentler for someone upset, calm when something is wrong.

Parameters: `model_base_url` and `model` (an OpenAI-compatible endpoint, as
the bridge takes; the key, if any, from THEMIND_MODEL_KEY or OPENAI_API_KEY),
`persona` or `persona_file` (who the robot is: yours, never the mind's),
`name` (the robot's own name, for knowing when it is spoken to; read from
"You are Pip, ..." in the persona if not given), `say_topic`, `speak_first`
(default true), `stream` (default false), `voice_activity_topic`
(/speech/active), `ack_topic` (/themind/ack), `max_tokens`, `history_turns`,
`history_seconds` and `timeout_seconds`.

It speaks; it never moves anything. One reply at a time, in the order things
were heard, off the executor so the robot's other topics keep flowing.
"""
import json
import os
import queue
import threading

import rclpy
from rclpy.executors import ExternalShutdownException
from std_msgs.msg import Bool, String

from .sturdy import SturdyNode
from .talking import Talk, Turns, openai_chat, openai_chat_stream

PARAMS = (("model_base_url", ""), ("model", ""), ("persona", ""), ("persona_file", ""),
          ("name", ""), ("say_topic", "themind/say"), ("speak_first", True), ("stream", False),
          ("voice_activity_topic", "speech/active"), ("ack_topic", "themind/ack"),
          ("max_tokens", 200), ("history_turns", 6), ("history_seconds", 600.0),
          ("timeout_seconds", 60.0))


class TalkNode(SturdyNode):
    def __init__(self):
        super().__init__("themind_talk")
        p = self.settings(PARAMS)
        persona = p["persona"] or ""
        if p["persona_file"]:
            with open(os.path.expanduser(p["persona_file"]), encoding="utf-8") as f:
                persona = f.read()
        self.talk = None
        self.jobs = queue.Queue()
        self.lock = threading.RLock()
        self.turns = Turns(name=p["name"] or Turns.name_from(persona))
        self.cut = 0   # bumped whenever it is cut off: a reply under way stops there
        self.say_pub = self.create_publisher(String, p["say_topic"] or "themind/say", 10)
        self.said_pub = self.create_publisher(String, "themind/said", 10)
        self.stop_pub = self.create_publisher(String, "themind/stop", 10)
        self.ack_pub = self.create_publisher(String, p["ack_topic"] or "themind/ack", 10)
        self.style_pub = self.create_publisher(String, "themind/voice_style", 10)
        if not (p["model_base_url"] and p["model"]):
            self.get_logger().warning("no model: set model_base_url and model (a local Ollama "
                                      "is http://localhost:11434/v1). Not talking.")
            return
        self.talk = Talk(openai_chat(p["model_base_url"], p["model"],
                                     float(p["timeout_seconds"])),
                         persona=persona, history_turns=int(p["history_turns"]),
                         history_seconds=float(p["history_seconds"]),
                         max_tokens=int(p["max_tokens"]))
        self.stream = openai_chat_stream(p["model_base_url"], p["model"],
                                         float(p["timeout_seconds"])) if p["stream"] else None
        self.create_subscription(String, "themind/context", self._on_context, 10)
        self.create_subscription(String, "themind/stop", self._on_stop, 10)
        if p["voice_activity_topic"]:
            self.create_subscription(Bool, p["voice_activity_topic"], self._on_voice, 10)
        if p["speak_first"]:
            self.create_subscription(String, "themind/reach", self._on_reach, 10)
        self.worker = threading.Thread(target=self._work, daemon=True)
        self.worker.start()
        self.get_logger().info("theMind's voice is ready (model %s%s%s%s)" % (
            p["model"], "; persona set" if persona else "; no persona given",
            "; answers to %s" % self.turns.name if self.turns.name else "",
            "; streaming" if self.stream else ""))

    def _now(self):
        return self.steady(self.get_clock().now().nanoseconds / 1e9)

    def _on_context(self, msg):
        try:
            data = json.loads(msg.data)
        except Exception:
            return
        if not isinstance(data, dict):
            return
        t = self._now()
        with self.lock:
            if self.turns.interrupt(t):   # someone spoke over it: it stops and listens
                known = not data.get("stop") and (data.get("who") or not data.get("strangers"))
                self._cut_off("interrupted", who=data.get("who"), too_soon=self.turns.too_soon,
                              known=bool(known))
            if data.get("stop"):
                self._drop()   # told to stop (the bridge already said so on /themind/stop)
                return
            if not data.get("introduced") and not self.turns.addressed(
                    data.get("heard"), data.get("who"), data.get("present"),
                    data.get("strangers"), t, outside=bool(data.get("outside"))):
                self.get_logger().info("that wasn't to me")   # nor for a log file to keep
                return
        self.jobs.put(("reply", data))

    def _on_stop(self, msg):
        try:
            reason = json.loads(msg.data).get("reason")
        except Exception:
            reason = None
        if reason == "interrupted":
            return   # its own, published when it was talked over: what follows still gets an answer
        with self.lock:
            self.turns.until = None
            self._drop()

    def _cut_off(self, reason, **more):
        self._drop()
        out = String()
        out.data = json.dumps(dict({"reason": reason}, **more), ensure_ascii=False)
        self.stop_pub.publish(out)

    def _drop(self):
        """Whatever it was about to say, it doesn't."""
        self.cut += 1
        try:
            while True:
                self.jobs.get_nowait()
        except queue.Empty:
            pass

    def _on_voice(self, msg):
        with self.lock:
            ack = self.turns.listening(bool(msg.data), self._now(), alone=True)
        if ack:
            out = String()
            out.data = ack
            self.ack_pub.publish(out)

    def _on_reach(self, msg):
        try:
            self.jobs.put(("opener", json.loads(msg.data)))
        except Exception:
            pass

    def _work(self):
        while True:
            kind, data = self.jobs.get()
            if kind == "stop":
                return
            try:
                self._answer(kind, data)
            except Exception as e:
                self.get_logger().warning("could not answer: %s" % e)

    def _speak(self, text, who, style=None):
        with self.lock:
            self.turns.speaking(text, self._now(), who)
        if isinstance(style, dict):   # how to say it, just before it is said
            st = String()
            st.data = json.dumps(style, ensure_ascii=False)
            self.style_pub.publish(st)
        out = String()
        out.data = text
        self.say_pub.publish(out)

    def _answer(self, kind, data):
        cut = self.cut
        if kind == "reply" and self.stream is not None:
            spoken = []
            for sentence in self.talk.reply_stream(data, self._now(), self.stream):
                if self.cut != cut:
                    break   # cut off: the rest goes unsaid
                self._speak(sentence, data.get("who"), data.get("style"))
                spoken.append(sentence)
            text = " ".join(spoken)
            if not text:
                if self.talk.last_error:
                    self.get_logger().warning("the model did not answer: %s"
                                              % self.talk.last_error)
                    self.talk.last_error = None
                return None
            back = String()
            back.data = json.dumps({"text": text}, ensure_ascii=False)
            self.said_pub.publish(back)
            self.get_logger().info("said something (%d words)" % len(text.split()))
            return text
        if kind == "reply":
            text = self.talk.reply(data, self._now())
            said = {"text": text}
        else:
            text = self.talk.opener(data, self._now())
            said = {"text": text, "reach_id": data.get("id")}
        if self.cut != cut:
            return None   # told to stop, or cut off, while it was thinking
        if not text:
            if self.talk.last_error:
                self.get_logger().warning("the model did not answer: %s" % self.talk.last_error)
                self.talk.last_error = None
            return None
        self._speak(text, data.get("who"), data.get("style"))
        back = String()
        back.data = json.dumps(said, ensure_ascii=False)
        self.said_pub.publish(back)
        self.get_logger().info("said something (%d words)" % len(text.split()))
        return text

    def destroy_node(self):
        self.jobs.put(("stop", None))
        return super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = TalkNode()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    except Exception:
        if rclpy.ok():
            raise
    finally:
        try:
            node.destroy_node()
            if rclpy.ok():
                rclpy.shutdown()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
