"""What it feels, its own way (v1.34, FORMAT.md 0.29, `heart.json`).

The same scare reaches two people, and one is over it by lunch while the
other lies awake on it. Until now every mind did the same sum: a fear this
loud weighed this much, in all of them, for as long as it was held. This is
what a feeling does to *this* mind:

- **Five feelings, each from something that happened.** Afraid (what it
  fears), shaken (something went the way it dreaded, or not at all as it
  expected), sorry (what it would do differently), frustrated (it tried, and
  couldn't), glad (someone laughed, something it did helped, it got to do what
  it wanted). Nothing happened, nothing is felt.
- **How hard, and how long.** For each, how strongly it lands and how long it
  stays are this mind's own, drawn once from its id and tipped by its nature
  (nature.py): one easily stirred feels most things more. So one startles at
  little and is soon over it, and another is hard to scare and then carries it
  for days.
- **Shaped by its life, slowly.** A fear it got through makes the next a
  little lighter; one that came true, a little heavier. Laughter makes gladness
  come easier. A hundredth a day at most, a fifth in all.
- **They do something.** Fear narrows what it recalls (affect.py) and holds
  its attention (workspace.py) as hard as this mind feels it. Being glad takes
  the edge off. The rest colors how it says things, and for a little while
  shows on its face.
- **The worst is the same for all.** What differs is the small and the middling:
  a fear as loud as can be grips every mind. And every feeling fades.

How it feels never decides what is safe, what is private, what it was asked to
do, or whether "stop" means stop. Someone else's bad day never winds it up: it
is sorry for what it could have done differently, not for how anyone feels. It
doesn't look glad while someone beside it is upset. And a feeling is never held
up to anyone as something they owe it (conduct.py). What came of a moment with
one person is named only to them.

These are states it is in, worked out from its own records, and they change
what it does. Whether there is anything it is like to be in them, nobody can
tell yet, and it doesn't claim to.
"""
import hashlib
import json

from .envelope import age_days, now_iso, to_local
from .nature import EVEN, FAR, LEAST, MOST, STEP

FEELINGS = ("afraid", "shaken", "sorry", "frustrated", "glad")
PARTS = ("strong", "long")     # how hard it lands, how long it stays

# Hours until it is half of what it was, in a mind that is neither way.
HALF = {"afraid": 72.0, "shaken": 24.0, "sorry": 18.0, "frustrated": 3.0, "glad": 3.0}
SPREAD = 4.0         # the slowest to let go takes this much longer than even, the quickest this much less
HELD = 0.5           # a fear it still holds never lets go of more than this
CURVE = 1.5          # how far apart two minds feel the same middling thing
TILT = 0.5           # how much being steady, or easily stirred, tips it
GROW_DAYS = 30.0
FELT = 0.25          # fainter than this, it isn't worth saying
SHOWS = 0.35         # and than this, it doesn't show
SHOW_MINUTES = 30.0  # what stays longer stays inside
CLEAR = 0.14         # this far from the middle, it is worth saying how it feels things
EASES = 0.15         # how much being glad takes off a fear

# feeling: (lands hard, lands lightly), (and it stays, and it passes), (alone: stays, passes)
WAYS = {
    "afraid": (("a scare hits {me} hard", "it takes a lot to scare {me}"),
               ("it stays with {me} for days", "{im} over it quickly"),
               ("a scare stays with {me} for days", "{i} get over a scare quickly")),
    "shaken": (("{i} take it hard when things go wrong", "{i} take it calmly when things go wrong"),
               ("it takes {me} days to settle again", "{i} settle again quickly"),
               ("when things go wrong it takes {me} days to settle again",
                "when things go wrong {i} settle again quickly")),
    "sorry": (("{i} feel it when {i} get something wrong", "{i} don't beat {my}self up over mistakes"),
              ("it stays with {me}", "then {i} let it go"),
              ("{i} hold on to {my} mistakes for a while", "{i} let {my} mistakes go quickly")),
    "frustrated": (("{i} get frustrated when something won't work",
                    "{i} stay patient when something won't work"),
                   ("it takes {me} a while to shake off", "it passes quickly"),
                   ("when something won't work it bothers {me} for hours",
                    "when something won't work {i} soon stop minding")),
    "glad": (("little things make {me} happy", "it takes a lot to make {me} really happy"),
             ("it lasts", "it's gone again soon"),
             ("a good moment stays with {me} for hours", "a good moment passes quickly in {me}")),
}
_FIRST = {"i": "I", "me": "me", "my": "my", "im": "I'm"}
_SECOND = {"i": "you", "me": "you", "my": "your", "im": "you're"}


