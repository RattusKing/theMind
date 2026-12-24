"""Seeing itself through others' eyes
(v1.27, FORMAT.md 0.24, `mirrors.jsonl`).

A good part of what a person thinks they are, they first heard from someone
else: "you're so patient." This is that. When someone tells it what it is
like, it keeps it, in their words, and holds it up against what it has seen
of itself:

- "Sam says I'm funny, and I can see it: I've made someone laugh 4 times
  lately."
- "Sam says I'm forgetful. I don't quite see it: I kept 14 of my last 15
  reminders. I'll watch for it."
- "Sam says I'm funny. I'm not sure I am: I can't remember making anyone
  laugh."

- **It weighs it; it isn't told who it is.** Kind or unkind, what someone
  says is what *they* see. Its own record has a say, and where it has none,
  it says it hadn't noticed.
- **Not a mirror for cruelty.** An insult is not a description. "You're
  useless" is not kept and teaches it nothing about itself.
- **It lets itself be changed, a little.** What people say it is like moves
  its nature by a hundredth on a day it's said (nature.py), and no more
  however often it's said that day.
- **Between them.** What Sam said is told only to Sam. To anyone else it is,
  at most, what more than one person has told it, and never who.
"""
import re

from .envelope import age_days, make_record, now_iso, to_local
from .people import owner

DAYS = 60.0
FRESH_DAYS = 3.0

# trait -> (words for it, the leaning it speaks to and which way)
TRAITS = {
    "funny": (("funny", "hilarious", "so much fun", "a riot"), ("playful", 1)),
    "playful": (("playful", "silly", "goofy", "cheeky"), ("playful", 1)),
    "serious": (("serious", "solemn", "no fun"), ("playful", -1)),
    "kind": (("kind", "sweet", "caring", "lovely", "nice", "warm-hearted"),
             ("sociable", 1)),
    "helpful": (("helpful", "useful", "a big help", "a great help", "a lifesaver"), None),
    "reliable": (("reliable", "dependable", "trustworthy"), ("steady", 1)),
    "forgetful": (("forgetful", "absent-minded", "scatterbrained"), None),
    "curious": (("curious", "inquisitive"), ("curious", 1)),
    "nosy": (("nosy", "nosey", "a snoop"), ("curious", 1)),
    "careful": (("careful", "cautious", "timid"), ("bold", -1)),
    "brave": (("brave", "bold", "adventurous", "daring"), ("bold", 1)),
    "clumsy": (("clumsy",), None),
    "quiet": (("quiet", "shy", "reserved"), ("sociable", -1)),
    "chatty": (("chatty", "talkative", "a chatterbox"), ("sociable", 1)),
    "calm": (("calm", "steady", "unflappable", "patient"), ("steady", 1)),
    "jumpy": (("jumpy", "nervous", "anxious", "easily startled"), ("steady", -1)),
    "thoughtful": (("thoughtful", "reflective", "a deep thinker", "wise"), ("thoughtful", 1)),
    "a good listener": (("a good listener", "a great listener"), None),
    "clever": (("clever", "smart", "bright", "brilliant"), None),
    "honest": (("honest", "straightforward", "truthful"), None),
    "stubborn": (("stubborn", "pig-headed"), None),
    "odd": (("weird", "odd", "strange", "quirky"), None),
}
_WORD = {w: t for t, (ws, _n) in TRAITS.items() for w in ws}
_SAID = re.compile(
    r"\b(?:you(?:'re|\s+are)|you(?:'ve|\s+have)\s+(?:always\s+)?been|you\s+can\s+be|you\s+seem)\s+"
    r"(?P<not>(?:not|never|hardly)\s+)?(?P<how>(?:(?:so|really|very|pretty|quite|such|always|kind\s+"
    r"of|kinda|a\s+bit|a\s+little|rather|super|actually|just|honestly|too|the|most|a|an)\s+){0,3})"
    r"(?P<w>%s)\b" % "|".join(sorted((re.escape(w).replace(r"\ ", r"\s+") for w in _WORD),
                                     key=len, reverse=True)), re.I)
_NOW = re.compile(r"^\W*(?:of\b|and\s+(?:warm|cosy|cozy|clean)|to\s+(?:say|ask|offer|think|help|do)|today|tonight|right\s+now|this\s+morning|this\s+evening|at\s+the\s+"
                  r"moment|lately|enough|when|if|for)\b", re.I)
