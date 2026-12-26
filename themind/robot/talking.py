"""The talking loop: what was heard, the mind's context, your model, words
to say out loud.

The bridge hands a robot's dialogue the mind's context and leaves the
talking to it. This is a dialogue, ready-made, for a robot that has none:
it puts your persona and the mind's context in front of your model, keeps
the last few turns with each person, and turns what the model writes into
something a voice can say (no lists, no markdown, no emoji, no stage
directions). It knows nothing about ROS: the ROS 2 package's `talk.py` is the node around
it, and `themind.robot.RobotMind` uses it directly.

The persona is yours, and so is the model: the mind supplies the inside,
never the character. Nothing here moves anything; it only speaks.
"""
import json
import os
import re
import urllib.request

VOICE = (
    "You are speaking out loud, through a robot's voice, to someone in the room with you. "
    "Talk the way a person talks: usually one to three short sentences, plain words. No "
    "lists, no headings, no markdown, no emoji, no stage directions, nothing in brackets, "
    "and never describe your own actions; just say what you would say."
)

_EMOJI = re.compile(
    "[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF\U00002B00-\U00002BFF"
    "️‍]+")
_STARRED = re.compile(r"(?<![\w*])\*([^*\n]{1,80})\*(?![\w*])|(?<!\w)_([^_\n]{1,80})_(?!\w)")
_DIRECTION_WORD = re.compile(
    r"^(?:laugh|sigh|smil|paus|grin|nod|chuckl|whisper|giggl|beep|wav|shrug|blink|tilt|lean|"
    r"look|glanc|gestur|clear|hum|wink|turn|point|soft|quiet|gentl|warm|excited|happ|sad)\w*$",
    re.I)
_BRACKETS = re.compile(r"\[[^\]\n]{0,120}\]")
_PAREN = re.compile(r"\(([^()\n]{1,40})\)")
_LABEL = re.compile(r"^\s*(?:assistant|robot|ai|me|reply|response)\s*:\s*", re.I)


def for_voice(text, limit=600):
    """What a model wrote, as something a voice can say."""
    text = str(text or "").replace("\r", "")
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = _LABEL.sub("", text.strip())
    text = re.sub(r"\*\*(.+?)\*\*|__(.+?)__", lambda m: m.group(1) or m.group(2), text)
    text = _STARRED.sub(_starred, text)                 # *smiles* goes; *so* stays, as so
    text = _BRACKETS.sub(" ", text)                     # [laughs]
    text = _PAREN.sub(lambda m: " " if _direction(m.group(1)) else m.group(0), text)
    text = re.sub(r"^\s*(?:#{1,6}\s+|[-*•]\s+|\d+[.)]\s+|>\s*)", "", text, flags=re.M)
    text = re.sub(r"[`*#_~|]", "", text)
    text = _EMOJI.sub("", text)
    lines = [" ".join(line.split()) for line in text.split("\n")]
    text = " ".join(line if line[-1] in ".!?,;:" else line + "."   # a list, said as sentences
                    for line in lines if line)
    text = re.sub(r"\s+([,.!?;:])", r"\1", text)
    if len(text) > limit:
        cut = text[:limit]
        end = max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
        text = cut[:end + 1] if end > limit // 3 else cut.rsplit(" ", 1)[0] + "."
    return text.strip()


def _direction(inside):
    """'smiles', 'tilts head', 'softly': a stage direction, not words to say."""
    words = inside.strip().split()
    return 1 <= len(words) <= 4 and bool(_DIRECTION_WORD.match(words[0]))


def _starred(m):
    inside = m.group(1) or m.group(2)
    return " " if _direction(inside) else inside


