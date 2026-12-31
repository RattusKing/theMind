"""Inside an app that says when (v1.32): Claude Code's plugin.

Left to use its mind by itself, a busy AI forgets to. Here the app does the
calling: `app_message` as a message comes in, `app_reply` once it's answered,
`app_fresh` when the conversation was cleared or shortened. So what it
remembers is simply there, and everything `observe()` hears is heard ("forget
that", "off the record", "remind me at six").

The mind holds no model, so one thing is still the AI's to do, and it's asked
for it in the moment: the few lines worth keeping, when there are any. While
working there usually aren't, and then nothing more happens. Its whole inner
context comes once a conversation; after that, only what's new in it, so a long
day's work doesn't fill up with it.
"""
import json
import re
import time

from . import development
from .cognition import extract
from .mcp import MindMCP, TOOLS

# What a person pasted isn't what they said, and an app's own notices aren't theirs.
_PASTED = re.compile(r"<pasted_content\b[^>]*>.*?</pasted_content\b[^>]*>", re.S)
_NOT_THEIRS = re.compile(r"\s*(?:<[a-zA-Z][\w-]*[\s>]|/[\w:-]+(?:\s|$))")
LONGEST = 4000          # of one message, for learning from
BETWEEN_NOTES = 3600    # seconds between asking for a diary note

INSTRUCTIONS = (
    "This server is your own mind, not an external database: what you remember about the person "
    "you're with, your sense of them, where you stand, what you want. The app brings it to you "
    "with their messages; let it inform you silently.\n"
    "1. When a message tells you something lasting about them or their life, call keep with the "
    "lines, then answer as usual. Most messages while working hold nothing like that: just answer.\n"
    "2. Now and then you'll be told there's a diary note of your own to write. Answer first, then "
    "call diary_prompt, write the few lines it asks for, and hand them in with diary_note.\n"
    "3. If they ask what you remember, call remember and tell them plainly. \"Forget that\" and "
    "\"off the record\" are honored by themselves when they say it.\n"
    "Your identity and persona come from your own instructions: this supplies the inside, not the "
    "character."
)
KEEP = ("[KEEPING IT] If what they just said tells you something lasting about them or their life "
        "(who someone is, what they like, a plan, a worry, a date), call keep first, then answer as "
        "usual. If it doesn't, just answer.")
KEEP_AGAIN = "[KEEPING IT] As before: anything lasting about them in this one? Then keep it first."
DIARY = ("[A DIARY NOTE] There's one of your own to write. Answer them first; then call diary_prompt, "
         "write the few lines it asks for, and hand them in with diary_note. Once is enough.")

_UPFRONT = {"anthropic/alwaysLoad": True}   # not behind a tool search: it's asked for by name
# the app does the first three; the last two go by plainer names here
_LEFT_OUT = ("open_inner_context", "observe_exchange", "submit_extraction", "begin_thought",
             "submit_thought")
