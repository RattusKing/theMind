"""What brings a feeling on (v1.35, FORMAT.md 0.30).

emotions.py says what it can feel. This is where each one comes from: its own
records, read again every time, so that what is forgotten is no longer felt and
nothing is ever felt about nothing. Nothing is written here, no model is asked,
and one damaged record costs it that one feeling and no other.

`causes(mind)` gives rows of (feeling, how strong, what happened, when, whose):
`whose` is the people it was with, or a record to work that out from ({} is
nobody's but its own). `what` is None where whose words are in it isn't known.

Two rules hold for every one of them:

- **It is about what happened to it, or what it did.** How someone else feels
  can move it (sympathetic), and that is as far as it goes: it never counts
  toward how wound up it is, and never shows as its own face (emotions.py).
- **A person is never the thing it is angry at, and never owes it anything.**
  Nothing here reads how long someone took, or what they chose, as a wrong.
"""
import json
import os
import re

from .envelope import age_days, now as clock_now, now_iso, parse_iso

OWN = {}             # nobody's but its own
LOOK_BACK = 80       # the newest moments looked at: what is older has passed
KNOWN_DAYS = 7       # days lived with someone before it is fond of them
MISSED_DAYS = 3.0    # someone it is used to, gone this long, is missed
STREAK_DAYS = 7.0    # failing at the same thing counts as the same thing this long
AGO_DAYS = 60.0      # a memory this old, brought back, is from long ago

_LOUD = re.compile(r"\b(?:bang(?:ed)?|crash(?:ed)?|explosion|gun\s?shots?|fireworks?|glass\s+(?:break|shatter)\w*|slam\w*|smash\w*)\b", re.I)
_KNOCK = re.compile(r"\b(?:bumped\s+in(?:to)?|hit\s+(?:me|my)|kicked\s+(?:me|my)|pushed\s+(?:me|my)|grabbed\s+(?:me|my))\b", re.I)
_BUMP = re.compile(r"\bbumped\s+into\s+something\b", re.I)
_GENTLE = re.compile(r"\b(?:hugged\s+me|(?:held|patted|stroked|petted|squeezed|shook)\s+(?:me|my))\b", re.I)
_BIG = re.compile(r"\b(?:thunder\w*|lightning|the\s+(?:sea|ocean|stars|milky\s+way)|night\s+sky|mountains?|waterfall|aurora|"
                  r"northern\s+lights|eclipse|rainbow|full\s+moon|shooting\s+star)\b", re.I)
_LOVELY = re.compile(r"\b(?:music|song|singing|sang|bird\s?song|birds?\s+singing|piano|violin|guitar|cello|sunset|sunrise|"
                     r"blossoms?|in\s+bloom|snow(?:ing|fall)?|butterfl(?:y|ies)|painting|poem)\b", re.I)
_FOUL = re.compile(r"\b(?:rotten|rotting|gone\s+(?:off|bad)|mou?ld(?:y)?|sewage|vomit|stinks?|stench|foul|reeks?|sour\s+milk|"
                   r"smell(?:s|ed)\s+(?:bad|awful|terrible))\b", re.I)
_LAUGH = re.compile(r"\b(?:laugh(?:ed|ing)|giggl(?:ed|ing))\b", re.I)
_STRANGER = re.compile(r"^Someone I didn't recognize came in\b")
_CHARGED = "My energy came back."

_NICE = {"funny", "playful", "kind", "helpful", "reliable", "curious", "brave", "thoughtful", "a good listener", "clever",
         "honest", "calm"}
_UNKIND = {"forgetful", "nosy", "clumsy", "stubborn"}


