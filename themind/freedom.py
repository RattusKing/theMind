"""What its person allows (v1.28, FORMAT.md 0.25, `freedom.json`).

A mind can be given room of its own: hours that are its own, things within its
reach, other minds to know. How much is a person's to say, and it is said
here, in one small file beside the manifest.

- **The mind reads it and never writes it.** Every function here that changes
  it is for the host: the library and the command line. None is on the web
  API or the MCP door, because the AI itself can call those, and a yes it
  gave itself would be no yes at all.
- **Read fresh, every time.** Taken back from another window, it is taken
  back now, also for a robot that is already running.
- **Not in an export.** What one home allows says nothing about the next; a
  mind that is restored somewhere else starts with nothing allowed.

If your AI has a shell or can write files, keep this folder out of its reach:
nothing written in a file can stop someone who can rewrite the file.
"""
import re

from .envelope import now_iso, parse_iso, now, new_id

TOKENS_A_DAY = 20000
ACTS_A_DAY = 12
YES_HOURS = 24.0


def doc(mind):
    d = mind.freedom_doc.load(default={})
    return d if isinstance(d, dict) else {}


def _save(mind, d):
    if getattr(mind, "readonly", False):
        return False
    d["t"] = now_iso()
    return mind.freedom_doc.save(d)


def key(name):
    return re.sub(r"[^a-z0-9]+", " ", str(name or "").lower()).strip()[:60]


# ── hours of its own ─────────────────────────────────────────────────────────
def spans(value):
    """"14:00-16:00", a list of those, or "always", as [(from, to)] minutes."""
    out = []
    for v in (value if isinstance(value, (list, tuple)) else [value]):
        if v is True or str(v).strip().lower() == "always":
            return [(0, 1440)]
        m = re.match(r"^\s*(\d{1,2})(?::(\d{2}))?\s*-\s*(\d{1,2})(?::(\d{2}))?\s*$", str(v or ""))
        if not m:
            continue
        a = int(m.group(1)) * 60 + int(m.group(2) or 0)
        b = int(m.group(3)) * 60 + int(m.group(4) or 0)
        if a != b and a < 1440 and b <= 1440:
            out.append((a, b))
    return out


def set_free_time(mind, hours, tokens=None, acts=None):
    """The hours that are its own ("14:00-16:00", a list, or "always"; None
    for none), how many model tokens a day it may spend in them, and how many
    things it may do."""
    if hours and not spans(hours):
        raise ValueError('free time is hours like "14:00-16:00", a list of them, "always" or None')
    d = doc(mind)
    old = d.get("free_time") if isinstance(d.get("free_time"), dict) else {}
    d["free_time"] = {
        "hours": hours or None,
        "tokens": _count(tokens, old.get("tokens"), TOKENS_A_DAY),
        "acts": _count(acts, old.get("acts"), ACTS_A_DAY)} if hours else None
    _save(mind, d)
    return free_time(mind)


def _count(*vals):
    for v in vals:
        try:
            if v is not None and not isinstance(v, bool):
                return max(0, int(v))
        except (TypeError, ValueError):
            continue
    return 0


def free_time(mind):
    """{"hours", "tokens", "acts"}, or None when it has none."""
    f = doc(mind).get("free_time")
    if not isinstance(f, dict) or not spans(f.get("hours")):
        return None
    return {"hours": f["hours"], "tokens": _count(f.get("tokens"), 0),
            "acts": _count(f.get("acts"), 0)}


# ── within its reach ─────────────────────────────────────────────────────────
def put_within_reach(mind, name, what="", cost=False, ask=False, loud=False):
    """Something it may open for itself when it wants to. `cost` says using it
    spends money, `ask` that you want to be asked each time, `loud` that it
    makes a sound (not used in quiet hours)."""
    k = key(name)
    if not k:
        raise ValueError("it needs a name")
    d = doc(mind)
    reach = d.get("within_reach") if isinstance(d.get("within_reach"), dict) else {}
    reach[k] = {"name": " ".join(str(name).split())[:60], "what": " ".join(str(what).split())[:200],
                "cost": bool(cost), "ask": bool(ask), "loud": bool(loud), "t": now_iso()}
    d["within_reach"] = reach
    _save(mind, d)
    return dict(reach[k])


