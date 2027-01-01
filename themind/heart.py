"""What it feels, its own way (v1.34, v1.35, FORMAT.md 0.30, `heart.json`).

The same scare reaches two people, and one is over it by lunch while the
other lies awake on it. Until now every mind did the same sum: a fear this
loud weighed this much, in all of them, for as long as it was held. This is
what a feeling does to *this* mind:

- **Each from something that happened.** What it can feel, and what brings each
  on, is emotions.py; where that is read from is stirs.py. Nothing happened,
  nothing is felt.
- **How hard, and how long.** For each of ten families of feelings, how
  strongly one lands and how long it stays are this mind's own, drawn once from
  its id and tipped by its nature (nature.py): one easily stirred feels most
  things more. So one startles at little and is soon over it, and another is
  hard to scare and then carries it for days.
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
do, or whether "stop" means stop. Someone else's bad day can move it, and never
winds it up: it is sympathetic, and that changes nothing about how settled it
is. It doesn't look glad while someone beside it is upset. And a feeling is
never held up to anyone as something they owe it (conduct.py). What came of a
moment with one person is named only to them.

These are states it is in, worked out from its own records, and they change
what it does. Whether there is anything it is like to be in them, nobody can
tell yet, and it doesn't claim to.
"""
import hashlib
import re

from . import emotions, stirs
from .envelope import age_days, now_iso, to_local
from .nature import EVEN, FAR, LEAST, MOST, STEP
from .stirs import _last_lines

FEELINGS = emotions.FAMILIES   # ten families; how it feels things goes by family
PARTS = ("strong", "long")     # how hard it lands, how long it stays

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
    "sad": (("{i} feel a loss deeply", "sad things touch {me} lightly"),
            ("{i} carry it for a long time", "{i} find {my} feet again soon"),
            ("when {im} sad it stays for days", "when {im} sad it soon lifts")),
    "fond": (("{i} warm to people quickly", "{i} take {my} time to warm to people"),
             ("it stays with {me} long after", "and {i} keep it light"),
             ("a kindness stays with {me}", "{i} take a kindness lightly")),
    "interested": (("new things light {me} up", "it takes something special to catch {my} interest"),
                   ("{i} stay with them", "then {im} on to the next"),
                   ("what catches {me} keeps hold of {me}", "{my} interest moves on quickly")),
    "calm": (("{i} settle deeply into a quiet moment", "{i} find it hard to sit still"),
             ("it lasts", "it doesn't last"),
             ("once {im} at peace {i} stay that way", "{my} quiet moments are short")),
    "averse": (("some things really put {me} off", "not much puts {me} off"),
               ("it takes {me} a while to shake it", "{i} forget it at once"),
               ("what puts {me} off stays with {me}", "what puts {me} off is soon forgotten")),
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
    """Hours until it is half of what it was; None for a state, which is there
    as long as what it comes from is."""
    hours = emotions.FEELINGS[feeling][1]
    return hours * SPREAD ** ((long - EVEN) * 2.0) if hours else None


def _now(feeling, strength, t, way):
    dials = way[emotions.family(feeling)]
    half = half_life(feeling, dials["long"])
    left = 0.5 ** (age_days(t) * 24.0 / half) if half else 1.0
    if feeling in emotions.HELD_FEARS:
        left = HELD + (1.0 - HELD) * left
    return round(lands(strength, dials["strong"]) * left, 4)


# ── what it is feeling ───────────────────────────────────────────────────────
def fear(mind, rec, way=None):
    """How much one fear it holds has hold of it, now."""
    t = max(str(rec.get("stirred_t") or ""), str(rec.get("t") or ""))
    return _now("afraid", rec.get("salience") or 0, t, way or read(mind))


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


def everything(mind, way=None):
    """All of what it is feeling, strongest first, one of each: [{"feeling",
    "family", "strength", "what", "t", "whose"}]. `what` is None when nobody
    can say whose words are in it. Fear, what it keeps to itself and what is
    only there underneath are all in here; now() is what would come up."""
    way, best = way or read(mind), {}
    hush = _someone_hurting(mind)
    for feeling, strength, what, t, whose in stirs.causes(mind):
        family = emotions.family(feeling)
        if hush and family == "glad":
            continue   # not now
        s = _now(feeling, strength, t, way)
        if s >= FELT and s > best.get(feeling, {"strength": 0.0})["strength"]:
            best[feeling] = {"feeling": feeling, "family": family, "strength": s, "what": what, "t": t, "whose": whose}
    for feeling, s in stirs.together({f: r["strength"] for f, r in best.items()}):
        best[feeling] = {"feeling": feeling, "family": emotions.family(feeling), "strength": s, "what": None,
                         "t": max(r["t"] for r in best.values()), "whose": []}
    fears = [r for r in best.values() if r["feeling"] in emotions.HELD_FEARS and r["strength"] >= SHOWS]
    if len([r for r in mind.live("apprehensions") if fear(mind, r, way) >= SHOWS]) >= 2 and fears:
        best["anxious"] = dict(fears[0], feeling="anxious", strength=max(r["strength"] for r in fears))
    return sorted(best.values(), key=lambda r: -r["strength"])


