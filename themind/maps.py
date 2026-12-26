"""Asking for the way (v1.31, FORMAT.md 0.28, `maps.jsonl`).

It goes only the way a person showed it. When someone sends it somewhere
nobody has shown it the way to, it can ask for a map:

1. **It asks.** `map_request()` says where it wants to go, in the words it was
   told ("the bakery", "on Mill Road"). theMind opens no connection and
   doesn't say where home is: the robot's side knows that, and asks whichever
   map it uses.
2. **The way comes back.** `map_answer(id, ...)`: minutes, steps, the roads it
   crosses, the points along it. It is only something it was told.
3. **A grown-up says yes to that way**, having heard how long it is and which
   roads it crosses. Only then is it a way it may ask to go, and each trip
   still takes a yes of its own. The first times, someone walks with it.

A way can come from a walk, too: taken along to the library once, it asks
whether it may go that way when it's sent there.

A map may be wrong. The road in front of it is still its body's to judge, a
road nobody said it may cross is still not crossed alone, and a map that
doesn't say which roads there are doesn't make them safe.
"""
import math
import re

from . import freedom
from .envelope import make_record, now_iso, age_days

AGAIN_MINUTES = 5.0     # asked again when nothing came back
TRIES = 3
WAIT_MINUTES = 30.0     # and then it says it couldn't get one
KEEP_HOURS = 48.0       # a way nobody answered about is let go
PACE = 50.0             # metres a minute, when a map doesn't say
QUICK = 80.0            # faster than this wasn't worked out for something walking
MOST_POINTS = 400
KEEP = 40               # how many ways asked about it remembers asking
OPEN = ("wanted", "found")


def _minutes(t):
    d = age_days(t)
    return d * 1440.0 if d is not None else 0.0


def _write(mind, rec):
    recs = mind.stores["maps"].load()
    for i, r in enumerate(recs):
        if r.get("id") == rec["id"]:
            recs[i] = rec
            return mind.stores["maps"].rewrite(recs)
    return False


def current(mind):
    """The way it is asking for, or about, or None."""
    return next((r for r in reversed(mind.live("maps")) if r.get("state") in OPEN and
                 _minutes(r.get("t")) <= KEEP_HOURS * 60.0), None)


def _the(name):
    from .outings import _the as the
    return the(name)


def _place_for(name, mind):
    """("Mr. Brown's", ["Mr. Brown"]) for someone's home, else (name, [])."""
    from . import errands
    if freedom.key(name) in freedom.routes(mind) or errands.kind_of(name) or \
            any(re.search(r"\b%s\b" % f, name, re.I) for f in errands.FAR):
        return name, []
    if name.lower() in errands._names(mind) or re.match(
            r"^(?:%s|%s)$" % (errands._TITLED, errands._FAMILY), errands._plain(name), re.I):
        return name + "'s", [name]
    return name, []


# ── asking ───────────────────────────────────────────────────────────────────
def want(mind, place, who=None, near=None, then=None):
    """It would like to know the way there. `near` is what was said about
    where that is; `then` the errand waiting on it. Returns `status`."""
    from . import conduct, outings, privacy
    if getattr(mind, "readonly", False) or privacy.off_record(mind):
        return None
    if who is not None and not outings.may_decide(mind, who):
        return None
    name, people = _place_for(re.sub(r"^the\s+", "", " ".join(str(place or "").split()), flags=re.I)[:60], mind)
    k = freedom.key(name)
    if not k or conduct.resists(name) or conduct.about_off(name):
        return None
    known = freedom.routes(mind).get(k)
    if known and known.get("path"):
        return None   # it has one
    then = {x: then[x] for x in ("errand", "items", "bring", "for") if then.get(x)} if then else None
    near = " ".join(str(near or "").split())[:80] or None
    old = current(mind)
    if old and old["key"] == k and old.get("kind") != "roads" and (near is None or near == old.get("near")):
        old["then"] = then or old.get("then")
        _write(mind, old)
        return status(mind, old)
    if old:
        _end(mind, old, "dropped")
    rec = make_record("mp", {"kind": "record", "ref": "person" if who else "host"}, salience=0.4,
                      text="I'd like to know the way to %s." % _the(name), key=k, to=name, people=people,
                      near=near, who=mind.people.resolve(who) if who else None, state="wanted", tries=0)
    if then:
        rec["then"] = then
    return status(mind, rec) if mind.stores["maps"].append(rec) else None


