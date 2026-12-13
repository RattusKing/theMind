"""What it learns from doing, and from being told it was wrong (v1.24, FORMAT.md 0.21).

A person gets better at living with others in two ways besides remembering:
by finding out what works ("the back door sticks; push it harder") and by
being corrected ("no, Rex eats at 5, not 6"). Both are kept in
`lessons.jsonl`, all of it mechanical, from words someone actually said or
the body actually reported:

- **Know-how.** When the body tries something it wanted and says how it
  went, with a note ("the door was shut"), that is a lesson about that
  thing. The next time it wants the same thing, the lesson comes with the
  want, and the reply knows it when the thing comes up. It is its own: no
  one's words, and nobody else's to forget.
- **Corrections.** "No, Rex eats at 5, not 6." "That's wrong, it's
  Thursday." "I said the blue one, not the red one." Kept in their words, as
  theirs, with what it had said just before if it knows it. They come
  before anything else it holds, and every one is a mistake it counts
  against itself (days.py).
- **What they've asked it not to do.** "Don't call me buddy." "I don't like
  it when you interrupt me." Standing, until they forget it ("forget that").
- **How they like to be talked to (1.25).** "Keep it short." "Slow down."
  "Speak up, I can't hear you." "You're too loud." The newest word on each
  (how long, how fast, how loud) is how it talks to them, and the voice
  hint (style.py) follows it.

Corrections and preferences are the speaker's: served only to them, and in
company only where everyone there heard them said.
"""
import re

from .envelope import make_record, now_iso, age_days, norm_key

MAX_SHOWN = 4

_CONTRAST = r"(?:,\s*not\s+|\bnot\s+\d)"   # "5, not 6", "the blue one, not the red one", "5 not 6"
_CORRECT = [
    # "No, Rex eats at 5, not 6." — a no followed by a contrast
    re.compile(r"^\s*(?:no+|nope|nah)\b[,.!]?\s+(?P<c>[^?]*?" + _CONTRAST + r"[^?]*?)\s*[.!]*\s*$",
               re.I),
    # "That's wrong(, it's Thursday)." "You got that wrong."
    re.compile(r"\b(?:that'?s|that\s+is|you'?re|you\s+are|you\s+were|you'?ve\s+got\s+(?:it|that)|"
               r"you\s+got\s+(?:it|that))\s+(?:wrong|not\s+right|not\s+true|incorrect|mistaken)"
               r"\b[,.:;!]*\s*(?P<c>[^?]*?)\s*[.!]*\s*$", re.I),
    # "Actually, she's my aunt, not my mom."
    re.compile(r"^\s*actually,\s+(?P<c>[^?]*?" + _CONTRAST + r"[^?]*?)\s*[.!]*\s*$", re.I),
    # "I said the blue one, not the red one." "I told you, I don't eat meat."
    re.compile(r"\bi\s+said\s+(?P<c>[^?]*?" + _CONTRAST + r"[^?]*?)\s*[.!]*\s*$", re.I),
    re.compile(r"\bi\s+(?:already\s+)?told\s+you,\s+(?P<c>[^?]{3,}?)\s*[.!]*\s*$", re.I),
]
_NOT_A_CORRECTION = re.compile(
    r"^\s*(?:no+|nope|nah)\b[,.!]?\s+(?:thanks|thank\s+you|not\s+(?:yet|now|really|today|"
    r"tonight|right\s+now)|i'?m\s+(?:fine|good|ok|okay))\b", re.I)