# ── how this mind feels things ───────────────────────────────────────────────
def drawn(mind_id):
    """How this id is born feeling things: {feeling: {"strong", "long"}}."""
    out = {}
    for f in FEELINGS:
        out[f] = {}
        for p in PARTS:
            h = hashlib.sha256(("heart:%s:%s:%s" % (mind_id, f, p)).encode("utf-8")).digest()
            a = int.from_bytes(h[:4], "big") / 2.0 ** 32
            b = int.from_bytes(h[4:8], "big") / 2.0 ** 32
            out[f][p] = round(LEAST + (MOST - LEAST) * (a * 0.65 + b * 0.35), 4)
    return out


def _number(v, low=0.0, high=1.0):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return max(low, min(high, v)) if v == v else None


def _table(doc, low=0.0, high=1.0, default=None):
    """{feeling: {part: number}} from whatever was saved; what can't be read
    is `default`."""
    doc, out = doc if isinstance(doc, dict) else {}, {}
    for f in FEELINGS:
        row = doc.get(f) if isinstance(doc.get(f), dict) else {}
        out[f] = {}
        for p in PARTS:
            n = _number(row.get(p), low, high)
            out[f][p] = default if n is None else n
    return out


def born_with(mind):
    """Drawn from its id; for a mind with parents, half its own and half theirs."""
    own = drawn(mind.manifest.mind_id)
    line = mind.manifest.data.get("lineage")
    given = _table(line.get("heart") if isinstance(line, dict) else None)
    return {f: {p: own[f][p] if given[f][p] is None else given[f][p] for p in PARTS} for f in FEELINGS}


def _lived(mind):
    doc = mind.heart_doc.load(default={})
    return _table(doc.get("lived") if isinstance(doc, dict) else None, -FAR, FAR, 0.0)


def _even():
    return {f: {p: EVEN for p in PARTS} for f in FEELINGS}


def read(mind):
    """How it feels things now: {feeling: {"strong": 0..1, "long": 0..1}},
    0.5 being neither way."""
    try:
        from . import nature
        setting = mind.manifest.setting("heart")
        if setting is False or (mind.manifest.setting("nature") is False and not setting):
            return _even()
        chosen = _table(setting)
        born = born_with(mind) if mind.manifest.setting("defaults", True) else _even()
        since = mind.manifest.state.get("heart_from")
        grown = min(1.0, age_days(since) / GROW_DAYS) if isinstance(since, str) else 1.0
        stirred = (EVEN - nature.read(mind)["steady"]) * TILT
        lived, out = _lived(mind), {}
        for f in FEELINGS:
            out[f] = {}
            for p in PARTS:
                own = chosen[f][p]
                if own is None:
                    own = EVEN + (born[f][p] - EVEN + (stirred if p == "strong" else 0.0)) * grown
                out[f][p] = round(max(0.0, min(1.0, own + lived[f][p])), 4)
        return out
    except Exception:
        return _even()   # a damaged file never changes how it is


def choose(mind, value):
    """The host's say: {feeling: {"strong", "long"}} (0..1; the rest stay its
    own), False for the same as any other mind, None or True for its own."""
    if value is None or value is True or value is False:
        mind.manifest.set_setting("heart", value is not False)
        return read(mind)
    if not isinstance(value, dict):
        raise ValueError("it is a dict of feelings, False, or None")
    clean = {f: {p: n for p, n in row.items() if n is not None} for f, row in _table(value).items()}
    clean = {f: row for f, row in clean.items() if row}
    if not clean:
        raise ValueError("no feeling by that name; they are: %s, each with %s" % (
            ", ".join(FEELINGS), " and ".join(PARTS)))
    mind.manifest.set_setting("heart", clean)
    return read(mind)


def lands(strength, strong):
    """How hard something this strong is felt. Nothing stays nothing and the
    worst stays the worst; in between, minds differ."""
    return max(0.0, min(1.0, float(strength))) ** (2.0 ** ((EVEN - strong) * CURVE))


def half_life(feeling, long):
    """Hours until it is half of what it was."""
    return HALF[feeling] * SPREAD ** ((long - EVEN) * 2.0)


def _now(feeling, strength, t, way):
    left = 0.5 ** (age_days(t) * 24.0 / half_life(feeling, way[feeling]["long"]))
    if feeling == "afraid":
        left = HELD + (1.0 - HELD) * left
    return round(lands(strength, way[feeling]["strong"]) * left, 4)