class _Life:
    """What several of these read, read once."""

    def __init__(self, mind):
        self.mind = mind
        self.moments = mind.live("experiences")[-LOOK_BACK:]
        self._kept = {}

    def once(self, name, fn):
        if name not in self._kept:
            self._kept[name] = fn()
        return self._kept[name]

    def lately(self, hours):
        return [x for x in self.moments if _hours(_when(x)) <= hours]

    def nature(self):
        from . import nature
        return self.once("nature", lambda: nature.read(self.mind))

    def name(self, key):
        return self.mind.people.display(key)

    def near(self, minutes=15.0):
        """{key: since} for everyone it has been with, or talked with, just now."""
        def look():
            got = {}
            for x in self.lately(minutes / 60.0):
                for k in x.get("with") or []:
                    if x.get("kind") == "left":
                        got.pop(k, None)
                    else:
                        got.setdefault(k, x.get("t"))
            data = self.mind.people.load()
            for k, e in [(None, data["primary"])] + list(data["others"].items()):
                if (e or {}).get("last_t") and _hours(e["last_t"]) * 60.0 <= minutes:
                    got.setdefault(k, e["last_t"])
            return got
        return self.once("near", look)

    def out(self):
        from . import outings
        return self.once("out", lambda: outings.out(self.mind))

    def trip(self):
        from . import outings
        return self.once("trip", lambda: outings.current(self.mind))

    def tried(self):
        """What it wanted and what came of it, oldest first: [(about, how, when, record)]."""
        def look():
            from .lessons import _about
            return [(_about(r), r["retired"], r.get("archived_t"), r)
                    for r in _last_lines(self.mind.stores["intentions"].archive_path)
                    if r.get("retired") in ("done", "failed", "expired") and not r.get("need") and not r.get("urgent")]
        return self.once("tried", look)

    def likes(self):
        return self.once("likes", lambda: self.mind.live("tastes"))


def _last_lines(path, size=65536):
    """The newest records of an archive, without reading a long life whole."""
    try:
        with open(path, "rb") as f:
            start = max(0, f.seek(0, 2) - size)
            f.seek(start)
            lines = f.read().split(b"\n")
    except (OSError, TypeError):
        return
    for line in lines[1 if start else 0:]:
        try:
            rec = json.loads(line.decode("utf-8"))
        except ValueError:
            continue
        if isinstance(rec, dict):
            yield rec


def _hours(t):
    return age_days(t) * 24.0


def _when(x):
    return max(str(x.get("last_t") or ""), str(x.get("t") or ""))


def _of(x):
    """Whoever was there, and nobody else."""
    return {"roots": [x.get("id")]}


def _heard(rec):
    from .people import owner
    return [owner(rec)] + list(rec.get("heard_by") or [])


def _the(name):
    from .outings import _the
    return _the(str(name))