def openai_chat(base_url, model, timeout=60.0):
    """A chat call to an OpenAI-compatible endpoint: Ollama, llama.cpp,
    vLLM, LM Studio, or a cloud provider that speaks the same shape. The
    key, if it needs one, comes from THEMIND_MODEL_KEY or OPENAI_API_KEY and
    stays in memory."""
    key = os.environ.get("THEMIND_MODEL_KEY") or os.environ.get("OPENAI_API_KEY")
    url = base_url.rstrip("/") + "/chat/completions"

    def chat(messages, max_tokens):
        body = json.dumps({"model": model, "max_tokens": int(max_tokens), "stream": False,
                           "messages": messages}).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if key:
            headers["Authorization"] = "Bearer " + key
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"].get("content") or ""
    return chat


def openai_chat_stream(base_url, model, timeout=60.0):
    """Like `openai_chat`, streamed: `chat(messages, max_tokens)` yields the
    reply's text as it arrives, so the robot can start speaking at the end of
    its first sentence instead of waiting for the last."""
    key = os.environ.get("THEMIND_MODEL_KEY") or os.environ.get("OPENAI_API_KEY")
    url = base_url.rstrip("/") + "/chat/completions"

    def chat(messages, max_tokens):
        body = json.dumps({"model": model, "max_tokens": int(max_tokens), "stream": True,
                           "messages": messages}).encode("utf-8")
        headers = {"Content-Type": "application/json", "Accept": "text/event-stream"}
        if key:
            headers["Authorization"] = "Bearer " + key
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            kind = resp.headers.get("Content-Type", "")
            if "event-stream" not in kind:   # a server that ignored stream: one piece
                data = json.loads(resp.read().decode("utf-8"))
                yield data["choices"][0]["message"].get("content") or ""
                return
            for raw in resp:
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                payload = line[5:].strip()
                if payload == "[DONE]":
                    return
                try:
                    delta = json.loads(payload)["choices"][0].get("delta") or {}
                except Exception:
                    continue
                if delta.get("content"):
                    yield delta["content"]
    return chat


_SENTENCE_END = re.compile(r"(?<=[.!?])[\"')\]]*\s+(?=\S)")


_ABBREV = re.compile(r"\b(?:Mr|Mrs|Ms|Dr|St|Prof|Sr|Jr|vs|etc|e\.g|i\.e|a\.m|p\.m|No)\.$", re.I)


def sentences(pieces, min_chars=12):
    """Text arriving in pieces, as whole sentences, each as soon as it ends."""
    buf = ""
    for piece in pieces:
        buf += piece
        start = min_chars
        while True:
            m = _SENTENCE_END.search(buf, start)
            if not m:
                break
            head = buf[:m.start()].strip()
            if _ABBREV.search(head):
                start = m.end()   # "Dr. Lee" is one sentence
                continue
            yield head
            buf, start = buf[m.end():], min_chars
    if buf.strip():
        yield buf.strip()


TOO_SOON = 2.5   # seconds: cut off this soon after it began, it began too soon


def to_a_robot(text):
    """In the street: is this meant for it, from someone who can't know its name?"""
    from ..outings import _PRY, _LURE
    text = str(text or "")
    return bool(re.search(r"\brobots?\b", text, re.I) or _PRY.search(text) or _LURE.search(text))


