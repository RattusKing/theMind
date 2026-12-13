"""How things are done in this house (v1.25, FORMAT.md 0.22, `procedures.jsonl`).

Every home does things its own way. "Here's how to feed Rex: one scoop of
the dry food, then fill his water bowl, then put it by the back door." A
mind that keeps that, in their words, can do it their way the next time,
and say so if it can't.

- **Taught in people's own words.** "Here's how to X: ...", "This is how
  you X: ...", "The way to X is ...", "To X, first ..., then ...". At least
  two steps, or it isn't a procedure. Kept as the person said them.
- **Taught again, replaced.** The newest way to do a thing is the way.
- **Offered with the want.** When it wants to do something it was shown
  how to do ("I said I'd feed Rex."), the steps come with the want, for
  whatever drives the body to use or ignore.
- **Told to the household.** When someone who lives here asks about it,
  the reply knows how it's done here. Never in front of a guest or someone
  it doesn't recognize: how the back door opens is the household's.

Only people who live here teach it how the house works. Mechanical, no
model call.
"""
import re

from .envelope import make_record

MAX_STEPS = 10
MAX_SHOWN = 2

_INTRO = [
    # "Here's how to feed Rex: ..."  "This is how you make my coffee - ..."
    re.compile(r"\b(?:here'?s|here\s+is|this\s+is|that'?s)\s+how\s+(?:to|you|we|i)\s+"
               r"(?P<task>[^:;.!?,]{3,60}?)\s*(?:[:;]|\s[-–—]\s|,|\.)\s*"
               r"(?P<steps>[^?]+?)\s*[.!]*\s*$", re.I),
    # "The way to open the back door is: lift the handle, then push."
    re.compile(r"\bthe\s+(?:way|trick)\s+to\s+(?P<task>[^:;.!?,]{3,60}?)\s+is\s*:?\s*"
               r"(?P<steps>[^?]+?)\s*[.!]*\s*$", re.I),
]
# "To take out the recycling, rinse the cans first, then ..." — needs a sequence word
_TO = re.compile(r"^\s*(?:so\s+|okay,?\s+|ok,?\s+|and\s+)?(?:to|whenever\s+you|"
                 r"if\s+you\s+(?:need|want|have)\s+to)\s+(?P<task>[^,:;?]{3,60}?)\s*[,:]\s*"
                 r"(?P<steps>[^?]+?)\s*[.!]*\s*$", re.I)
_SEQ = re.compile(r"\b(?:then|after\s+that|afterwards|finally|lastly|first|second|next,)\b|;|"
                  r"(?:^|\s)\d[.)]\s", re.I)
_SPLIT = re.compile(r"\s*(?:;|\.\s+|,\s+and\b|,?\s+and\s+then\b|,?\s+then\b|,?\s+after\s+that\b,?|"
                    r",?\s+afterwards\b,?|,?\s+(?:and\s+)?finally\b,?|,?\s+lastly\b,?|"
                    r"(?:^|\s+)\d[.)]\s+|,\s+next,)\s*", re.I)
_LEAD = re.compile(r"^(?:and\s+|then\s+|first(?:\s+of\s+all)?,?\s+|second,?\s+|next,?\s+|"
                   r"finally,?\s+|lastly,?\s+|start\s+by\s+|you\s+(?:just\s+)?|just\s+)+", re.I)
_PRONOUNS = {"their", "them", "theirs", "they", "your", "yours", "his", "her", "hers", "our",
             "ours", "you", "the"}
_NOT_A_TASK = re.compile(r"^(?:it|that|this|we|i|you|they|he|she|things|stuff|be|me|us|him|her|"
                         r"them|sum\s+up|begin|start|finish|recap|explain|answer|clarify|say)\b|"
                         r"\b(?:feel|felt|think|thought|was|were|is|are)\b", re.I)

_TOLD = re.compile(r"^(?:i|we|it|he|she|they|there)\s+(?:was|were|is|are|had|have|did|got|went|"
                   r"felt|said|thought|\w+ed)\b", re.I)


def _stem(w):
    from .body import _one
    w = _one(w.lower())
    for end in ("ing", "ed"):
        if len(w) > len(end) + 3 and w.endswith(end):
            w = w[:-len(end)]
            if len(w) > 3 and w[-1] == w[-2]:
                w = w[:-1]   # "stopped" -> "stop"
            break
    return w


def words(text):
    """Content words, stemmed, without pronouns: what a task is about."""
    from .retrieval import _words
    return {_stem(w) for w in _words(text or "") if w not in _PRONOUNS}