def request(mind):
    """What to ask a map for, now: {"id", "to", "near", "on": "foot",
    "again"}, or None. Asked again if nothing comes back, and then no more."""
    if getattr(mind, "readonly", False):
        return None
    for old in mind.live("maps"):   # nobody answered about it: the way isn't kept
        if old.get("state") in OPEN and _minutes(old.get("t")) > KEEP_HOURS * 60.0:
            _end(mind, old, "dropped")
    rec = current(mind)
    if rec is None or rec["state"] != "wanted":
        return None
    if rec.get("sent_t") and _minutes(rec["sent_t"]) < AGAIN_MINUTES:
        return None
    if rec["tries"] >= TRIES:
        if _minutes(rec["t"]) >= WAIT_MINUTES:
            answer(mind, rec["id"], problem="no map came back")
        return None
    rec["tries"], rec["sent_t"] = rec["tries"] + 1, now_iso()
    _write(mind, rec)
    return {"id": rec["id"], "to": rec["to"], "near": rec.get("near"), "on": "foot",
            "who": rec.get("people") or [], "again": rec["tries"] > 1}


# ── a way, as told ───────────────────────────────────────────────────────────
def length(path):
    from .outings import metres
    return sum(metres(a, b) for a, b in zip(path, path[1:]))


def along(point, path, last=None):
    """(metres from the start of the path, metres off it) for a point. Where a
    path comes close to itself, the part nearest `last` counts."""
    lat = math.radians(point[0])
    kx, ky = 111320.0 * math.cos(lat), 111320.0
    best, gone = None, 0.0
    for a, b in zip(path, path[1:]):
        ax, ay = (a[1] - point[1]) * kx, (a[0] - point[0]) * ky
        dx, dy = (b[1] - a[1]) * kx, (b[0] - a[0]) * ky
        L = math.hypot(dx, dy)
        t = 0.0 if L == 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / (L * L)))
        off, at = math.hypot(ax + t * dx, ay + t * dy), gone + t * L
        score = off + (0.0 if last is None else 0.2 * abs(at - last))
        if best is None or score < best[0]:
            best = (score, at, off)
        gone += L
    return (best[1], best[2]) if best else (0.0, 0.0)


def _num(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) and v >= 0 else None


def _named(items, field):
    """[("Elm Street", 120.0)] from names, or {"name"/"text", "metres"/"at"}."""
    out = []
    for x in list(items or [])[:40]:
        far = None
        if isinstance(x, dict):
            far = _num(x.get("metres"))
            x = x.get(field) or x.get("name") or x.get("text")
        x = " ".join(str(x or "").split())[:120]
        if x:
            out.append((x, far))
    return out


def _thin(path):
    """At most MOST_POINTS of a path, ends kept."""
    if len(path) <= MOST_POINTS:
        return path
    n = (len(path) - 1) / float(MOST_POINTS - 1)
    return [path[int(round(i * n))] for i in range(MOST_POINTS)]


def answer(mind, map_id, minutes=None, steps=None, crossings=None, path=None, at=None, metres=None,
           found=None, source=None, problem=None):
    """What the map said, from the robot's side. `steps` and `crossings` are
    words, or {"name", "metres"} with how far along each is; leave `crossings`
    out when the map doesn't say, and pass [] when it says there are none.
    `found` is what the map calls the place ("Mill Road Bakery, 12 Mill
    Road"), for a person to check it's the right one. Returns `status`, or
    None: it wasn't asked for, or makes no sense."""
    rec = current(mind)
    if rec is None or rec["id"] != map_id or rec["state"] != "wanted" or getattr(mind, "readonly", False):
        return None
    if problem:
        rec["problem"] = " ".join(str(problem).split())[:120].rstrip(".")
        _end(mind, rec, "none")
        return status(mind, rec)
    if not isinstance(path or [], (list, tuple)):
        return None
    points = [freedom._coord(p) for p in list(path or [])[:20000]]
    if None in points:
        return None
    points = _thin(points)
    long_ = length(points) if len(points) > 1 else _num(metres)
    minutes = _num(minutes)
    if long_:   # never quicker than something on foot
        minutes = max(minutes or long_ / PACE, long_ / QUICK)
    if not minutes or minutes > 240:
        return None
    at = freedom._coord(at) if at is not None else (points[-1] if points else None)
    steps_, roads = _named(steps, "text")[:30], None if crossings is None else _named(crossings, "name")
    rec["way"] = {"minutes": round(minutes, 1), "metres": round(long_) if long_ else None, "path": points, "at": at,
                  "steps": [s for s, _m in steps_], "step_at": [m for _s, m in steps_],
                  "crossings": None if roads is None else [r for r, _m in roads],
                  "crossing_at": [m for _r, m in roads or []],
                  "found": " ".join(str(found or "").split())[:120] or None,
                  "source": " ".join(str(source or "a map").split())[:60]}
    rec["state"], rec["found_t"] = "found", now_iso()
    _write(mind, rec)
    return status(mind, rec)