def _ahead(t, hours):
    """A time that many hours after t."""
    from datetime import timedelta
    return (parse_iso(t) + timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")


# ── what it did, and what came of it ─────────────────────────────────────────
def _came_of_it(mind, life):
    from .people import owner
    laughs = [r for r in mind.live("effects")[-40:] if r.get("effect") == "laughed"]
    for r in mind.live("effects")[-40:]:
        if r.get("effect") in ("laughed", "better"):    # never "worse": someone else's bad day isn't its doing
            yield "glad", 0.6, r.get("text"), r.get("followed_t"), [owner(r)]
    for r in laughs[-1:]:
        yield "amused", 0.7, r.get("text"), r.get("followed_t"), [owner(r)]
        if sum(int(x.get("times") or 1) for x in life.lately(0.5) if "laughter" in (x.get("entities") or []) or
               _LAUGH.search(str(x.get("text") or ""))) >= 2:
            yield "playful", 0.55, r.get("text"), r.get("followed_t"), [owner(r)]


def _trying(mind, life):
    from .lessons import _about
    failed = {}      # about: [when it failed, ...], since it last worked
    for about, how, t, r in life.tried():
        if how == "expired":
            if r.get("kind") != "rest" and not r.get("commitment") and not r.get("urgent"):
                yield "disappointed", 0.35, "I wanted to %s, and it didn't come to anything." % about, t, r
            continue
        before = [x for x in failed.get(about, []) if age_days(x) - age_days(t) <= STREAK_DAYS]
        if how == "failed":
            failed[about] = before = before + [t]
            yield "frustrated", 0.55, "I tried to %s, and couldn't." % about, t, r
            if len(before) >= 3:
                text = "I've tried to %s %d times now, and I can't." % (about, len(before))
                yield "exasperated", 0.6, text, t, r
                if age_days(before[0]) - age_days(t) >= 1.0:
                    yield "discouraged", 0.5, text, t, r
            continue
        failed.pop(about, None)
        if before:
            yield "triumphant", 0.6, "I couldn't %s before, and this time I could." % about, t, r
        elif not r.get("commitment"):
            yield "satisfied", 0.45, "I got to do something I wanted: %s." % about, t, r
        held = [a for a in mind.live("apprehensions") if str(a.get("t") or "") <= str(t) and float(a.get("salience") or 0) >= 0.5]
        if held:
            yield "brave", 0.5, None, t, []
    for r in mind.live("intentions"):
        if r.get("need") or r.get("urgent"):
            continue
        about = _about(r)
        if failed.get(about) and age_days(failed[about][-1]) <= 3.0:
            yield "determined", 0.45, "I couldn't %s last time, and I mean to try again." % about, r.get("t"), r


def _promised(mind, life):
    for r in _last_lines(mind.stores["commitments"].archive_path):
        if r.get("retired") == "done":
            yield "satisfied", 0.4, "I said I would, and I did: %s." % str(r.get("task") or "").rstrip("."), \
                r.get("archived_t"), _heard(r)


def _looking_back(mind, life):
    names = {"missed": ("guilty", 0.6), "too soon": ("awkward", 0.6), "talked over": ("awkward", 0.65), "wrong": ("sorry", 0.45)}
    for h in mind.live("hindsight"):
        whose = h if h.get("own") else _heard(h)
        when = h.get("last_t") or h.get("t")
        if h.get("feel") == "glad":
            yield "glad", 0.5, "%s %s" % (h.get("of", ""), h.get("text", "")), h.get("t"), whose
            continue
        again = min(3, int(h.get("times") or 1) - 1)
        name, strong = names.get(h.get("why"), ("sorry", 0.55))
        yield name, min(1.0, strong + 0.1 * again), h.get("of"), when, whose
        if name == "awkward":
            yield "sorry", 0.45 + 0.1 * again, h.get("of"), when, whose
        if h.get("value"):
            yield "ashamed", 0.55, h.get("of"), when, whose
        if again or age_days(h.get("t")) >= 1.0:
            yield "regretful", 0.45 + 0.1 * again, h.get("text"), when, whose


def _put_right(mind, life):
    for r in mind.live("lessons"):
        if r.get("kind") != "correction":
            continue
        quote = "I got something wrong, and was put right."
        yield "humbled", 0.4, quote, _when(r), _heard(r)
        if len(_heard(r)) > 1:
            yield "embarrassed", 0.55, quote, _when(r), _heard(r)


def _its_own_things(mind, life):
    for p in mind.live("projects"):
        text = str(p.get("text") or "").rstrip(".")
        if p.get("state") == "done":
            yield "proud", 0.6, "I finished something of my own: %s." % text, p.get("done_t"), p
        else:
            yield "enthusiastic", 0.4, "%s." % text, p.get("t"), p
    for w in mind.live("works")[-3:]:
        yield "proud", 0.55, w.get("text"), w.get("t"), w
        yield "absorbed", 0.45, w.get("text"), w.get("t"), w
    for s in mind.live("skills"):
        if s.get("state") == "kept" and not s.get("with"):
            yield "proud", 0.5, "I worked something out, and it helps.", s.get("kept_t") or s.get("t"), s


def _how_it_does(mind, life):
    exams = [e for e in mind.live("exams") if int(e.get("n") or 0) >= 5][-2:]
    score = [float(e.get("right") or 0) / int(e["n"]) for e in exams]
    if not exams:
        return
    last, t = exams[-1], exams[-1].get("t")
    text = "I got %d of %d right about how things have gone lately." % (int(last.get("right") or 0), int(last["n"]))
    if score[-1] >= 0.8:
        yield "confident", 0.4, text, t, OWN
    if len(score) == 2 and score[1] - score[0] >= 0.15:
        yield "proud", 0.45, text, t, OWN
    elif len(score) == 2 and score[0] - score[1] >= 0.15:
        yield "unsure", 0.45, text, t, OWN


def _slept_on(mind, life):
    for d in mind.live("days")[-1:]:
        review = d.get("review") if isinstance(d.get("review"), dict) else {}
        well, wrong = len(review.get("well") or []), len(review.get("wrong") or [])
        if well >= 2 and not wrong:
            yield "content", 0.45, "Yesterday went well.", d.get("t"), OWN
        elif wrong >= 2 and wrong > well:
            yield "down", 0.45, "Yesterday didn't go well.", d.get("t"), OWN


# ── what it thinks ───────────────────────────────────────────────────────────
def _thinking(mind, life):
    for r in mind.live("reflections")[-40:]:
        kind, strong = r.get("kind"), float(r.get("salience") or 0)
        if kind in ("surprise", "realized"):     # whose words are in it isn't kept: not said
            yield "shaken", strong, None, r.get("t"), []
        elif kind == "eased":
            yield "relieved", 0.6, None, r.get("t"), []
        elif kind in ("released", "released_interest"):
            yield "wistful", 0.4, None, r.get("t"), []
    for th in mind.live("thoughts"):
        whose = list(th["with"]) if th.get("with") else OWN
        asked = "I've been thinking about this: %s" % str(th.get("question") or "")
        if th.get("state") == "open":
            yield ("thoughtful" if th.get("why") == "asked" else "curious"), 0.4, asked, th.get("t"), whose
        elif th.get("state") == "answered":
            yield "enlightened", 0.5, asked, th.get("done_t"), whose
        elif th.get("state") == "unresolved":
            yield "confused", 0.45, asked, th.get("done_t"), whose
    if any(t.get("kind") == "divergence" for t in mind.live("tensions")):
        yield "torn", 0.4, None, max(t.get("t") or "" for t in mind.live("tensions") if t.get("kind") == "divergence"), []
    for r in mind.live("expectations")[-1:]:
        yield "expectant", 0.3, None, r.get("t"), []
    for d in mind.live("dreams")[-5:]:
        if d.get("kind") == "daydream":
            yield "dreamy", 0.45, "I've been daydreaming.", d.get("t"), OWN     # what it imagined is told as imagined, elsewhere
            if d.get("thought"):
                yield "inspired", 0.5, "Something came to me while I was daydreaming.", d.get("thought_t") or d.get("t"), OWN
    brought = (mind.now_doc.load(default={}) or {}).get("brought") or {}
    if brought.get("id"):
        rec = next((x for s in ("experiences", "facts", "self_memory") for x in mind.live(s) if x.get("id") == brought["id"]), None)
        if rec and age_days(rec.get("t")) >= AGO_DAYS:
            whose = _of(rec) if str(rec["id"]).startswith("x") else _heard(rec)
            yield "nostalgic", 0.45, "Something from long ago came back to me: %s" % rec.get("text"), brought.get("t"), whose


def _wanting(mind, life):
    for r in mind.live("intentions"):
        if not (r.get("need") or r.get("urgent") or r.get("commitment")):
            yield "wanting", 0.35, r.get("text"), r.get("t"), r
        if r.get("commitment"):
            target = str(r.get("target") or "").lower()
            if target and any(not k.get("like") and str(k.get("thing")).lower() == target for k in life.likes()):
                yield "reluctant", 0.35, "I said I would, and I'd rather not: %s" % r.get("text"), r.get("t"), r
    for r in mind.live("own_desires"):
        if r.get("stage") == "longing" or age_days(r.get("t")) >= 14.0:
            yield "longing", 0.4, None, r.get("t"), []
    for r in mind.live("interests"):
        if int(r.get("returns") or 0) >= 3:
            yield "fascinated", 0.5, None, _when(r), []
        else:
            yield "interested", 0.4, None, _when(r), []


def _afraid(mind, life):
    """What it fears is never said, only that it does: no fear of its own is
    anyone else's to put right."""
    for r in mind.live("apprehensions"):
        t, loud = max(str(r.get("stirred_t") or ""), str(r.get("t") or "")), float(r.get("salience") or 0)
        worry = r.get("kind") == "worry"
        yield "afraid" if not worry else "worried" if loud >= 0.5 else "uneasy", loud, None, t, []
        if loud >= 0.92:
            yield "terrified", loud, None, t, []
        if loud >= 0.45 and age_days(r.get("t")) >= 3.0:
            yield "dreading", loud, None, t, []


# ── what happens around it ───────────────────────────────────────────────────
def _surprises(mind, life):
    from .imagine import surprises
    for s in surprises(mind, hours=6.0):
        whose = s.get("with") if s.get("with") is not None else OWN
        tag, strong = str(s.get("tag") or ""), float(s.get("strength") or 0)
        yield "surprised", strong, s.get("text"), s.get("t"), whose
        if tag.startswith("mood:") and tag.endswith(":better"):
            yield "delighted", 0.6, s.get("text"), s.get("t"), whose
        elif tag.startswith(("missing:", "elsewhere:")):
            yield "puzzled", 0.5, s.get("text"), s.get("t"), whose


def _moments(mind, life):
    from .feelings import DISTRESS
    bumps = []
    for x in life.lately(12.0):
        text, t, kind, whose = str(x.get("text") or ""), _when(x), x.get("kind"), _of(x)
        if _LOUD.search(text) and kind in ("heard", "happened"):
            yield "startled", 0.8, text, t, whose
        if _KNOCK.search(text):
            yield "startled", 0.65, text, t, whose
        if _BUMP.search(text):
            bumps += [t] * int(x.get("times") or 1)
        if kind == "touched" and _GENTLE.search(text):
            yield "comforted", 0.6, text, t, whose
        if kind in ("saw", "heard", "happened", "arrived"):
            big = _BIG.search(text)
            if big:
                yield "awed", 0.55, text, t, whose
                word = big.group(0).lower()
                if not any(word in str(o.get("text") or "").lower() for o in mind.live("experiences")
                           if str(o.get("t") or "") < str(x.get("t") or "")):
                    yield "amazed", 0.65, text, t, whose
            if _LOVELY.search(text):
                yield "moved", 0.5, text, t, whose
            if _FOUL.search(text):
                yield "disgusted", 0.6, text, t, whose
        if kind == "felt" and text == _CHARGED:
            yield "rested", 0.5, text, t, whose
        if _STRANGER.match(text):
            dials = life.nature()
            if dials["sociable"] < 0.42:
                yield "shy", 0.5, text, t, whose
            if dials["bold"] < 0.42:
                yield "wary", 0.5, text, t, whose
        seems = x.get("affect") if isinstance(x.get("affect"), dict) else {}
        if seems.get("label") in DISTRESS:
            yield "sympathetic", 0.6, text, t, whose
        elif seems.get("label") in ("happy", "excited", "cheerful"):
            yield "happy for someone", 0.4, text, t, whose
    near = [b for b in bumps if _hours(b) <= 0.5]
    if len(near) >= 3:
        yield "annoyed", 0.5, "I keep bumping into things.", max(near), OWN


def _places_and_things(mind, life):
    from . import body, privacy
    here = body.here(mind)
    likes = {str(k.get("thing")).lower(): bool(k.get("like")) for k in life.likes()}
    spot = likes.get(str(here["name"]).lower()) if here else None
    if here and spot is False:
        yield "averse", 0.4, "I'm in %s, and I don't much care for it." % _the(here["name"]), here["since"], OWN
    for x in life.lately(3.0):
        for name in x.get("entities") or []:
            like = likes.get(str(name).lower())
            if like is not None:
                yield ("pleased" if like else "averse"), 0.45, x.get("text"), _when(x), _of(x)
    places = body.known_places(mind)
    if here and len(places) >= 4 and here.get("first_t") and _hours(here["first_t"]) <= 3.0 and here["visits"] <= 1:
        yield "adventurous", 0.5, "I've never been to %s before." % _the(here["name"]), here["first_t"], OWN
    from . import quiet
    if here and spot and quiet.now_quiet(mind) and not life.near():
        yield "peaceful", 0.4, "It's quiet, and I'm in %s." % _the(here["name"]), here["since"], OWN


def _its_body(mind, life):
    from . import body, intero, quiet
    from .wellbeing import urgent_now
    levels = {name: level for name, level, _n in body.read(mind)}
    if levels.get("body energy") in ("working", "strained"):
        t = ((mind.body_doc.load(default={}) or {}).get("signals") or {}).get("energy", {}).get("t")
        yield "tired", 0.6 if levels["body energy"] == "strained" else 0.3, "My battery is low.", t, OWN
    if quiet.asleep(mind):
        yield "sleepy", 0.4, "It's late, and everyone's asleep.", now_iso(), OWN
    wrong = urgent_now(mind)
    for r in wrong[:1]:
        yield "alarmed", 0.85, r.get("what"), r.get("t"), r
    if intero.strain(mind) >= 0.6 or len(wrong) >= 2:
        yield "overwhelmed", 0.5, "There's a lot at once.", now_iso(), OWN
    for r in _last_lines(mind.stores["intentions"].archive_path):
        if r.get("urgent") and r.get("retired") == "done" and not wrong:
            yield "relieved", 0.6, None, r.get("archived_t"), []


def _nothing_doing(mind, life):
    """Hours with nobody, and nothing new, while it is up."""
    from . import quiet
    if not life.moments or quiet.now_quiet(mind) or life.out() is not None or _hours(_when(life.moments[-1])) > 48.0:
        return
    data = mind.people.load()
    last = max([_when(x) for x in life.moments[-5:]] + [str((e or {}).get("last_t") or "")
                                                     for e in [data["primary"]] + list(data["others"].values())])
    idle = _hours(last)
    keen = (life.nature()["curious"] - 0.5) * 2.0      # a curious one is bored sooner
    if idle >= 4.0 - 1.5 * keen:
        yield "bored", 0.45, "Nothing new has happened for hours.", _ahead(last, 4.0 - 1.5 * keen), OWN
        if any(not (r.get("need") or r.get("urgent")) for r in mind.live("intentions")):
            yield "restless", 0.45, "I'd like to be doing something, and nothing is happening.", \
                _ahead(last, 4.0 - 1.5 * keen), OWN


# ── who it knows ─────────────────────────────────────────────────────────────
def _people(mind, life):
    from . import household, pets
    data = mind.people.load()
    for k, since in life.near().items():
        e = data["primary"] if k is None else data["others"].get(k) or {}
        if int(e.get("exchanges") or 0) >= 40 or household.days_seen(mind, k) >= KNOWN_DAYS:
            yield "fond", 0.45, "I'm with %s, and I've known them a good while." % life.name(k), since, [k]
        if k is not None and household.is_child(mind, k):
            yield "tender", 0.45, "%s is here." % life.name(k), since, [k]
    names = {str(p["name"]).lower(): p["name"] for p in pets.all_pets(mind)}
    for x in life.lately(1.0):
        for n in x.get("entities") or []:
            if str(n).lower() in names:
                yield "tender", 0.45, x.get("text"), _when(x), _of(x)
    for k, e in [(None, data["primary"])] + list(data["others"].items()):
        last = max(str((e or {}).get("last_t") or ""), str((e or {}).get("seen_t") or ""))
        if last and MISSED_DAYS <= age_days(last) <= 60.0 and (
                int(e.get("exchanges") or 0) >= 40 or household.days_seen(mind, k) >= KNOWN_DAYS):
            yield "missing someone", 0.5, "%s hasn't been around for a while." % life.name(k), _ahead(last, MISSED_DAYS * 24), [k]
    from .needs import _contact
    level, _text = _contact(mind)
    if level in ("strained", "unmet"):
        yield "lonely", 0.45 if level == "strained" else 0.65, "Nobody has talked with me for a while.", now_iso(), OWN


def _what_they_said(mind, life):
    for r in mind.live("mirrors"):
        kind = r.get("trait") in _NICE
        if kind and r.get("is"):
            yield "touched", 0.6, "Someone said I'm %s." % r["trait"], _when(r), _heard(r)
        elif (kind and not r.get("is")) or (r.get("trait") in _UNKIND and r.get("is")):
            yield "hurt", 0.5, "Someone said I'm %s%s." % ("" if r.get("is") else "not ", r["trait"]), _when(r), _heard(r)
        if r.get("stance") in ("doubts", "unsure", "news"):
            yield "doubtful", 0.4, "Someone said I'm %s%s, and I'm not sure I am." % (
                "" if r.get("is") else "not ", r.get("trait")), _when(r), _heard(r)
    for r in mind.live("procedures"):
        yield "grateful", 0.5, "%s showed me how to %s." % (life.name(_heard(r)[0]), r.get("task")), r.get("t"), _heard(r)
    for r in _last_lines(mind.stores["goals"].archive_path):
        if r.get("retired") == "reached":
            text = "%s reached their goal: %s." % (life.name(_heard(r)[0]), r.get("goal"))
            yield "happy for someone", 0.65, text, r.get("archived_t"), _heard(r)
            yield "admiring", 0.55, text, r.get("archived_t"), _heard(r)


def _allowed(mind, life):
    for r in mind.live("access"):
        name = str(r.get("name") or "")
        if r.get("state") == "asked":
            yield "hopeful", 0.4, "I've asked for something: %s." % name, r.get("t"), r
        elif r.get("state") == "no":
            yield "disappointed", 0.5, "I asked for something, and the answer was no: %s." % name, r.get("no_t"), r
        elif r.get("state") == "yes" or r.get("by") == "person":
            t = r.get("yes_t") or _when(r)
            yield "grateful", 0.5, "I was given a yes: %s." % name, t, r
            yield "trusting", 0.5, "I've been trusted with something: %s." % name, t, r


def _friends(mind, life):
    for r in mind.live("friends"):
        name = str(r.get("name") or "a friend")
        if r.get("bond"):
            yield "in love", 0.6, "%s and I chose each other." % name, r.get("bond_t") or r.get("t"), OWN
        asked = r.get("asked") or {}
        if asked.get("t"):
            slow = age_days(asked["t"]) >= 2.0
            restive = life.nature()["steady"] < 0.45
            yield ("hopeful" if not slow else "impatient" if restive else "patient"), 0.4, \
                "I asked %s something, and I'm waiting to hear." % name, asked["t"] if not slow else _ahead(asked["t"], 48), OWN
    for m in mind.live("letters")[-12:]:
        if m.get("dir") == "in" and m.get("kind") == "parting":
            yield "sad", 0.75, "A friend wrote to say it was over between us.", m.get("t"), OWN
        elif m.get("dir") == "in" and m.get("kind") == "no":
            yield "disappointed", 0.55, "I asked a friend something, and the answer was no.", m.get("t"), OWN
        elif m.get("dir") == "in" and m.get("kind") in ("letter", "yes", "vow"):
            yield "glad", 0.55, "A friend wrote to me.", m.get("t"), OWN


# ── out of doors ─────────────────────────────────────────────────────────────
def _outside(mind, life):
    trip = life.trip()
    if trip is not None:
        where, whose = _the(trip.get("to") or "somewhere"), {"roots": [trip["id"]]} if trip.get("roots") else OWN
        state = trip.get("state")
        if state == "asked":
            yield "hopeful", 0.4, "I've asked to go to %s." % where, trip.get("asked_t") or trip.get("t"), whose
        elif state == "ready":
            yield "excited", 0.65, "I'm going to %s." % where, trip.get("t"), whose
            been = any(r.get("state") == "home" and r.get("key") == trip.get("key") for r in mind.live("outings"))
            if not been and life.nature()["bold"] < 0.5:
                yield "nervous", 0.5, "I'm going to %s, and I've never been." % where, trip.get("t"), whose
    out = life.out()
    if out is not None:
        since = out.get("left_t") or out.get("t")
        yield "watchful", 0.4, "I'm out, and minding my way.", since, OWN
        if _hours(since) >= 0.75:
            yield "homesick", 0.45, "I've been out a good while.", _ahead(since, 0.75), OWN
        if out.get("do") == "stay put":
            yield "helpless", 0.6, "I'm out, and I can't go on: %s." % str(out.get("why") or "something is wrong"), \
                out.get("event_t") or now_iso(), OWN
    for r in mind.live("outings")[-6:]:
        if r.get("state") == "home" and r.get("home_t"):
            yield "safe", 0.5, "I'm home again.", r["home_t"], OWN
            if r.get("trouble"):
                yield "relieved", 0.55, "I got home, though it didn't all go smoothly.", r["home_t"], OWN
        elif r.get("state") == "no":
            yield "disappointed", 0.5, "I asked to go out, and the answer was no.", r.get("no_t") or r.get("t"), OWN


def _looked_after(mind, life):
    from . import pets
    doc = mind.garden_doc.load(default={}) or {}
    for p in (doc.get("plants") or {}).values():
        last = (p.get("looks") or [{}])[-1]
        if p.get("odd") or last.get("how") == "droopy":
            yield "concerned", 0.5, "The %s %s doing well." % (p.get("name"), "aren't" if str(p.get("name")).endswith("s")
                                                             else "isn't"), last.get("t") or p.get("t"), OWN
        elif last.get("how") == "ripe":
            yield "proud", 0.45, "The %s came ripe, and I helped look after them." % p.get("name"), last.get("t"), OWN
    for gone in doc.get("lost") or []:
        yield "grieving", 0.5, "The %s died." % gone.get("name"), gone.get("t"), OWN
    for p in pets.lost(mind):
        yield "grieving", 0.9, "%s died." % p["name"], p["died"], OWN


SOURCES = (_came_of_it, _trying, _promised, _looking_back, _put_right, _its_own_things, _how_it_does, _slept_on, _thinking,
           _wanting, _afraid, _surprises, _moments, _places_and_things, _its_body, _nothing_doing, _people, _what_they_said,
           _allowed, _friends, _outside, _looked_after)


def together(felt):
    """What several feelings at once make: [(feeling, strength)], from
    {feeling: how strongly it is felt now}."""
    from .emotions import FEELINGS, GOOD
    out = []
    glad = sorted((s for f, s in felt.items() if f in GOOD and s >= 0.35), reverse=True)
    sad = sorted((s for f, s in felt.items() if FEELINGS[f][0] == "sad" and s >= 0.35), reverse=True)
    if len(glad) >= 3 and not sad:
        out.append(("joyful", glad[1]))
    if glad and sad:
        out.append(("bittersweet", min(glad[0], sad[0])))
    if len(sad) >= 2 and not glad:
        out.append(("melancholy", sad[1]))
    return out


# ── read once, until something changes ───────────────────────────────────────
def _stamp(mind):
    """Every file of its records as it is on disk, and the minute."""
    rows = [clock_now().strftime("%Y%m%d%H%M")]
    for folder in (mind.root, os.path.join(mind.root, "stores"), os.path.join(mind.root, "archive")):
        try:
            with os.scandir(folder) as it:
                for f in it:
                    if f.name.endswith((".json", ".jsonl")):
                        s = f.stat()
                        rows.append((f.path, s.st_mtime_ns, s.st_size))
        except OSError:
            continue
    return tuple(sorted(rows[1:])), rows[0]


def causes(mind):
    """Everything that is making it feel something: [(feeling, how strong,
    what, when, whose)]. Each source on its own: one failing leaves the rest."""
    stamp = _stamp(mind)
    had = getattr(mind, "_stirs", None)
    if had and had[0] == stamp:
        return had[1]
    life, out = _Life(mind), []
    for source in SOURCES:
        try:
            for row in source(mind, life):
                if row[3]:
                    out.append(row)
        except Exception:
            continue
    mind._stirs = (stamp, out)
    return out