class Turns:
    """When to talk, and when not to: the timing a person has without
    thinking about it.

    - **Spoken to, or just overheard.** With one person in the room,
      everything is said to it. With more, it answers when it is named, or
      when the person it just spoke with goes on talking to it, and stays
      out of what people say to each other. A line naming someone else in
      the room is theirs. A robot with no name of its own can't tell, so
      it answers.
    - **Interrupted.** Someone speaking while it is still talking cuts it
      off (`interrupt`): it stops, and listens.
    - **Listening out loud.** While the one person it is talking with goes
      on for a while, a small "mm-hm" now and then (`listening`), never
      over itself and never to a conversation it isn't in.

    `name` is the robot's own name (from the persona, "You are Pip, ..."
    gives Pip). Times are in seconds."""

    ACKS = ("Mm-hm.", "Mm.", "Yeah.", "Mm-hm.", "Right.")

    def __init__(self, name=None, follow_seconds=15.0, words_per_second=2.5,
                 ack_after=3.0, ack_every=5.0):
        self.name = (name or "").strip() or None
        self.follow_seconds = float(follow_seconds)
        self.words_per_second = float(words_per_second)
        self.ack_after = float(ack_after)
        self.ack_every = float(ack_every)
        self.until = None        # when what it is saying should be finished
        self.spoke_to = None     # (who, t): whom it last answered or spoke to first
        self.since = None        # someone has been talking since t (voice activity)
        self.too_soon = False    # the last time it was cut off, it had only just started
        self.acked = None
        self._acks = 0

    @staticmethod
    def name_from(persona):
        m = re.search(r"\b(?i:you are|you're|your name is|i am|i'm)\s+([A-Z][\w'-]{1,30})\b",
                      persona or "")
        return m.group(1) if m else None

    def speaking(self, text, t, who=None):
        """It starts saying `text` (to `who`)."""
        words = len(str(text or "").split())
        self.until = float(t) + max(1.0, words / self.words_per_second) + 0.5
        self.spoke_to = (who, float(t))

    def is_speaking(self, t):
        return self.until is not None and float(t) < self.until

    def interrupt(self, t):
        """Someone spoke while it was talking: True if it should stop now.
        `too_soon` then says whether it had only just started, so they can't
        have finished."""
        if self.is_speaking(t):
            self.too_soon = bool(self.spoke_to) and float(t) - self.spoke_to[1] <= TOO_SOON
            self.until = None
            return True
        return False

    def addressed(self, text, who=None, present=None, strangers=False, t=0.0, outside=False):
        """Is this said to it, or between other people? In the street
        (`outside`), "robot" is its name too, and so is asking it along."""
        if outside and to_a_robot(text):
            return True
        others = [p for p in (present or []) if p and p != who]
        if not others and not strangers:
            return True   # just the two of them
        if self.name and re.search(r"\b%s\b" % re.escape(self.name), str(text or ""), re.I):
            return True
        if any(re.search(r"\b%s\b" % re.escape(o), str(text or ""), re.I) for o in others):
            return False   # "Ana, did you see the game?" is to Ana
        last = self.spoke_to
        if last and last[0] == who and float(t) - last[1] <= self.follow_seconds:
            return True
        return self.name is None   # without its own name it cannot tell: it answers, as before

    def listening(self, active, t, alone=True):
        """Voice activity from the microphone (someone is talking). Returns
        a small acknowledgement to say now, or None."""
        t = float(t)
        if not active:
            self.since = None
            return None
        if self.is_speaking(t):
            self.since = None   # that is its own voice: count from when it stops
            return None
        if self.since is None:
            self.since = t
        if not alone or not self.spoke_to or t - self.spoke_to[1] > 60.0:
            return None   # a crowd, or a conversation it isn't in
        if t - self.since < self.ack_after or (self.acked and t - self.acked < self.ack_every):
            return None
        self.acked = t
        self._acks += 1
        return self.ACKS[self._acks % len(self.ACKS)]


STREET = "\0someone in the street"   # nothing said with a passer-by is carried on