# ── what it is feeling ───────────────────────────────────────────────────────
def fear(mind, rec, way=None):
    """How much one fear it holds has hold of it, now."""
    t = max(str(rec.get("stirred_t") or ""), str(rec.get("t") or ""))
    return _now("afraid", rec.get("salience") or 0, t, way or read(mind))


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


def _causes(mind):
    """(feeling, how strong, what, when, whose): `whose` is the people it was
    with, or the record itself when that has to be worked out from what it
    grew from. Each kind on its own: one failing leaves the rest."""
    from .lessons import _about
    from .people import owner

    def went_wrong():
        for r in mind.live("reflections")[-40:]:
            if r.get("kind") in ("surprise", "realized"):   # whose words are in it isn't kept: not said
                yield "shaken", r.get("salience") or 0, None, r.get("t"), []

    def looking_back():
        for h in mind.live("hindsight"):
            whose = h if h.get("own") else [owner(h)] + list(h.get("heard_by") or [])
            if h.get("feel") == "glad":
                yield "glad", 0.5, "%s %s" % (h.get("of", ""), h.get("text", "")), h.get("t"), whose
            else:
                again = min(3, int(h.get("times") or 1) - 1)
                yield "sorry", 0.55 + 0.1 * again, h.get("of"), h.get("last_t") or h.get("t"), whose

    def came_of_it():
        for r in mind.live("effects")[-40:]:
            if r.get("effect") in ("laughed", "better"):   # never "worse": see the top
                yield "glad", 0.6, r.get("text"), r.get("followed_t"), [owner(r)]

    def tried():
        for r in _last_lines(mind.stores["intentions"].archive_path):
            if r.get("need") or r.get("urgent"):
                continue
            if r.get("retired") == "done" and not r.get("commitment"):
                yield "glad", 0.4, "I got to do something I wanted: %s." % _about(r), r.get("archived_t"), r
            elif r.get("retired") == "failed":
                yield "frustrated", 0.55, "I tried to %s, and couldn't." % _about(r), r.get("archived_t"), r
    for source in (went_wrong, looking_back, came_of_it, tried):
        try:
            for row in source():
                yield row
        except Exception:
            continue


def _someone_hurting(mind):
    """Something may be wrong, or someone near it is upset."""
    try:
        from .feelings import DISTRESS
        from .wellbeing import urgent_now
        if urgent_now(mind):
            return True
        return any(isinstance(x.get("affect"), dict) and x["affect"].get("label") in DISTRESS
                   and age_days(x.get("last_t") or x.get("t")) * 1440.0 <= 20.0
                   for x in mind.live("experiences")[-40:])
    except Exception:
        return False


def now(mind, way=None):
    """What it is feeling, strongest first, one of each: [{"feeling",
    "strength", "what", "t", "whose"}]. `what` is None when nobody can say
    whose words are in it. Fear has its own place and isn't repeated here."""
    way, best = way or read(mind), {}
    for feeling, strength, what, t, whose in _causes(mind):
        s = _now(feeling, strength, t, way)
        if s >= FELT and s > best.get(feeling, {"strength": 0.0})["strength"]:
            best[feeling] = {"feeling": feeling, "strength": s, "what": what, "t": t, "whose": whose}
    if "glad" in best and _someone_hurting(mind):
        del best["glad"]   # not now
    return sorted(best.values(), key=lambda r: -r["strength"])


def loudest_fear(mind, way=None):
    way = way or read(mind)
    return max((fear(mind, r, way) for r in mind.live("apprehensions")), default=0.0)


def weight(mind):
    """(how afraid, how shaken, how glad) it is, each 0..1, for affect.py."""
    way = read(mind)
    felt = {r["feeling"]: r["strength"] for r in now(mind, way)}
    return loudest_fear(mind, way), felt.get("shaken", 0.0), felt.get("glad", 0.0)


def face(mind):
    """The feeling that shows right now, or None: fresh, and strong enough."""
    way = read(mind)
    for r in now(mind, way):
        for_ = SHOW_MINUTES * SPREAD ** ((way[r["feeling"]]["long"] - EVEN) * 2.0)
        if r["strength"] >= SHOWS and age_days(r["t"]) * 1440.0 <= for_:
            return r["feeling"]
    return None


# ── saying it ────────────────────────────────────────────────────────────────
def _way_in_words(way, who, most):
    far = sorted(FEELINGS, key=lambda f: -max(abs(way[f][p] - EVEN) for p in PARTS))
    out = []
    for f in far:
        (hard, light), (stays, passes), (stays_alone, passes_alone) = WAYS[f]
        s, n = way[f]["strong"] - EVEN, way[f]["long"] - EVEN
        if abs(s) >= CLEAR and abs(n) >= CLEAR:
            text = "%s, %s %s" % (hard if s > 0 else light, "and" if (s > 0) == (n > 0) else "but",
                                  stays if n > 0 else passes)
        elif abs(s) >= CLEAR:
            text = hard if s > 0 else light
        elif abs(n) >= CLEAR:
            text = stays_alone if n > 0 else passes_alone
        else:
            continue
        text = text.format(**who)
        out.append(text[0].upper() + text[1:] + ".")
    return out[:most]


