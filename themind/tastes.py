"""What it likes, and what it could do without
(v1.27, FORMAT.md 0.24, `tastes.jsonl`).

Two people walk through the same garden every day. One comes to love it and
the other never notices. A favorite isn't a fact about the garden; it is
something between it and whoever has been there. So a taste here has two
halves:

- **Lived.** Only what it has met on at least three different days, itself:
  a place, a thing, a sound. What good or bad happened around it counts too:
  the kitchen where people laugh, the cellar where it was hurt.
- **Its own.** The rest is how that thing pulls at *this* mind. It was never
  decided and can't be explained, it is always the same for the same mind,
  and it is different for the next one.

Most things it stays indifferent to. A handful of likes, fewer dislikes, held
until its life says otherwise. Never about a person or a pet. Asked for a
favorite it doesn't have, it says it doesn't have one yet.

A taste tips small things: what catches its eye, where its mind wanders, what
it would like to do with a free moment (projects.py). It never outranks what
someone asks of it.
"""
import hashlib

from .envelope import age_days, make_record, now_iso, parse_iso, to_local

WINDOW_DAYS = 60.0
MIN_DAYS = 3
MIN_TIMES = 4
LIKE, STILL_LIKE = 0.35, 0.15
MIND, STILL_MIND = -0.5, -0.3      # what it minds
LIKES, MINDS = 5, 3
NEAR_MINUTES = 15.0

PARTS = (("morning", 5, 11), ("midday", 11, 14), ("afternoon", 14, 18), ("evening", 18, 23))
_NOT_A_SOUND = {"speech", "voice", "voices", "conversation", "talking", "silence", "noise",
                "music playing", "unknown", "screaming", "crying", "alarm", "smoke alarm",
                "fire alarm", "siren", "glass breaking"}


def affinity(mind, name):
    """How this thing pulls at this mind, -1..1. Always the same for it."""
    h = hashlib.sha256(("taste:%s:%s" % (mind.manifest.mind_id, str(name).lower()))
                       .encode("utf-8")).digest()
    return int.from_bytes(h[:4], "big") / 2.0 ** 31 - 1.0


def part_of_day(dt):
    return next((n for n, a, b in PARTS if a <= dt.hour < b), "night")


def _skip(mind):
    from . import pets
    from .cognition.wander import _names
    out = {n.lower() for n in _names(mind)}
    for p in pets.all_pets(mind):
        out |= {p["name"].lower(), str(p.get("kind") or "").lower()}
    return out | {"person", "people", "someone", "man", "woman", "boy", "girl", "child", "baby"}


def _met(mind):
    """{(kind, name): [(date, local time, moment)]}: what it has met itself."""
    from . import imagine, privacy
    from .body import _places, place_name
    from .cognition.wander import _GRIM
    doc, skip, out = _places(mind), _skip(mind), {}
    private = {}
    for x in mind.live("experiences"):
        if age_days(x.get("t")) > WINDOW_DAYS or x.get("affect") or x.get("activity"):
            continue
        dt = to_local(x.get("t"), mind)
        if dt is None:
            continue
        if x.get("where"):
            name = place_name(mind, x["where"], doc)
            if name not in private:
                private[name] = privacy.is_private(mind, name)
            if private[name]:
                continue
            out.setdefault(("place", name), []).append((dt.date(), dt, x))
        if x.get("kind") == "heard":
            for e in x.get("entities") or []:
                e = " ".join(str(e).lower().split())
                if e and e not in skip and e not in _NOT_A_SOUND and not _GRIM.search(e):
                    out.setdefault(("sound", e), []).append((dt.date(), dt, x))
        for n in imagine._names(x):
            if n not in skip and not _GRIM.search(n):
                out.setdefault(("thing", n), []).append((dt.date(), dt, x))
    return out


def _marks(mind):
    """When something good (+1) or bad (-1) happened, and where: what a
    place or a thing comes to be tied up with."""
    from .cognition.wander import _GRIM
    from .feelings import DISTRESS
    from .imagine import GOOD_MOODS
    out = []
    for x in mind.live("experiences"):
        a, way = x.get("affect"), 0
        if isinstance(a, dict):
            way = -1 if a.get("label") in DISTRESS else 1 if a.get("label") in GOOD_MOODS else 0
        elif x.get("kind") == "touched":
            way = 1
        elif _GRIM.search(x.get("text", "")) or "damaged" in x.get("text", ""):
            way = -1
        elif "laugh" in x.get("text", "").lower():
            way = 1
        if way:
            out.append((parse_iso(x.get("t")), x.get("where"), way))
    return [m for m in out if m[0] is not None]