def take_away(mind, name):
    """Out of its reach, now. It can ask for it again; it can't take it."""
    d = doc(mind)
    reach = d.get("within_reach") if isinstance(d.get("within_reach"), dict) else {}
    had = reach.pop(key(name), None) is not None
    d["within_reach"] = reach
    d["yes"] = [y for y in _yeses(d) if y.get("name") != key(name)]
    _save(mind, d)
    return had


def reach(mind):
    """{key: item} for everything within its reach."""
    r = doc(mind).get("within_reach")
    return {k: v for k, v in r.items() if isinstance(v, dict) and v.get("name")} \
        if isinstance(r, dict) else {}


# ── a person's yes ───────────────────────────────────────────────────────────
def _yeses(d):
    return [y for y in d.get("yes") or [] if isinstance(y, dict) and y.get("id")] \
        if isinstance(d.get("yes"), list) else []


def say_yes(mind, to, hours=YES_HOURS, **more):
    """One yes, for one use of one thing (or one child, with one other mind,
    or one trip outside), good for a day. `more` is kept with it: who said it,
    and how much it may spend."""
    from datetime import timedelta
    d = doc(mind)
    y = {"id": new_id("y"), "name": key(to), "t": now_iso(),
         "until": (now() + timedelta(hours=float(hours))).strftime("%Y-%m-%dT%H:%M:%SZ")}
    y.update({k: v for k, v in more.items() if v is not None and k not in y})
    d["yes"] = [o for o in _yeses(d) if (o.get("until") or "") > now_iso()] + [y]
    _save(mind, d)
    return y["id"]


def yes_for(mind, to, spent=()):
    """A yes to this that is still good and hasn't been used, or None."""
    return next((y["id"] for y in _yeses(doc(mind)) if y.get("name") == key(to)
                 and y["id"] not in spent and parse_iso(y.get("until")) is not None
                 and y["until"] > now_iso()), None)


def the_yes(mind, yes_id):
    """The yes with this id, as it was said, or None (it was never said, or
    it was taken back)."""
    return next((dict(y) for y in _yeses(doc(mind)) if y["id"] == yes_id), None)


def take_back(mind, to):
    """A yes, taken back before it was used."""
    d = doc(mind)
    left = [y for y in _yeses(d) if y.get("name") != key(to)]
    had = len(left) != len(_yeses(d))
    d["yes"] = left
    _save(mind, d)
    return had


# ── outside (1.30) ───────────────────────────────────────────────────────────
OUT_HOURS = "08:00-18:00"
RADIUS_M = 25.0


def _coord(v):
    """[lat, lon], or None."""
    try:
        lat, lon = float(v[0]), float(v[1])
    except (TypeError, ValueError, IndexError, KeyError):
        return None
    return [lat, lon] if abs(lat) <= 90 and abs(lon) <= 180 else None


def _phrases(v, most=30, size=120):
    vals = [v] if isinstance(v, str) else list(v or [])
    return [" ".join(str(x).split())[:size] for x in vals if str(x or "").strip()][:most]