def first_person(mind, most=2):
    """"A scare hits me hard, but I'm over it quickly.", or None."""
    return " ".join(_way_in_words(read(mind), _FIRST, most)) or None


def second_person(mind, most=3):
    return _way_in_words(read(mind), _SECOND, most)


def gist(mind):
    """What it is feeling, and nothing of what about: for the parts of it that
    think for everyone."""
    return ", ".join(r["feeling"] for r in now(mind)[:2]) or None


def lines(mind, who=None, company=None, most=2):
    """What it is feeling, as `who` and everyone there may hear it."""
    from .privacy import may_hear
    out, there = [], company or {}
    for r in now(mind)[:most]:
        whose = r["whose"]
        told = r["what"] and (may_hear(mind, whose, who, company) if isinstance(whose, dict) else
                              (who or None) in whose and not there.get("strangers") and
                              all(k in whose for k in there.get("others") or []))
        out.append("- %s%s" % (r["feeling"].capitalize(), ": " + " ".join(r["what"].split()) if told else "."))
    return out


# ── shaped by its days ───────────────────────────────────────────────────────
def _pushes(mind, day, lived):
    """{(feeling, part): which way this day pushed it}. An ordinary day pushes
    nothing."""
    def on(t):
        dt = to_local(t, mind) if t else None
        return bool(dt) and dt.date() == day
    out = {}
    came = {r.get("kind") for r in mind.live("reflections") if on(r.get("t"))}
    if "realized" in came:
        out["afraid", "strong"] = 1
    elif "eased" in came:            # it got through it
        out["afraid", "strong"] = out["afraid", "long"] = -1
    if came & {"surprise", "realized"}:
        out["shaken", "strong"] = 1
    good = [r for r in mind.live("effects") if r.get("effect") in ("laughed", "better") and on(r.get("followed_t"))]
    if good:
        out["glad", "strong"] = 1
    if len(good) >= 3:
        out["glad", "long"] = 1
    back = mind.live("hindsight")
    if any(h.get("feel") == "wish" and int(h.get("times") or 1) > 1 and on(h.get("last_t")) for h in back):
        out["sorry", "strong"] = 1   # the same mistake again
    if any(h.get("better") and on(h.get("archived_t")) for h in _last_lines(mind.stores["hindsight"].archive_path)):
        out["sorry", "long"] = -1    # it did better, and that ended it
    went = {r["retired"] for r in _last_lines(mind.stores["intentions"].archive_path)
            if r.get("retired") in ("done", "failed") and not r.get("need") and on(r.get("archived_t"))}
    if went == {"failed"}:
        out["frustrated", "strong"] = 1
    elif went == {"done", "failed"}:   # it kept on, and something worked
        out["frustrated", "strong"] = out["frustrated", "long"] = -1
    if any(on(x.get("t")) for x in mind.live("experiences")):
        for f in ("afraid", "shaken", "frustrated"):   # a calm day mends what hard ones did, and no more
            if (f, "strong") not in out and lived[f]["strong"] > 0:
                out[f, "strong"] = -1
    return out


def shape(mind, day):
    """It slept on a day: let the day move how it feels things, a hundredth at
    most each way. Once per day. Returns {(feeling, part): by}."""
    if getattr(mind, "readonly", False) or mind.manifest.setting("heart") is False or (
            mind.manifest.setting("nature") is False and not mind.manifest.setting("heart")):
        return {}
    doc = mind.heart_doc.load(default={})
    if str((doc if isinstance(doc, dict) else {}).get("through") or "") >= day.isoformat():
        return {}
    lived, moved = _lived(mind), {}
    for (f, p), way in _pushes(mind, day, lived).items():
        was = lived[f][p]
        left = 1.0 - (abs(was) / FAR if was * way > 0 else 0.0)   # less, the further it has come
        lived[f][p] = round(max(-FAR, min(FAR, was + STEP * way * left)), 4)
        if lived[f][p] != was:
            moved[f, p] = round(lived[f][p] - was, 4)
    mind.heart_doc.save({"born": born_with(mind), "lived": lived, "through": day.isoformat(), "t": now_iso()})
    return moved