class Talk:
    """One robot's dialogue. `chat(messages, max_tokens) -> str` is your
    model; `persona` is who the robot is. It keeps the last `history_turns`
    exchanges with each person, for `history_seconds`, so a conversation
    holds together; what it knows of them across days is the mind's."""

    def __init__(self, chat, persona="", history_turns=6, history_seconds=600.0,
                 max_tokens=200):
        self.chat = chat
        self.persona = (persona or "").strip()
        self.history_turns = max(0, int(history_turns))
        self.history_seconds = float(history_seconds)
        self.max_tokens = int(max_tokens)
        self.history = {}   # who -> [(t, role, text)]
        self.last_error = None

    def _system(self, *parts):
        return "\n\n".join(p for p in (self.persona, VOICE) + parts if p)

    def _recent(self, who, t):
        turns = [h for h in self.history.get(who, []) if t - h[0] <= self.history_seconds]
        turns = turns[-self.history_turns * 2:] if self.history_turns else []
        self.history[who] = turns
        return [{"role": role, "content": text} for _t, role, text in turns]

    def _remember(self, who, t, *turns):
        if self.history_turns and who != STREET:
            self.history.setdefault(who, []).extend((t, role, text) for role, text in turns)

    def _messages(self, heard, t):
        who = heard.get("who") if isinstance(heard.get("who"), str) else None
        if who is None and heard.get("outside"):
            who = STREET   # not the unnamed person at home, and not the last one it met
        said = str(heard["heard"]).strip()
        try:
            from ..privacy import request
            if (request(said) or ("",))[0] in ("forget_last", "forget_about"):
                self.history.pop(who, None)   # forgetting includes what was just said
        except Exception:
            pass
        return who, said, ([{"role": "system", "content": self._system(heard.get("context") or "")}]
                           + self._recent(who, t)
                           + [{"role": "user", "content": said}])

    def reply_stream(self, heard, t, chat_stream):
        """Like `reply`, sentence by sentence as the model writes them, with
        `chat_stream(messages, max_tokens)` yielding text (see
        `openai_chat_stream`). Yields what to say; nothing if it was told to
        stop. The whole reply is remembered once it is done."""
        if not isinstance(heard, dict) or not str(heard.get("heard") or "").strip() \
                or heard.get("stop"):
            return
        who, said, messages = self._messages(heard, t)
        spoken = []
        try:
            for sentence in sentences(chat_stream(messages, self.max_tokens)):
                text = self._outside(heard, for_voice(sentence))
                if text:
                    spoken.append(text)
                    yield text
                    if text != for_voice(sentence):
                        break   # it was about to say too much: that is all it says
        except Exception as e:   # the voice never breaks the robot
            self.last_error = "%s: %s" % (type(e).__name__, e)
        if spoken:
            self._remember(who, t, ("user", said), ("assistant", " ".join(spoken)))

    @staticmethod
    def _outside(heard, text):
        """In the street, the last look before its voice (1.30): never where
        it lives, or that nobody is home."""
        if text and isinstance(heard, dict) and isinstance(heard.get("outside"), dict):
            from ..outings import gives_away, KEPT_BACK
            if gives_away(text, heard["outside"].get("private")):
                return KEPT_BACK
        return text

    def _say(self, messages):
        try:
            text = for_voice(self.chat(messages, self.max_tokens))
        except Exception as e:   # the voice never breaks the robot
            self.last_error = "%s: %s" % (type(e).__name__, e)
            return None
        return text or None

    def reply(self, heard, t):
        """`heard` is what the bridge publishes on /themind/context:
        {"who", "heard", "context"}. Returns the words to say, or None."""
        if not isinstance(heard, dict) or not str(heard.get("heard") or "").strip():
            return None
        if heard.get("stop"):
            return None   # told to stop: nothing to say
        who, said, messages = self._messages(heard, t)
        text = self._outside(heard, self._say(messages))
        if text:
            self._remember(who, t, ("user", said), ("assistant", text))
        return text

    def opener(self, offer, t):
        """`offer` is what the bridge publishes on /themind/reach: something
        the mind would bring up first, with the messages for your model to
        write it. Returns the words to say, or None."""
        if not isinstance(offer, dict) or not isinstance(offer.get("messages"), list):
            return None
        who = offer.get("who") if isinstance(offer.get("who"), str) else None
        messages = [dict(m) for m in offer["messages"] if isinstance(m, dict)]
        if messages and messages[0].get("role") == "system":
            messages[0]["content"] = self._system(str(messages[0].get("content") or ""))
        else:
            messages = [{"role": "system", "content": self._system()}] + messages
        text = self._say(messages)
        if text:
            self._remember(who, t, ("assistant", text))
        return text
