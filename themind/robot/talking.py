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
        if self.history_turns:
            self.history.setdefault(who, []).extend((t, role, text) for role, text in turns)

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
        who = heard.get("who") if isinstance(heard.get("who"), str) else None
        said = str(heard["heard"]).strip()
        try:
            from ..privacy import request
            if (request(said) or ("",))[0] in ("forget_last", "forget_about"):
                self.history.pop(who, None)   # forgetting includes what was just said
        except Exception:
            pass
        messages = ([{"role": "system", "content": self._system(heard.get("context") or "")}]
                    + self._recent(who, t)
                    + [{"role": "user", "content": said}])
        text = self._say(messages)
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