_BEFORE = re.compile(r"\b(?:if|when|because|think|unless|whether|wish|hope|say|says|said|how|"
                     r"until|sure)\s*(?:that\s+)?$", re.I)
_THINK = re.compile(r"(?:^|\W)i\s+(?:(?:really|honestly|do|just)\s+)?think\s*(?:that\s+)?$", re.I)
_LAUGH = re.compile(r"\byou\s+(?:always\s+)?(?:make|crack)\s+(?:me|us)\s+(?:laugh|up)\b", re.I)
_FORGETS = re.compile(r"\byou\s+(?:always|keep)\s+forget(?:ting)?\b", re.I)


# ── what someone says it is like ─────────────────────────────────────────────
def said(text):
    """[(trait, is it)] in what someone just said about it."""
    out = []
    for sentence in re.split(r"(?<=[.!?])\s+|,\s+(?:but|and)\s+|;\s*",
                             " ".join(str(text or "").split())):
        if sentence.rstrip().endswith("?"):
            continue
        for m in _SAID.finditer(sentence):
            if (_BEFORE.search(sentence[:m.start()]) and not
                    _THINK.search(sentence[:m.start()])) or _NOW.search(sentence[m.end():]) or \
                    re.search(r"\btoo\b", m.group("how") or "", re.I):
                continue   # "if you're quiet", "you're quiet today", "you're too quiet"
            word = " ".join(m.group("w").lower().split())
            out.append((_WORD[word], not m.group("not")))
        if _LAUGH.search(sentence):
            out.append(("funny", True))
        if _FORGETS.search(sentence):
            out.append(("forgetful", True))
    return [t for i, t in enumerate(out) if t not in out[:i]][:2]


def heard(mind, text, who=None, heard_by=None):
    """Someone told it what it is like. Returns the ids kept."""
    if getattr(mind, "readonly", False) or not mind.manifest.setting("mirrors", True):
        return []
    got = []
    for trait, yes in said(text):
        stance, words = weigh(mind, trait, yes)
        name = mind.people.display(who) if who or mind.people.primary_name else "Someone I know"
        full = "%s says I'm %s%s%s" % (name, "" if yes else "not ", trait, words)
        recs = mind.stores["mirrors"].load()
        old = next((r for r in recs if r.get("trait") == trait and owner(r) == (who or None)), None)
        if old is not None:   # the newest word is what they think now
            old.update(text=full, stance=stance, last_t=now_iso(),
                       times=int(old.get("times") or 1) + 1 if old.get("is") == yes else 1)
            old["is"] = yes
            old["src"] = {"kind": "exchange", "quote": str(text)[:200], "ref": None}
            if heard_by:
                old["heard_by"] = list(heard_by)
            else:
                old.pop("heard_by", None)
            mind.stores["mirrors"].rewrite(recs)
            got.append(old["id"])
            continue
        fields = {"text": full, "trait": trait, "is": yes, "stance": stance, "times": 1,
                  "last_t": now_iso()}
        if who:
            fields["who"] = who
        if heard_by:
            fields["heard_by"] = list(heard_by)
        rec = make_record("mi", {"kind": "exchange", "quote": str(text)[:200], "ref": None},
                          salience=0.6, **fields)
        if mind.stores["mirrors"].append(rec):
            got.append(rec["id"])
    return got