_PREFER = [
    re.compile(r"\b(?:don'?t|do\s+not|stop|please\s+don'?t|never)\s+call(?:ing)?\s+me\s+"
               r"(?P<x>(?!(?:before|after|at|on|in|tonight|today|tomorrow|until|again|that|this|"
               r"it|back|later)\b)[\w'-]{2,20}(?:\s+(?!again\b|anymore\b|please\b)[\w'-]{2,20})?)"
               r"\s*(?:again|anymore|any\s+more|please)?\s*[.!]*\s*$", re.I),
    re.compile(r"\bi\s+(?:don'?t|do\s+not)\s+like\s+(?:it\s+)?when\s+you\s+(?P<x>[^.!?]{3,80})", re.I),
    re.compile(r"\bi'?d\s+rather\s+you\s+didn'?t\s+(?P<x>[^.!?]{3,80})", re.I),
    re.compile(r"\b(?:please\s+)?(?:don'?t|do\s+not|stop)\s+(?:ever\s+)?(?P<x>(?:wak(?:e|ing)|"
               r"interrupt(?:ing)?|bother(?:ing)?)\s+me\b[^.!?]{0,60})", re.I),
    re.compile(r"\b(?:please\s+)?(?:don'?t|do\s+not|stop)\s+(?:ever\s+)?(?P<x>ask(?:ing)?\s+me\s+"
               r"about\s+[^.!?]{2,60})", re.I),
]
_HOW = [
    ("length", "short", re.compile(
        r"\b(?:keep\s+(?:it|them|your\s+answers?|things)\s+(?:short|brief)|(?:shorter|briefer)\s+"
        r"(?:answers?|please)|you\s+talk\s+too\s+much|your\s+answers\s+are\s+(?:way\s+)?too\s+long|"
        r"you'?re\s+(?:so\s+|too\s+)?long[-\s]winded|get\s+to\s+the\s+point|be\s+(?:more\s+)?brief|less\s+talking|just\s+the\s+short\s+"
        r"version)\b", re.I)),
    ("length", "long", re.compile(
        r"\b(?:i\s+(?:like|love|prefer)\s+(?:it\s+when\s+you\s+(?:explain|go\s+into\s+detail)|"
        r"(?:more\s+)?detail|long(?:er)?\s+answers)|you\s+can\s+(?:go\s+into\s+(?:more\s+)?detail|"
        r"say\s+more)|don'?t\s+be\s+so\s+(?:short|brief)|(?:more\s+detailed|longer)\s+answers?)\b",
        re.I)),
    ("pace", "normal", re.compile(
        r"\b(?:(?:you\s+can\s+)?(?:talk|speak)\s+(?:a\s+bit\s+|a\s+little\s+)?faster|"
        r"(?:you'?re\s+)?(?:talk|talking|speak|speaking)\s+(?:too|so)\s+slow(?:ly)?)\b", re.I)),
    ("pace", "slow", re.compile(
        r"\b(?:slow\s+down|(?:you'?re\s+)?(?:talk|talking|speak|speaking)\s+(?:too|so)\s+fast|"
        r"(?:talk|speak)\s+(?:a\s+bit\s+|a\s+little\s+)?(?:more\s+slowly|slower)|not\s+so\s+fast)\b",
        re.I)),
    ("volume", "loud", re.compile(
        r"\b(?:speak\s+up|(?:talk|speak)\s+(?:a\s+bit\s+|a\s+little\s+)?louder|(?:can'?t|cannot|"
        r"couldn'?t)\s+hear\s+you|louder,?\s+please|you'?re\s+(?:too|so)\s+quiet)\b", re.I)),
    ("volume", "soft", re.compile(
        r"\b(?:you'?re\s+(?:way\s+|being\s+)?(?:too|so)\s+loud|(?:talk|speak)\s+(?:a\s+bit\s+|"
        r"a\s+little\s+)?(?:quieter|more\s+quietly|softer|more\s+softly)|keep\s+your\s+voice\s+down|"
        r"lower\s+your\s+voice|not\s+so\s+loud|quieter,?\s+please)\b", re.I)),
]
HOW_WORDS = {("length", "short"): "short answers", ("length", "long"): "more detail",
             ("pace", "slow"): "speak more slowly", ("pace", "normal"): "a normal pace",
             ("volume", "loud"): "speak up", ("volume", "soft"): "speak more softly"}
_BARE = {"waking": "wake", "interrupting": "interrupt", "bothering": "bother", "asking": "ask"}


# ── corrections and what they've asked it not to do ─────────────────────────
def correction(text):
    """The correction in what someone just said, in their words, or None."""
    text = " ".join(str(text or "").split())
    if not text or _NOT_A_CORRECTION.search(text):
        return None
    for pat in _CORRECT:
        m = pat.search(text)
        if m:
            c = (m.group("c") or "").strip(" ,;:-")
            return c[:200] if c else text[:200]
    return None