def from_walk(mind, trip):
    """It was taken there, and could go that way itself: it asks. Also when
    a map had not said which roads there were, and now it has crossed them."""
    k, name = trip.get("key"), trip.get("to")
    legs, route = trip.get("legs") or [], freedom.routes(mind).get(trip.get("key"))
    crossed = list(dict.fromkeys(trip.get("crossed") or []))
    if route and route.get("roads_open") and trip.get("there_t"):
        rec = _new(mind, trip, kind="roads", crossings=crossed)
        return rec
    if route or not trip.get("led") or not trip.get("there_t") or not legs or k in ("a walk", ""):
        return None
    path = _thin(trip.get("trail") or [])
    return _new(mind, trip, way={
        "minutes": round(max(1.0, legs[0]), 1), "metres": round(length(path)) if len(path) > 1 else None,
        "path": path if len(path) > 1 else [], "at": path[-1] if path else None,
        "steps": list(dict.fromkeys(trip.get("passed") or []))[:30], "step_at": [], "crossings": crossed,
        "crossing_at": [], "found": None, "source": "walked with %s" % trip["led"]})


def _new(mind, trip, **more):
    old = current(mind)
    if old and (old["key"] != trip["key"] or old["state"] == "found"):
        return None   # one at a time: what it's already asking comes first
    if old:
        _end(mind, old, "dropped")
    name, people = _place_for(trip["to"], mind)
    rec = make_record("mp", {"kind": "record", "ref": trip["id"]}, salience=0.5,
                      text="I think I know the way to %s now." % _the(name), key=freedom.key(name), to=name,
                      people=people, near=None, who=trip.get("who"), state="found", tries=0,
                      found_t=now_iso(), roots=[trip["id"]], **more)
    return rec if mind.stores["maps"].append(rec) else None


# ── a grown-up's yes ─────────────────────────────────────────────────────────
def words(mind, rec):
    """The way, in one breath, for someone to say yes or no to."""
    from .outings import _list
    if rec.get("kind") == "roads":
        roads = rec.get("crossings") or []
        return ("On the way to %s we crossed %s. Are those the roads I may cross going there?" % (
            _the(rec["to"]), _list(roads))) if roads else \
            "We crossed no roads on the way to %s. Is that right, for when I go there?" % _the(rec["to"])
    w = rec.get("way") or {}
    walked = str(w.get("source") or "").startswith("walked")
    bits = ["%s %s: about %d minutes each way%s%s." % (
        "I think I know the way to" if walked else "I found a way to", _the(rec["to"]), max(1, round(w["minutes"])),
        ", %d metres" % (round(w["metres"] / 10.0) * 10) if w.get("metres") else "",
        ", to %s" % w["found"] if w.get("found") else "")]
    if w.get("crossings"):
        bits.append("It crosses %s." % _list(w["crossings"]))
    elif w.get("crossings") is None:
        bits.append("The map doesn't say which roads it crosses, so I'd only cross one beside someone from home.")
    else:
        bits.append("It crosses no roads.")
    if w.get("steps"):
        bits.append("It goes: %s." % "; ".join(w["steps"][:4]).rstrip("."))
    bits.append("May I go that way when I'm sent there? Someone would walk with me, until you say otherwise.")
    return " ".join(bits)


def decide(mind, yes=True, alone=False, hours=None, crossings=None, by=None):
    """A person's yes (or no) to the way it found. For the library, the
    command line and a yes said out loud to the robot; never the web API or
    the MCP door. Returns the route as it is allowed now, True for a no, or
    None when there was nothing to answer."""
    rec = current(mind)
    if rec is None or rec["state"] != "found" or getattr(mind, "readonly", False):
        return None
    if not yes:
        _end(mind, rec, "no")
        return True
    if rec.get("kind") == "roads":
        got = freedom.add_roads(mind, rec["to"], crossings if crossings is not None else rec.get("crossings") or [])
        _end(mind, rec, "yes")
        return got
    w, old = rec["way"], freedom.routes(mind).get(rec["key"]) or {}
    roads = crossings if crossings is not None else w.get("crossings")
    same = crossings is None
    got = freedom.allow_outside(
        mind, rec["to"], w["minutes"], steps=w.get("steps") or old.get("steps"),
        hours=hours or old.get("hours") or freedom.OUT_HOURS, alone=alone is True,
        crossings=roads or [], at=w.get("at"), radius=old.get("radius") or freedom.RADIUS_M, path=w.get("path") or None,
        fine_in=old.get("fine_in"), has=old.get("has"), people=old.get("people") or rec.get("people"),
        step_at=w.get("step_at"), crossing_at=w.get("crossing_at") if same else None,
        roads_open=roads is None, source=w.get("source"))
    then = rec.get("then")
    _end(mind, rec, "yes")
    if then:   # what it was wanted for: that still takes a yes of its own
        from . import outings
        sent = mind.people.display(rec.get("who")) if rec.get("who") or mind.people.primary_name else None
        outings.plan(mind, rec["to"], then.get("errand") or "", then.get("items"), who=sent, whom=then.get("for"),
                     bring=then.get("bring"))
    return got


