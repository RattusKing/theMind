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

Parameters: `model_base_url` and `model` (an OpenAI-compatible endpoint, as
the bridge takes; the key, if any, from THEMIND_MODEL_KEY or OPENAI_API_KEY),
`persona` or `persona_file` (who the robot is: yours, never the mind's),
`say_topic`, `speak_first` (default true), `max_tokens`, `history_turns`,
`history_seconds` and `timeout_seconds`.

It speaks; it never moves anything. One reply at a time, in the order things
were heard, off the executor so the robot's other topics keep flowing.
"""
import json
import queue
import threading

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import String

from .talking import Talk, openai_chat

PARAMS = (("model_base_url", ""), ("model", ""), ("persona", ""), ("persona_file", ""),
          ("say_topic", "/themind/say"), ("speak_first", True), ("max_tokens", 200),
          ("history_turns", 6), ("history_seconds", 600.0), ("timeout_seconds", 60.0))


class TalkNode(Node):
    def __init__(self):
        super().__init__("themind_talk")
        p = {name: self.declare_parameter(name, default).value for name, default in PARAMS}
        persona = p["persona"] or ""
        if p["persona_file"]:
            with open(p["persona_file"], encoding="utf-8") as f:
                persona = f.read()
        self.talk = None
        self.jobs = queue.Queue()
        self.say_pub = self.create_publisher(String, p["say_topic"] or "/themind/say", 10)
        self.said_pub = self.create_publisher(String, "/themind/said", 10)
        if not (p["model_base_url"] and p["model"]):
            self.get_logger().warning("no model: set model_base_url and model (a local Ollama "
                                      "is http://localhost:11434/v1). Not talking.")
            return
        self.talk = Talk(openai_chat(p["model_base_url"], p["model"],
                                     float(p["timeout_seconds"])),
                         persona=persona, history_turns=int(p["history_turns"]),
                         history_seconds=float(p["history_seconds"]),
                         max_tokens=int(p["max_tokens"]))
        self.create_subscription(String, "/themind/context", self._on_context, 10)
        if p["speak_first"]:
            self.create_subscription(String, "/themind/reach", self._on_reach, 10)
        self.worker = threading.Thread(target=self._work, daemon=True)
        self.worker.start()
        self.get_logger().info("theMind's voice is ready (model %s%s)" % (
            p["model"], "; persona set" if persona else "; no persona given"))

    def _now(self):
        return self.get_clock().now().nanoseconds / 1e9

    def _on_context(self, msg):
        try:
            self.jobs.put(("reply", json.loads(msg.data)))
        except Exception:
            pass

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

    def _answer(self, kind, data):
        if kind == "reply":
            text = self.talk.reply(data, self._now())
            said = {"text": text}
        else:
            text = self.talk.opener(data, self._now())
            said = {"text": text, "reach_id": data.get("id")}
        if not text:
            if self.talk.last_error:
                self.get_logger().warning("the model did not answer: %s" % self.talk.last_error)
                self.talk.last_error = None
            return None
        out = String()
        out.data = text
        self.say_pub.publish(out)
        back = String()
        back.data = json.dumps(said, ensure_ascii=False)
        self.said_pub.publish(back)
        self.get_logger().info("said: %s" % text)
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