def preference(text):
    """Something they've asked it not to do, as words about them ("call
    them buddy"), or None."""
    from .commit import _theirs
    text = " ".join(str(text or "").split())
    for pat in _PREFER:
        m = pat.search(text)
        if m:
            x = m.group("x").strip(" ,;:")
            if not x:
                continue
            if pat is _PREFER[0]:
                x = "call them %s" % x.strip("'\" ")
            else:
                first, _sp, rest = x.partition(" ")
                x = _theirs(" ".join(w for w in (_BARE.get(first.lower(), first), rest) if w))
            return x[:120]
    return None


def how(text):
    """[(dim, value)] for how they like to be talked to, in what they said."""
    text = " ".join(str(text or "").split())
    out = []
    for dim, value, pat in _HOW:
        if pat.search(text) and dim not in [d for d, _v in out]:
            out.append((dim, value))
    return out


def likes(mind, who=None, audible=None):
    """How `who` likes to be talked to, the newest word on each:
    {dim: {"value", "t", "quote", "id"}}. With `audible`, only what everyone
    listening heard them say: asked one-on-one, it stays one-on-one."""
    from .people import of
    out = {}
    recs = [r for r in of(mind.live("lessons"), who) if r.get("kind") == "like"
            and (audible is None or audible(r))]
    for r in sorted(recs, key=lambda r: r.get("last_t") or r.get("t") or ""):
        out[r.get("dim")] = {"value": r.get("value"), "t": r.get("last_t") or r.get("t"),
                             "quote": (r.get("src") or {}).get("quote"), "id": r["id"]}
    return out


def _same(mind, kind, who, key):
    for r in mind.live("lessons"):
        if r.get("kind") == kind and (r.get("who") or None) == (who or None) and \
                norm_key(r.get("text", "")) == key:
            return r
    return None


def _keep(mind, kind, text, quote, who=None, heard_by=None, **extra):
    key = norm_key(text)
    old = _same(mind, kind, who, key)
    if old is not None:
        recs = mind.stores["lessons"].load()
        for r in recs:
            if r.get("id") == old["id"]:
                r["times"] = int(r.get("times") or 1) + 1
                r["last_t"] = now_iso()
                if heard_by:   # said again in front of others: now they've heard it too
                    had = list(r.get("heard_by") or [])
                    r["heard_by"] = had + [k for k in heard_by if k not in had]
        mind.stores["lessons"].rewrite(recs)
        return old["id"]
    fields = {"text": text, "kind": kind, "times": 1}
    if who:
        fields["who"] = who
    if heard_by:
        fields["heard_by"] = list(heard_by)
    fields.update({k: v for k, v in extra.items() if v})
    rec = make_record("ls", {"kind": "exchange", "quote": quote[:200], "ref": None},
                      salience=0.8, **fields)
    return rec["id"] if mind.stores["lessons"].append(rec) else None


def heard(mind, text, who=None, heard_by=None, was=None):
    """Learn from what someone just said: a correction or something they've
    asked it not to do. Returns the lesson ids kept."""
    got = []
    name = mind.people.display(who) if who or mind.people.primary_name else "They"
    c = correction(text)
    if c:
        rid = _keep(mind, "correction", "%s corrected me: \"%s\"" % (name, c), text, who,
                    heard_by, was=(" ".join(str(was or "").split())[:200] or None))
        if rid:
            got.append(rid)
    p = preference(text)
    if p:
        rid = _keep(mind, "preference", "%s asked me not to %s." % (name, p), text, who, heard_by)
        if rid:
            got.append(rid)
    for dim, value in how(text):
        from .people import of
        for r in of(mind.live("lessons"), who):
            if r.get("kind") == "like" and r.get("dim") == dim and r.get("value") != value:
                mind.stores["lessons"].retire(r["id"], "changed")   # the newest word is the one
        rid = _keep(mind, "like", "%s likes it this way: %s." % (name, HOW_WORDS[(dim, value)]),
                    text, who, heard_by, dim=dim, value=value)
        if rid:
            got.append(rid)
    return got