def _end(mind, rec, state):
    """Settled. Where home is stays with the person who allowed it: the
    points of the way aren't kept here."""
    rec["state"], rec["end_t"] = state, now_iso()
    rec.pop("way", None)
    ok = _write(mind, rec)
    for old in mind.live("maps")[:-KEEP]:
        mind.stores["maps"].retire(old["id"], "faded")
    return ok


def offer(mind, present, strangers=False, messages=None):
    """The way it found, ready to be asked about, like a trip's ask."""
    from . import conduct, outings, quiet
    rec = current(mind)
    if rec is None or rec["state"] != "found" or rec.get("asked_t") or strangers or conduct.hushed(mind) \
            or quiet.now_quiet(mind):
        return None
    who = next(iter(outings._escorts(mind, present)), None)
    if who is None:
        return None
    return outings.to_say(rec["id"], words(mind, rec), who, "map", messages)


def asked(mind, rec_id):
    rec = current(mind)
    if rec is None or rec["id"] != rec_id:
        return False
    rec["asked_t"] = now_iso()
    return _write(mind, rec)


# ── for a reply, and for whoever looks after it ──────────────────────────────
def status(mind, rec=None):
    """{"id", "to", "near", "state", "ask", "problem", "minutes", "metres",
    "crossings", "steps", "found", "source"}, or None."""
    rec = rec or current(mind)
    if rec is None:
        return None
    w = rec.get("way") or {}
    return {"id": rec["id"], "to": rec["to"], "near": rec.get("near"), "state": rec["state"],
            "ask": words(mind, rec) if rec["state"] == "found" else None, "problem": rec.get("problem"),
            "minutes": w.get("minutes"), "metres": w.get("metres"), "crossings": w.get("crossings"),
            "steps": w.get("steps") or [], "found": w.get("found"), "source": w.get("source")}


_ASKS_WAY = re.compile(r"\b(?:know|remember)\s+(?:the|your)\s+way\s+(?:there|to\s+(?P<to>[^.?!]{2,60}))|\bhow\s+(?:do|would)\s+you\s+get\s+to\s+"
                       r"(?P<to2>[^.?!]{2,60})", re.I)


def lines(mind, incoming_text=None, who=None):
    """What to say about a way, to a grown-up who lives there."""
    rec = next((r for r in reversed(mind.live("maps")) if _minutes(r.get("end_t") or r.get("t")) < 10.0), None) \
        or current(mind)
    out = []
    m = _ASKS_WAY.search(str(incoming_text or ""))
    if m and (m.group("to") or m.group("to2")):
        from .errands import _route_named
        said = (m.group("to") or m.group("to2")).strip()
        k = _route_named(mind, said)
        r = freedom.routes(mind).get(k) if k else None
        if r:
            out.append("You know one way to %s: %g minutes%s%s." % (
                _the(r["name"]), r["minutes"], ", crossing " + ", ".join(r["crossings"]) if r["crossings"] else "",
                "; it goes: " + "; ".join(r["steps"][:5]) if r["steps"] else ""))
        elif not rec:
            out.append("You don't know the way to %s. You could ask for a map, or be shown." % _the(said))
    if rec is None:
        return out
    fresh = _minutes(rec["t"]) < 3.0
    if rec["state"] == "wanted" and fresh:
        out.append("Nobody has shown you the way to %s%s yet. You're asking for a map. Say so, and that you'll check "
                   "the way with them before you use it." % (_the(rec["to"]), " " + rec["near"] if rec.get("near") else ""))
    elif rec["state"] == "found" and (fresh or _minutes(rec.get("asked_t") or rec["t"]) < 3.0 or incoming_text and re.search(
            r"\b(?:map|way|route|directions|%s)\b" % re.escape(rec["to"]), incoming_text, re.I)):
        out.append("You have a way to ask them about. In your own words, with every fact: %s" % words(mind, rec))
    elif rec["state"] == "yes" and _minutes(rec["end_t"]) < 3.0:
        out.append("They just said yes to the way to %s. You know it now." % _the(rec["to"]))
    elif rec["state"] == "none" and _minutes(rec["end_t"]) < 10.0:
        out.append("You couldn't find the way to %s: %s. Say so; they could show you." % (
            _the(rec["to"]), rec.get("problem") or "there wasn't one"))
    return out
