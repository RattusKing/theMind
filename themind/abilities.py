"""Knowing its own body: what it can do, and what it can't (v1.22, FORMAT.md 0.19).

A mind in a body wants things and gets asked for things. It should only
want, and only promise, what that body can actually do. The host says, in
the words a request would use, what this body cannot do (`cannot`: "go
upstairs", "lift heavy things", "go outside", "use the stove") and,
optionally, what it can (`can`). Then:

- a want that needs something it can't do is refused at write;
- "can you carry the laundry upstairs tomorrow?" is not promised, and the
  reply is told plainly what it can't do, so it says so instead of
  agreeing, and offers what it can.

Mechanical: the words of the request against the words the host gave.
"""
import re

# Words that carry no ability on their own: "go upstairs" is about upstairs.
_GENERIC = {"go", "get", "do", "be", "make", "take", "things", "thing", "stuff", "anything",
            "something", "to", "the", "a", "an", "any", "on", "in", "into", "up", "out",
            "of", "with", "for", "my", "your", "very", "really", "help", "use", "using",
            "me", "us", "it", "this", "that"}
# Words that ask the same of a body.
_SAME = [{"lift", "carry", "pick", "hold", "move", "bring", "fetch"},
         {"walk", "drive", "roll", "travel"},
         {"cook", "stove", "oven", "fry", "boil"},
         {"open", "unlock"},
         {"climb", "stairs", "upstairs", "staircase"},
         {"outside", "outdoors", "garden", "yard"}]
_REQUEST = re.compile(
    r"\b(?:can|could|will|would)\s+you\s+(?:please\s+)?(?P<task>[^?.!]{2,120})"
    r"|^\s*(?:please\s+)(?P<task2>[^?.!]{2,120})", re.I)


def _words(text):
    return [w for w in re.findall(r"[a-z']+", str(text or "").lower()) if w not in _GENERIC]


def _same(a, b):
    if a == b or (len(a) >= 4 and len(b) >= 4 and a[:4] == b[:4]):
        return True
    return any(a in g and b in g for g in _SAME)


def settings(mind):
    v = mind.manifest.setting("abilities", {}) or {}
    can = [c for c in (v.get("can") or []) if isinstance(c, str) and c.strip()]
    cannot = [c for c in (v.get("cannot") or []) if isinstance(c, str) and c.strip()]
    return {"can": can, "cannot": cannot}


def set_abilities(mind, can=None, cannot=None):
    cur = settings(mind)
    if can is not None:
        cur["can"] = [" ".join(str(c).split())[:60] for c in can if str(c).strip()][:30]
    if cannot is not None:
        cur["cannot"] = [" ".join(str(c).split())[:60] for c in cannot if str(c).strip()][:30]
    mind.manifest.set_setting("abilities", cur)
    return cur


def cannot_do(mind, text):
    """The thing it can't do that this asks of it, or None."""
    have = _words(text)
    if not have:
        return None
    for phrase in settings(mind)["cannot"]:
        need = _words(phrase)
        if need and all(any(_same(n, h) for h in have) for n in need):
            return phrase
    return None


def request(text):
    """What they're asking it to do ("can you carry the laundry upstairs"),
    or None."""
    m = _REQUEST.search(str(text or ""))
    if not m:
        return None
    return (m.group("task") or m.group("task2") or "").strip() or None


def note(mind, text):
    """For the reply: they asked for something its body can't do."""
    task = request(text)
    if not task:
        return None
    phrase = cannot_do(mind, task)
    if not phrase:
        return None
    can = settings(mind)["can"]
    from .commit import _theirs
    task = _theirs(task)
    return ("They're asking you to %s. Your body can't %s. Say so plainly, without "
            "apologizing at length, and offer what you can instead%s." % (
                task.rstrip(" ,"), phrase, (" (you can: %s)" % ", ".join(can[:6])) if can else ""))