def _steps(raw, commas):
    if commas and not _SEQ.search(raw):   # "grind the beans, use the press, and add milk"
        parts = [p for p in re.split(r"\s*(?:,|;)\s*(?:and\s+)?", raw) if p.strip()]
    else:
        parts = [p for p in _SPLIT.split(" " + raw) if p and p.strip()]
    out = []
    for p in parts:
        p = _LEAD.sub("", p.strip(" ,.;:-")).strip(" ,.;:-")
        if 2 <= len(p) <= 160:
            out.append(p[0].lower() + p[1:] if p[:2] != p[:2].upper() else p)
    return out[:MAX_STEPS]


def parse(text):
    """(task, [steps]) from someone showing how something is done, or None."""
    from .commit import _theirs
    text = " ".join(str(text or "").split())
    if not text or text.rstrip().endswith("?"):
        return None
    got = None
    for pat in _INTRO:
        m = pat.search(text)
        if m:
            got = (m.group("task"), _steps(m.group("steps"), commas=True))
            break
    if got is None:
        m = _TO.search(text)
        if m and _SEQ.search(m.group("steps")):
            got = (m.group("task"), _steps(m.group("steps"), commas=False))
    if not got:
        return None
    task = re.sub(r"^(?:properly|right)\s+|\s+(?:properly|right)$", "", got[0].strip(" ,"),
                  flags=re.I)
    steps = got[1]
    if any(_TOLD.match(s) for s in steps):
        return None   # what happened, not how to do it
    if len(steps) < 2 or not task or _NOT_A_TASK.search(task) or not words(task):
        return None
    return _theirs(task)[:80], [_theirs(s) for s in steps]


def _same_task(a, b):
    wa, wb = words(a), words(b)
    return bool(wa) and wa == wb


def teach(mind, task, steps, who=None, heard_by=None, quote=None):
    """Keep how `task` is done here; a newer way replaces the old one.
    Returns the procedure's id."""
    task = " ".join(str(task or "").split())[:80]
    steps = [" ".join(str(s).split())[:160] for s in (steps or []) if str(s or "").strip()]
    if not task or len(steps) < 1:
        return None
    for r in mind.live("procedures"):
        if _same_task(r.get("task", ""), task):
            mind.stores["procedures"].retire(r["id"], "replaced")
    name = mind.people.display(who) if who or mind.people.primary_name else None
    fields = {"text": "How to %s%s: %s." % (task, " (as %s showed me)" % name if name else "",
                                           "; then ".join(steps)),
              "task": task, "steps": steps}
    if who:
        fields["who"] = who
    if heard_by:
        fields["heard_by"] = list(heard_by)
    rec = make_record("pr", {"kind": "exchange", "quote": (quote or fields["text"])[:300],
                             "ref": None},
                      salience=0.7, **fields)
    return rec["id"] if mind.stores["procedures"].append(rec) else None


def heard(mind, text, who=None, heard_by=None):
    """Someone who lives here showed how something is done. Returns its id."""
    from . import household
    got = parse(text)
    if not got or not household.lives_here(mind, who):
        return None
    return teach(mind, got[0], got[1], who, heard_by, quote=text)


def find(mind, text):
    """The procedure `text` is about, or None: every word of the task is in
    it (or all but one, for a task of three words or more)."""
    have = words(text)
    if not have:
        return None
    best = None
    for r in mind.live("procedures"):
        want = words(r.get("task", ""))
        if not want:
            continue
        hit = len(want & have)
        if hit == len(want) or (len(want) >= 3 and hit >= len(want) - 1):
            if best is None or (hit, r.get("t") or "") > (best[0], best[1].get("t") or ""):
                best = (hit, r)
    return best[1] if best else None


def for_want(mind, rec):
    """How it was shown to do what a want is about: {"task", "steps", "from"},
    or None."""
    from .lessons import _about
    r = find(mind, "%s %s" % (_about(rec), rec.get("text", ""))) or None
    if not r:
        return None
    return {"task": r.get("task"), "steps": list(r.get("steps") or []),
            "from": mind.people.display(r.get("who")) if r.get("who") or
            mind.people.primary_name else None}


def household_only(mind, who, company):
    """May how the house works be said here? Only to someone who lives
    here, and only in front of others who do."""
    from . import household
    if not household.lives_here(mind, who):
        return False
    if company is None:
        return True
    if company.get("strangers"):
        return False
    return all(household.lives_here(mind, o) for o in company.get("others") or [])


def lines(mind, who=None, incoming_text=None, company=None):
    """'- To feed Rex (as Sam showed you): ...' for a message about it."""
    if not incoming_text or not household_only(mind, who, company):
        return []
    r = find(mind, incoming_text)
    if not r:
        return []
    name = mind.people.display(r.get("who")) if r.get("who") or mind.people.primary_name \
        else None
    return ["- To %s%s: %s." % (r.get("task"), " (as %s showed you)" % name if name else "",
                                "; then ".join(r.get("steps") or []))]