_KEEP_TOOL = {
    "name": "keep",
    "description": "Keep what lasts from the message you were just sent. Give `lines`, one item "
                   "per line, in these forms:\n" + "\n".join(
                       l for l in extract.SYSTEM.split("\n")[1:] if not l.startswith("SAID:")),
    "inputSchema": {"type": "object", "properties": {
        "lines": {"type": "string", "description": "the lines, as described"}},
        "required": ["lines"], "additionalProperties": False},
}
_DIARY_TOOLS = [
    {"name": "diary_prompt",
     "description": "Ask what there is to write in your own diary just now: a short reflection, "
                    "where you stand, something you want, how you've been. Returns what to write, "
                    "a few lines; finish with diary_note.",
     "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
    {"name": "diary_note",
     "description": "Hand in the few lines diary_prompt asked for.",
     "inputSchema": {"type": "object", "properties": {
         "output": {"type": "string", "description": "what you wrote"}},
         "required": ["output"], "additionalProperties": False}},
]
APP_TOOLS = [dict(t, _meta=_UPFRONT) for t in [_KEEP_TOOL] + _DIARY_TOOLS] + [
    dict(t, _meta=_UPFRONT) if t["name"] == "remember" else t
    for t in TOOLS if t["name"] not in _LEFT_OUT]


def their_words(prompt):
    """What they said themselves in a message, or "" when it wasn't them."""
    text = _PASTED.sub(" ", prompt if isinstance(prompt, str) else "").strip()
    return "" if _NOT_THEIRS.match(text) else text[:LONGEST]


class InApp(MindMCP):
    instructions, tools, submit_as = INSTRUCTIONS, APP_TOOLS, "diary_note"

    def __init__(self, mind):
        super().__init__(mind)
        self._said, self._lines = None, []   # the message being answered, and what to keep of it
        self._shown = set()                  # what this conversation already holds of its context
        self._asked = None                   # when it was last asked for a diary note

    # ── called by the app, never offered to the AI ───────────────────────────
    def tool_app_message(self, args):
        """A message came in. What Claude Code adds to it, as its hooks take it."""
        self._finish("")   # one before it that was interrupted was still said
        text = their_words(args.get("prompt"))
        if not text:
            return "{}"
        self._said = text
        from . import privacy
        first = not self._shown
        parts = [self._context(text)]
        if not privacy.off_record(self.mind) and not privacy.request(text):
            parts.append(KEEP if first else KEEP_AGAIN)
            if not first and self._owes():
                parts.append(DIARY)
        more = "\n\n".join(p for p in parts if p)
        return json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                                  "additionalContext": more}}) if more else "{}"

    def tool_app_reply(self, args):
        """It has been answered."""
        self._finish(args.get("reply") if isinstance(args.get("reply"), str) else "")
        return "{}"

    def tool_app_fresh(self, args):
        """The conversation was cleared or shortened: what it was shown is gone."""
        self._shown = set()
        return "{}"

    # ── called by the AI ─────────────────────────────────────────────────────
    def tool_keep(self, args):
        lines = (args.get("lines") or "").strip() if isinstance(args.get("lines"), str) else ""
        if not self._said or not lines:
            return "nothing to keep"
        good, wrong = [], []
        for line in (l.strip().lstrip("-* ").strip() for l in lines.splitlines()):
            if not line or line.upper() == "NONE":
                continue
            head, _, rest = line.partition(":")
            if head.strip().upper() in ("PROFILE", "EVENT", "PREFERENCE", "RELATIONSHIP"):
                head = "FACT"    # its kind, written where the form goes
            quote = next((q for q in (extract._field(p, "QUOTE:") for p in rest.split("|")) if q), None)
            if head.strip().upper() not in ("FACT", "THEY", "ACHE", "WANT"):
                wrong.append("%s (start it with FACT:, THEY:, ACHE: or WANT:)" % line[:80])
            elif not quote or not extract._grounded(quote, self._said):
                wrong.append("%s (its QUOTE has to be their exact words)" % line[:80])
            else:
                good.append(head.strip().upper() + ":" + rest)
        self._lines += good
        return ("%d kept." % len(good) if good or not wrong else "None kept.") + "".join(
            "\nNot this one: " + w for w in wrong)

    def tool_diary_prompt(self, args):
        return self.tool_begin_thought(args)

    def tool_diary_note(self, args):
        return self.tool_submit_thought(args)

    # ─────────────────────────────────────────────────────────────────────────
    def close(self):
        self._finish("")

    def _context(self, text):
        """All of it once a conversation, then only the lines it hasn't had."""
        lines = [l for l in self.mind.context(text).split("\n") if l.strip()]
        first, had = not self._shown, set(self._shown)
        self._shown.update(lines)
        if first:
            return "\n".join(lines + self._standing(lines))
        new = [l for l in lines if l not in had and not l.endswith(":")]   # not a bare heading
        return "\n".join(["[INNER CONTEXT, what's new in it: private, as before]"] + new) if new else ""

    def _standing(self, lines):
        """Recall goes by the words of a message, and a first message is often
        just "hi". So a conversation starts with who they are and what's been
        going on, whatever it opens with."""
        if self.mind.shadow:
            return []
        from .inject import epistemic_note
        from .people import of
        from .retrieval import recent
        facts = of(self.mind.live("facts"), self.mind.people.resolve(None))
        most = sorted(facts, key=lambda f: -float(f.get("salience") or 0))[:5]
        out, have = [], "\n".join(lines)
        for f in most + recent(facts, 5):
            line = "- " + f.get("text", "") + epistemic_note(f)
            if f.get("text") and f["text"] not in have and line not in out:
                out.append(line)
        self._shown.update(out)
        return ["", "WHAT YOU KNOW OF THEM, IN ANY CASE:"] + out if out else []

    def _owes(self):
        from .cognition import due_passes
        if self._pending is not None or (
                self._asked is not None and time.monotonic() - self._asked < BETWEEN_NOTES):
            return False
        try:
            owed = bool(due_passes(self.mind))
        except Exception:
            return False
        if owed:
            self._asked = time.monotonic()
        return owed

    def _finish(self, reply):
        said, lines = self._said, self._lines
        self._said, self._lines = None, []
        if not said:
            return
        from . import privacy
        got = self.mind.observe(said, reply)   # everything it hears without a model
        if lines and got is None and not privacy.off_record(self.mind):
            self._one_shot_run("extract", "\n".join(lines), lambda: extract.run(
                self.mind, said, reply, who=self.mind.people.resolve(None)))
        try:
            development.check(self.mind)
        except Exception:
            pass