# ── know-how ─────────────────────────────────────────────────────────────────
def _about(rec):
    """What a want was about, in a few words: 'go to the garden'."""
    kind, target = rec.get("kind"), rec.get("target")
    if rec.get("need"):
        return "charge" if rec.get("need") == "energy" else str(rec.get("need"))
    if kind == "go" and target:
        if rec.get("target_kind") == "person":
            return "find %s" % target
        return "go to %s%s" % ("" if target[:1].isupper() else "the ", target)
    if kind == "look" and target:
        return "look at the %s" % target
    if target:
        return "%s %s" % (kind or "do", target)
    text = re.sub(r"^I(?:'d| would)? (?:like|want|love|need) to |^I said I'd ", "",
                  rec.get("text", "")).rstrip(".")
    return re.split(r";| — | - | because | since |, as |, so ", text)[0].strip()[:80]


def from_outcome(mind, rec, outcome, note):
    """The body said how something it wanted went, with a note: know-how.
    Returns the lesson id, or None (no note, or declined)."""
    note = " ".join(str(note or "").split())[:200]
    if outcome not in ("done", "failed") or not note:
        return None
    from . import privacy
    from .body import here
    spot = here(mind)
    if privacy.off_record(mind) or privacy.is_private(mind, spot["name"] if spot else None) \
            or privacy.is_private(mind, rec.get("target")):
        return None   # off the record, or in a private room: nothing is kept, not even this
    about = _about(rec)
    how = "it worked" if outcome == "done" else "it didn't work"
    text = "When I tried to %s, %s: %s" % (about, how, note.rstrip(".") + ".")
    key = norm_key(text)
    old = _same(mind, "know-how", None, key)
    if old is not None:
        return _keep(mind, "know-how", text, note)
    rec_ = make_record("ls", {"kind": "record", "ref": rec.get("id")}, salience=0.7,
                       text=text, kind="know-how", about=about.lower(), outcome=outcome,
                       times=1, own=True)
    return rec_["id"] if mind.stores["lessons"].append(rec_) else None


def outcome_counts(mind, days=30.0):
    """{about: {"done": n, "failed": n}} from what the body reported,
    for how good it has been at things (days.py)."""
    from .privacy import _everything
    out = {}
    for r in _everything(mind, "intentions"):
        why = r.get("retired")
        if why not in ("done", "failed") or r.get("urgent"):
            continue
        if age_days(r.get("archived_t") or r.get("t")) > days:
            continue
        about = _about(r).lower()
        out.setdefault(about, {"done": 0, "failed": 0})[why] += 1
    return out


def for_want(mind, rec):
    """Lessons about the thing a want is about."""
    about = _about(rec).lower()
    return [r["text"] for r in mind.live("lessons")
            if r.get("kind") == "know-how" and r.get("about") == about][-2:]


# ── for the reply ────────────────────────────────────────────────────────────
def lines(mind, who=None, incoming_text=None, audible=None):
    """(corrections, preferences, know-how) lines for this turn."""
    from .people import of
    from .retrieval import _words
    words = set(_words(incoming_text or ""))
    mine = [r for r in of(mind.live("lessons"), who) if not r.get("own")]
    if audible:
        mine = [r for r in mine if audible(r)]
    corr = [r for r in mine if r.get("kind") == "correction"]
    near = [r for r in corr if words & set(_words(r.get("text", "")))]
    rest = [r for r in corr if r not in near]
    shown = (near + sorted(rest, key=lambda r: r.get("last_t") or r.get("t") or "",
                           reverse=True))[:MAX_SHOWN]
    from .envelope import ago
    c_lines = ["- %s (%s)" % (r["text"], ago(r.get("last_t") or r.get("t")) or "before")
               for r in shown]
    p_lines = ["- %s" % r["text"] for r in mine if r.get("kind") == "preference"][-MAX_SHOWN:]
    k_lines = []
    if words:
        for r in mind.live("lessons"):
            if r.get("kind") == "know-how" and words & set(_words(r.get("about", ""))):
                k_lines.append("- %s" % r["text"])
    return c_lines, p_lines, k_lines[-2:]