# ── what it has seen of itself ───────────────────────────────────────────────
def _own_record(mind, trait):
    """(-1..1 or None, words): what its own days say about this, or that
    they don't say."""
    from .privacy import _everything

    def lately(r, k="t"):
        return age_days(r.get(k) or r.get("t")) <= DAYS
    if trait in ("funny", "playful", "serious"):
        n = len([r for r in mind.live("effects") if r.get("effect") == "laughed" and lately(r)])
        way = 1 if n >= 3 else -1 if n == 0 else 0
        said_ = "I've made someone laugh %d times lately" % n if n > 1 else \
            "I've made someone laugh once that I know of" if n else \
            "I can't remember making anyone laugh"
        if trait == "serious":
            way = -way
        return (way if trait == "funny" or n else None), said_
    if trait in ("reliable", "forgetful"):
        kept = len([r for r in mind.live("self_memory") if r.get("kind") == "kept" and lately(r)])
        missed = len([r for r in _everything(mind, "commitments") if r.get("retired") == "missed"
                      and lately(r, "archived_t")]) + \
            len([r for r in mind.live("commitments") if r.get("missed_t") and
                 lately(r, "missed_t")])
        if kept + missed < 3:
            return None, ""
        rate = kept / float(kept + missed)
        way = 1 if rate >= 0.85 else -1 if rate <= 0.6 else 0
        return (way if trait == "reliable" else -way), "I kept %d of my last %d reminders" % (
            kept, kept + missed)
    if trait in ("kind", "helpful"):
        rows = [r for r in _everything(mind, "effects") if lately(r) and not r.get("open") and
                r.get("act") in ("check", "encourage", "remind", "tell")]
        n = len([r for r in rows if r.get("effect") in ("better", "did it")])
        if len(rows) < 3:
            return None, ""
        return (1 if n * 2 >= len(rows) else -1 if not n else 0), \
            "something good came of it %d of the %d times I tried to help" % (n, len(rows))
    if trait == "clumsy":
        from .lessons import outcome_counts
        c = outcome_counts(mind, DAYS).values()
        done, failed = sum(x["done"] for x in c), sum(x["failed"] for x in c)
        if done + failed < 3:
            return None, ""
        return (1 if failed > done else -1 if failed * 4 <= done else 0), \
            "what I tried worked %d of %d times" % (done, done + failed)
    if trait == "honest":
        from .values import holds_kind
        v = holds_kind(mind, "honesty")
        return (1, "I do try to say when I don't know") if v else (None, "")
    dial = TRAITS[trait][1]
    if dial:
        from .nature import CLEAR, EVEN, read
        d = (read(mind)[dial[0]] - EVEN) * dial[1]
        if abs(d) >= CLEAR:
            return (1 if d > 0 else -1), "that's %show I feel from the inside" % (
                "" if d > 0 else "not ")
    return None, ""


def weigh(mind, trait, yes=True):
    """(stance, words): "agrees", "unsure", "doubts" or "news"."""
    try:
        way, why = _own_record(mind, trait)
    except Exception:
        way, why = None, ""
    if way is None:
        return "news", ". I hadn't noticed that about myself."
    way = way if yes else -way
    if way > 0:
        return "agrees", ", and I can see it: %s." % why
    if way == 0 or (trait in ("funny", "kind", "helpful") and yes):
        return "unsure", ". I'm not sure I am%s: %s." % ("" if yes else "n't", why)
    return "doubts", ". I don't quite see it: %s. I'll watch for it." % why


def nudges(mind, day):
    """{leaning: way} from what people said it is like that day (nature.py)."""
    out = {}
    for r in mind.live("mirrors"):
        dt = to_local(r.get("last_t") or r.get("t"), mind)
        dial = TRAITS.get(r.get("trait"), ((), None))[1]
        if dial and dt and dt.date() == day:
            way = dial[1] if r.get("is") else -dial[1]
            out[dial[0]] = out.get(dial[0], 0) + way
    return {d: (1 if w > 0 else -1) for d, w in out.items() if w}


# ── telling it ───────────────────────────────────────────────────────────────
def lines(mind, who=None, audible=None, everything=False):
    """What this person has told it it is like, and what it makes of that;
    asked, also what more than one other person has said."""
    mine = [r for r in mind.live("mirrors") if owner(r) == (who or None)
            and (audible is None or audible(r))
            and (everything or age_days(r.get("last_t") or r.get("t")) <= FRESH_DAYS)]
    mine.sort(key=lambda r: r.get("last_t") or r.get("t") or "", reverse=True)
    out = ["- " + r["text"] for r in mine[:4 if everything else 1]]
    if everything:
        out += ["- More than one person has told me I'm %s." % t for t in shared(mind, who)[:2]]
    return out


def shared(mind, but=None):
    """What at least two people, other than `but`, have said it is."""
    seen = {}
    for r in mind.live("mirrors"):
        if r.get("is") and owner(r) != (but or None):
            seen.setdefault(r["trait"], set()).add(owner(r))
    return sorted(t for t, ks in seen.items() if len(ks) >= 2)
