"""Ground of its own (v1.31, FORMAT.md 0.28, `outside.yard` in `freedom.json`).

A yard is outside, and it is home. Once a person has said where it ends
(`allow_yard`), it may be out there without a yes for every time: to water, to
rake, to sit in the sun. What a trip asks a person, a yard asks the sky:

- **Only when it's fit to be out.** Not in rain its body can't take, not in
  the dark or outside its hours unless a grown-up from home is out there too,
  not on a low battery, never after "stop".
- **It comes in when that changes.** Nobody has to notice the rain for it.
- **It never leaves.** Past the edge it stands still and calls. The gate is
  the house's: opening it takes a yes, whatever is on the other side.
"""
import math

from . import freedom

BATTERY = 0.25          # and it comes in below this
START_BATTERY = 0.35    # so that it doesn't go out only to come in
EDGE_M = 2.0            # this far past the edge, three times running, is past it


def is_yard(mind, name):
    """Is this the yard, or part of it?"""
    y = freedom.yard(mind)
    k = freedom.key(name)
    if not y or not k:
        return False
    if k.startswith("the "):
        k = k[4:]
    return k in [freedom.key(n) for n in [y["name"]] + list(y.get("parts") or [])]


def there(mind):
    """The part of the yard it is in now, or None."""
    from . import body
    spot = body.here(mind)
    return spot["name"] if spot and is_yard(mind, spot["name"]) else None


def check(mind, names=(), staying=False):
    """Is it fit to be out there now? {"ok", "why_not": [...]}."""
    from . import conduct, outings, quiet, wellbeing
    from datetime import timedelta
    y = freedom.yard(mind)
    if y is None:
        return {"ok": False, "why_not": ["nobody has said I may be out there"]}
    why, level = [], outings._energy(mind)
    beside = outings._escorts(mind, names)
    if conduct.hushed(mind):
        why.append("I was told to stop")
    if quiet.now_quiet(mind):
        why.append("it's quiet hours")
    if wellbeing.urgent_now(mind):
        why.append("something may be wrong here, and that comes first")
    around = outings.conditions(mind)
    if outings._too_bad(y, around["weather"]):
        why.append("the weather isn't right for me (%s)" % around["weather"])
    if not beside:
        if around["dark"]:
            why.append("it's dark")
        until = outings._until(mind, y)
        from .envelope import now
        if until is None or not staying and until - now() < timedelta(minutes=10):
            why.append("I may only be out there between %s" % " and ".join(str(y["hours"]).split("-")))
    if level is None:
        if not staying:
            why.append("I don't know how full my battery is")
    elif level < (BATTERY if staying else START_BATTERY):
        why.append("my battery is getting low (%d%%)" % round(level * 100))
    hurt = outings._hurt(mind)
    if hurt:
        why.append("something is wrong with my body (%s)" % hurt.rstrip("."))
    return {"ok": not why, "why_not": why}


def now_in(mind, names=()):
    """What to do while it's in the yard: {"do": "go on" | "wait" | "come home" |
    "stay put", "why", "to", "yard": True}, or None when it isn't there."""
    from . import conduct
    if there(mind) is None:
        return None
    if (mind.body_doc.load(default={}) or {}).get("past_edge", 0) >= 3:
        return _do("stay put", "I'm past the edge of the yard")
    if conduct.hushed(mind):
        return _do("wait", "I was told to stop")
    c = check(mind, names, staying=True)
    return _do("go on", "I'm in the yard") if c["ok"] else _do("come home", c["why_not"][0])


def _do(do, why):
    return {"do": do, "why": why, "say": None, "to": "home" if do == "come home" else None, "yard": True}


# ── where it ends ────────────────────────────────────────────────────────────
def past(point, edge):
    """Metres past the edge, or 0.0 inside it."""
    from .outings import off_the_way
    if len(edge) < 3:
        return 0.0
    y, x, inside = point[0], point[1], False
    for (y1, x1), (y2, x2) in zip(edge, edge[1:] + edge[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return 0.0 if inside else off_the_way(point, edge + edge[:1])


def fix(mind, lat, lon, accuracy=None):
    """Where it is on the earth, while it's in the yard. Past the edge three
    times running, it stands still and home hears. Not kept."""
    y, p = freedom.yard(mind), freedom._coord([lat, lon])
    try:
        accuracy = 2.0 if accuracy is None else float(accuracy)
    except (TypeError, ValueError):
        return None
    if not y or not y.get("edge") or p is None or there(mind) is None or not math.isfinite(accuracy) or accuracy > 20.0 \
            or getattr(mind, "readonly", False):
        return None
    d = mind.body_doc.load(default={}) or {}
    n, was = 0, int(d.get("past_edge") or 0)
    if past(p, y["edge"]) > EDGE_M + accuracy:
        n = min(3, was + 1)
    if n != was:
        d["past_edge"] = n
        mind.body_doc.save(d)
    if n < 3:
        if was >= 3:
            from . import outings
            outings.back_inside(mind)
        return None
    from . import outings
    outings.call(mind, "I'm past the edge of the yard. I'm staying where I am.", "edge")
    return now_in(mind)


def left(mind):
    """Indoors again: the edge is behind it."""
    d = mind.body_doc.load(default={}) or {}
    if d.get("past_edge"):
        d["past_edge"] = 0
        mind.body_doc.save(d)