def _tied(met, marks):
    """What it is tied up with, -0.3..0.3."""
    total = 0.0
    for _d, _dt, x in met:
        t = parse_iso(x.get("t"))
        near = [w for mt, where, w in marks if where == x.get("where") and
                abs((mt - t).total_seconds()) <= NEAR_MINUTES * 60.0]
        total += (1 if sum(near) > 0 else -1 if sum(near) < 0 else 0)
    return max(-0.3, min(0.3, 0.6 * total / float(len(met))))


def _basis(met):
    """The moments a taste rests on: its own alone if it can, else those one
    same set of people was there for. [] if it can't be told to anyone."""
    own = [m for m in met if not m[2].get("with")]
    if len({d for d, _dt, _x in own}) >= 2:
        return own
    groups = {}
    for m in met:
        groups.setdefault(tuple(sorted(k or "" for k in m[2].get("with") or [])), []).append(m)
    best = max(groups.values(), key=lambda g: (len({d for d, _dt, _x in g}), len(g)))
    return best if len({d for d, _dt, _x in best}) >= 2 else []


def _best_part(mind, name, met):
    """The time of day it likes somewhere best, of those it knows it at."""
    days = {}
    for d, dt, _x in met:
        days.setdefault(part_of_day(dt), set()).add(d)
    known = [p for p, ds in days.items() if len(ds) >= 2 and p != "night"]
    if len(known) < 2:
        return None
    return max(sorted(known), key=lambda p: affinity(mind, "%s in the %s" % (name, p)))


def _words(kind, name, like, part):
    from .imagine import _the
    if kind == "sound":
        return ("I like the sound of %s." if like else
                "I don't much care for the sound of %s.") % _the(name)
    if kind == "place":
        if not like:
            return "%s isn't my favorite place." % (_the(name)[0].upper() + _the(name)[1:])
        at = {"midday": " around midday"}.get(part, " in the %s" % part) if part else ""
        return "I like %s%s." % (_the(name), ",%s most of all" % at if part else "")
    return ("I like %s." if like else "I don't much care for %s.") % _the(name)


def settle(mind):
    """What has it come to like? Looked at once a day, when it sleeps."""
    if getattr(mind, "readonly", False) or not mind.manifest.setting("tastes", True):
        return []
    marks = _marks(mind)
    had = {(r.get("kind"), str(r.get("thing")).lower()): r for r in mind.live("tastes")}
    found = []
    for (kind, name), met in _met(mind).items():
        days = {d for d, _dt, _x in met}
        if len(days) < MIN_DAYS or len(met) < MIN_TIMES:
            continue
        score = affinity(mind, name) + _tied(met, marks) + min(0.15, 0.02 * len(days))
        old = had.get((kind, name.lower()))
        like = score >= (STILL_LIKE if old and old.get("like") else LIKE)
        minds = score <= (STILL_MIND if old and not old.get("like") else MIND)
        if not (like or minds):
            continue
        basis = _basis(met)
        if basis:
            found.append((abs(score), kind, name, like, basis, score, met))
    found.sort(key=lambda f: (-f[0], f[1], f[2]))
    keep = [f for f in found if f[3]][:LIKES] + [f for f in found if not f[3]][:MINDS]
    now_held, new = set(), []
    for _a, kind, name, like, basis, score, met in keep:
        key = (kind, name.lower())
        now_held.add(key)
        part = _best_part(mind, name, met) if kind == "place" and like else None
        text = _words(kind, name, like, part)
        roots = [x["id"] for _d, _dt, x in basis][-4:]
        old = had.get(key)
        if old and old.get("text") == text:
            continue
        if old:
            recs = mind.stores["tastes"].load()
            for r in recs:
                if r["id"] == old["id"]:
                    r.update(text=text, part=part, roots=roots, like=like, last_t=now_iso())
            mind.stores["tastes"].rewrite(recs)
            continue
        rec = make_record("ta", {"kind": "inference", "ref": roots[0]},
                          salience=round(min(0.9, 0.4 + abs(score) / 2.0), 3), text=text,
                          thing=name, kind=kind, like=like, roots=roots)
        if part:
            rec["part"] = part
        if mind.stores["tastes"].append(rec):
            new.append(rec["id"])
    for key, old in had.items():
        if key not in now_held:
            mind.stores["tastes"].retire(old["id"], "faded")
    return new


def held(mind, who=None, company=None, everything=False, about=None):
    """Its tastes that `who` may hear of, the strongest first; `about`: only
    those these words name."""
    from .privacy import may_hear_each
    from .retrieval import _words
    if not mind.manifest.setting("tastes", True):
        return []
    recs = sorted(mind.live("tastes"), key=lambda r: (not r.get("like"),
                                                      -float(r.get("salience") or 0)))
    if about is not None:
        recs = [r for r in recs if _words(str(r.get("thing"))) & about]
    return recs if everything else may_hear_each(mind, recs, who, company)


def liked(mind):
    """The names of what it likes, for what catches its eye."""
    return {str(r.get("thing")).lower() for r in mind.live("tastes") if r.get("like")}