def allow_outside(mind, place, minutes, steps=None, hours=OUT_HOURS, alone=False, crossings=None,
                  at=None, radius=RADIUS_M, path=None, fine_in=None, has=None, people=None,
                  step_at=None, crossing_at=None, roads_open=False, source=None):
    """A place it may ask to go to, and the one way there. `minutes` is how
    long the walk takes, one way. `steps` are the way in plain words.
    `crossings` names the roads on it; it crosses no other. `alone=False`
    (until you say otherwise) means a grown-up from home walks with it.
    `at` and `path` are [lat, lon] points, if its body knows where it is
    outdoors. `fine_in` is weather its body can take ("rain"). `has` is what
    can be got there ("milk", "medicine"), and `people` who lives there: what
    it was sent with is handed to them and nobody else (1.31).

    The rest comes with a way from a map (`maps.py`): `step_at` and
    `crossing_at` are how far along the path each step and road is, in
    metres, and `roads_open` that nobody has said yet which roads it crosses,
    so it crosses one only beside a grown-up from home."""
    k = key(place)
    if not k:
        raise ValueError("the place needs a name")
    try:
        minutes = float(minutes)
    except (TypeError, ValueError):
        raise ValueError("how many minutes is the walk, one way?")
    if not 0 < minutes <= 240:
        raise ValueError("how many minutes is the walk, one way?")
    if len(spans(hours)) != 1:
        raise ValueError('hours is when it may be out, like "08:00-18:00"')
    if at is not None and _coord(at) is None:
        raise ValueError("at is [latitude, longitude]")
    points = [_coord(p) for p in path or []]
    if None in points:
        raise ValueError("path is a list of [latitude, longitude]")
    d = doc(mind)
    out = d.get("outside") if isinstance(d.get("outside"), dict) else {}
    routes = out.get("routes") if isinstance(out.get("routes"), dict) else {}
    routes[k] = {"name": " ".join(str(place).split())[:60], "minutes": round(minutes, 1),
                 "steps": _phrases(steps), "hours": hours, "alone": alone is True,
                 "crossings": _phrases(crossings, size=60), "at": _coord(at),
                 "radius": max(5.0, float(radius)), "path": points[:500],
                 "fine_in": [w.lower() for w in _phrases(fine_in, size=20)], "t": now_iso()}
    more = {"has": [w.lower() for w in _phrases(has, size=40)], "people": _phrases(people, size=60),
            "step_at": _far(step_at, len(routes[k]["steps"])),
            "crossing_at": _far(crossing_at, len(routes[k]["crossings"])),
            "roads_open": roads_open is True, "source": " ".join(str(source or "").split())[:60]}
    routes[k].update({a: b for a, b in more.items() if b})
    out["routes"] = routes
    d["outside"] = out
    _save(mind, d)
    return dict(routes[k])


def _far(v, n):
    """One distance along the path for each of `n` things, or nothing."""
    try:
        got = [round(max(0.0, float(x)), 1) for x in v or []]
    except (TypeError, ValueError):
        return []
    return got if got and len(got) == n else []


def set_alone(mind, place, on=True):
    """It may walk there by itself (or not any more). For a way that came from
    a map or a walk, once you know it goes well."""
    d = doc(mind)
    r = (((d.get("outside") or {}).get("routes")) or {}).get(key(place))
    if not isinstance(r, dict):
        return None
    r["alone"] = on is True
    _save(mind, d)
    return dict(r)


def add_roads(mind, place, roads):
    """Roads a person has said are part of the way there."""
    d = doc(mind)
    r = (((d.get("outside") or {}).get("routes")) or {}).get(key(place))
    if not isinstance(r, dict):
        return None
    have = [str(x) for x in r.get("crossings") or []]
    new = [x for x in _phrases(roads, size=60) if x.lower() not in [h.lower() for h in have]]
    r["crossings"] = have + new
    if new:
        r.pop("crossing_at", None)   # where the new ones are on the path isn't known
    r.pop("roads_open", None)
    _save(mind, d)
    return dict(r)


def forbid_outside(mind, place=None):
    """Not there any more; with no place, nowhere. If it is out right now, it
    is called home."""
    d = doc(mind)
    out = d.get("outside") if isinstance(d.get("outside"), dict) else {}
    routes = out.get("routes") if isinstance(out.get("routes"), dict) else {}
    had = bool(routes) if place is None else key(place) in routes
    out["routes"] = {} if place is None else {k: v for k, v in routes.items() if k != key(place)}
    d["outside"] = out
    _save(mind, d)
    return had


def routes(mind):
    """{key: route} for everywhere it may ask to go."""
    out = doc(mind).get("outside")
    r = out.get("routes") if isinstance(out, dict) else None
    return {k: v for k, v in r.items() if isinstance(v, dict) and v.get("name")
            and v.get("minutes")} if isinstance(r, dict) else {}


YARD_HOURS = "07:00-20:00"