def now(mind, way=None):
    """What it is feeling that would come up by itself. One thing that happened
    is one feeling here, the strongest it stirred. Fear has its own place and
    isn't repeated, and neither is what it keeps to itself."""
    out, had = [], set()
    for r in everything(mind, way):
        if r["feeling"] in emotions.KEPT_IN or r["feeling"] in emotions.BACKGROUND or r["family"] == "afraid":
            continue
        if r["what"] and r["what"] in had:
            continue
        had.add(r["what"])
        out.append(r)
    return out


def loudest_fear(mind, way=None):
    way = way or read(mind)
    return max((fear(mind, r, way) for r in mind.live("apprehensions")), default=0.0)


def weight(mind):
    """(how afraid, how shaken, how glad) it is, each 0..1, for affect.py."""
    way, felt = read(mind), {}
    for r in everything(mind, way):
        key = "glad" if r["feeling"] in emotions.GOOD else r["feeling"]
        felt[key] = max(felt.get(key, 0.0), r["strength"])
    return loudest_fear(mind, way), felt.get("shaken", 0.0), felt.get("glad", 0.0)


def face(mind):
    """The mood that shows right now, or None: fresh, and strong enough."""
    way = read(mind)
    for r in now(mind, way):
        looks = emotions.shows_as(r["feeling"])
        for_ = SHOW_MINUTES * SPREAD ** ((way[r["family"]]["long"] - EVEN) * 2.0)
        if looks and r["strength"] >= SHOWS and age_days(r["t"]) * 1440.0 <= for_:
            return looks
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


def _said(mind, r, who, company):
    """One feeling, as `who` and everyone there may hear it."""
    from .privacy import may_hear
    whose, there = r["whose"], company or {}
    told = r["what"] and not there.get("strangers") and (
        may_hear(mind, whose, who, company) if isinstance(whose, dict) else
        (who or None) in whose and all(k in whose for k in there.get("others") or []))
    return "- %s%s" % (r["feeling"][0].upper() + r["feeling"][1:], ": " + " ".join(r["what"].split()) if told else ".")


def lines(mind, who=None, company=None, most=2):
    """What it is feeling, as `who` and everyone there may hear it."""
    return [_said(mind, r, who, company) for r in now(mind)[:most]]


_LOUDEST = ("terrified", "anxious", "dreading", "afraid", "worried", "uneasy")   # one fear is one line: the most it is


def underneath(mind, who=None, company=None, most=12):
    """The rest of it: what is always there, that it is afraid (never of
    what), and what it keeps to itself."""
    rows = everything(mind)
    fears = [f for f in _LOUDEST if any(r["feeling"] == f for r in rows)][1:]
    skip = {r["feeling"] for r in now(mind)} | set(fears)
    had, out = {r["what"] for r in now(mind) if r["what"]}, []
    for r in rows:
        if r["feeling"] in skip or r["what"] and r["what"] in had:
            continue
        had.add(r["what"])
        out.append(_said(mind, r, who, company))
    return out[:most]


def _you(text):
    for a, b in ((r"\bI'm\b", "you're"), (r"\bI am\b", "you are"), (r"\bI\b", "you"), (r"\bme\b", "you"),
                 (r"\bmyself\b", "yourself"), (r"\bmy\b", "your")):
        text = re.sub(a, b, text)
    return text


def answer(mind, text, asked="", who=None, company=None, most=3):
    """"Are you ever jealous?": for each feeling they name, whether it has it
    now, when it does, or that it doesn't, and why."""
    got = emotions.named(text, asked)[:most]
    if not got:
        return []
    felt, out = {r["feeling"]: r for r in everything(mind)}, []
    for word, (how, what) in got:
        name = word[0].upper() + word[1:]
        if how == "without":
            out.append("- %s: not something you have. %s" % (name, what))
            continue
        name = name if word in emotions._forms(what) else what[0].upper() + what[1:]   # "what scares you?"
        also = "" if name.lower() == what else " (%s)" % what
        if what == "calm" and not felt:
            out.append("- %s%s: yes, now. Nothing is pulling at you." % (name, also))
        elif what in felt:
            said = _said(mind, felt[what], who, company)[2:].partition(": ")[2]
            out.append("- %s%s: yes, now%s" % (name, also, ". " + said if said else "."))
        else:
            out.append("- %s%s: not now. You do feel it when %s." % (name, also, _you(emotions.FEELINGS[what][2])))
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