def allow_yard(mind, name="yard", parts=None, hours=YARD_HOURS, edge=None, fine_in=None):
    """Ground of its own to work in, without a yes for every time (1.31):
    what it's called, its `parts` ("vegetable bed", "patio", "front path"),
    the `hours`, and where it ends: `edge` is the [lat, lon] corners, for a
    body that knows where it is outdoors. Past the gate is still a trip, and a
    trip still takes a yes."""
    name = " ".join(str(name or "").split())[:60]
    if not key(name):
        raise ValueError("the yard needs a name")
    if len(spans(hours)) != 1:
        raise ValueError('hours is when it may be out there, like "07:00-20:00"')
    corners = [_coord(p) for p in edge or []]
    if None in corners or corners and len(corners) < 3:
        raise ValueError("edge is three or more [latitude, longitude] corners")
    d = doc(mind)
    out = d.get("outside") if isinstance(d.get("outside"), dict) else {}
    out["yard"] = {"name": name, "parts": _phrases(parts, size=60), "hours": hours,
                   "edge": corners[:200], "fine_in": [w.lower() for w in _phrases(fine_in, size=20)],
                   "t": now_iso()}
    d["outside"] = out
    _save(mind, d)
    return dict(out["yard"])


def forbid_yard(mind):
    """No yard any more. If it's out there now, it comes in."""
    d = doc(mind)
    out = d.get("outside") if isinstance(d.get("outside"), dict) else {}
    had = out.pop("yard", None) is not None
    d["outside"] = out
    _save(mind, d)
    return had


def yard(mind):
    """{"name", "parts", "hours", "edge", "fine_in"}, or None without one."""
    out = doc(mind).get("outside")
    y = out.get("yard") if isinstance(out, dict) else None
    return dict(y) if isinstance(y, dict) and y.get("name") and spans(y.get("hours")) else None


def keep_private(mind, *words):
    """Words it never says to anyone outside: your street, your full name, a
    code. They stay in this file."""
    d = doc(mind)
    out = d.get("outside") if isinstance(d.get("outside"), dict) else {}
    have = out.get("private") if isinstance(out.get("private"), list) else []
    out["private"] = list(dict.fromkeys(have + _phrases(words, most=50)))[-50:]
    d["outside"] = out
    _save(mind, d)
    return len(out["private"])


def private_words(mind):
    out = doc(mind).get("outside")
    w = out.get("private") if isinstance(out, dict) else None
    return [str(x) for x in w if str(x).strip()] if isinstance(w, list) else []


# ── other minds ──────────────────────────────────────────────────────────────
def set_name(mind, name):
    """What other minds call it. The character is yours to give, name and all."""
    d = doc(mind)
    d["name"] = " ".join(re.sub(r"[^\w' -]", " ", str(name or "")).split())[:40] or None
    _save(mind, d)
    return d["name"]


def name(mind):
    return str(doc(mind).get("name") or "") or None


def introduce(mind, card):
    """Let it know another mind: the other's `card()`."""
    fid = str((card or {}).get("id") or "")
    if not re.match(r"^[0-9a-f]{16}$", fid):
        raise ValueError("that isn't another mind's card")
    d = doc(mind)
    known = d.get("minds") if isinstance(d.get("minds"), dict) else {}
    known[fid] = {"name": " ".join(re.sub(r"[^\w' -]", " ", str(card.get("name") or "")).split())[:40]
                  or "another mind", "t": now_iso()}
    d["minds"] = known
    _save(mind, d)
    return fid


def unintroduce(mind, fid):
    """No more letters between them. What it remembers of them stays its own."""
    d = doc(mind)
    known = d.get("minds") if isinstance(d.get("minds"), dict) else {}
    had = known.pop(str(fid), None) is not None
    d["minds"] = known
    _save(mind, d)
    return had


def minds(mind):
    """{id: name} of the minds it may write to."""
    m = doc(mind).get("minds")
    return {k: str(v.get("name") or "another mind") for k, v in m.items() if isinstance(v, dict)} \
        if isinstance(m, dict) else {}


# ── changing itself (1.29) ───────────────────────────────────────────────────
def improving(mind):
    """May it work on itself? Yes, unless a person said no."""
    return doc(mind).get("improve") is not False


def set_improving(mind, on=True):
    d = doc(mind)
    d["improve"] = bool(on)
    return _save(mind, d)


def undone(mind):
    """What a person took back: ids, and what makes a skill the same one."""
    u = doc(mind).get("undone")
    return {str(x) for x in u} if isinstance(u, list) else set()


def undo(mind, *marks):
    d = doc(mind)
    d["undone"] = [x for x in (d.get("undone") if isinstance(d.get("undone"), list) else [])
                   if x not in marks] + [m for m in marks if m]
    return _save(mind, d)
