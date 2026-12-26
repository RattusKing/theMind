"""Going along (v1.31, FORMAT.md 0.28, in `outings.jsonl`).

"Come to the park with me." Someone from home leads, so it needs no way of
its own: it follows them, and they look after both of them. This is how it
sees the world past the streets it was shown.

- **Only with a grown-up who lives there, asking it.** That is the yes for
  this walk. A child or a visitor can't take it out.
- **It stays beside them.** If they're gone for more than a moment it stops
  where it is, and home hears.
- **The road is still its body's to judge.** Beside them, and only when its
  body says the road is clear.
- **It says when it's had enough.** Low battery, rain its body can't take:
  it tells them, in time to get home.
- **It keeps the day.** What it saw goes in its diary, it may ask to go
  again, and, having been shown, it can ask whether it may walk there itself.
"""
import re

from . import freedom
from .envelope import age_days, make_record, now_iso

START_BATTERY = 0.40    # nobody knows how long a walk with someone is
TELL_MINUTES = 10.0     # how often it says the same thing to whoever leads
AGAIN_DAYS = 7.0        # it asks to go out together at most once a week
SINCE_DAYS = 2.0        # and not the day after
TRAIL_M = 8.0           # how far between the points it remembers of a way
TRAIL_POINTS = 1200
NOTICED = 6

_WALK = r"(?:a\s+|our\s+|the\s+)?(?:little\s+|quick\s+|short\s+|long\s+|nice\s+|evening\s+|morning\s+)?(?:walk|stroll|hike|wander|adventure)"
_GOING = [re.compile(p, re.I) for p in (
    r"\bcome\s+(?:along\s+|out\s+|on\s+)?(?:with\s+(?:me|us)\s+)?(?:to|for)\s+(?P<to>[^.?!,]{2,60}?)(?:\s+with\s+(?:me|us))?(?=[.?!,]|$)",
    r"\b(?:do\s+you\s+want|would\s+you\s+like|d'you\s+want|want|fancy)\s+(?:to\s+)?(?:come|go|coming|going)\s+(?:along\s+|out\s+)?(?:with\s+(?:me|us)\s+)?"
    r"(?:to|for)\s+(?P<to>[^.?!,]{2,60}?)(?:\s+with\s+(?:me|us))?(?=[.?!,]|$)",
    r"\blet'?s\s+(?:all\s+|both\s+)?(?:go|walk|head|take)\s+(?:out\s+|over\s+|down\s+)?(?:to\s+|for\s+)?(?P<to>[^.?!,]{2,60}?)(?=[.?!,]|$)",
    r"\b(?:i'm|i\s+am|we're|we\s+are)\s+(?:going|off|heading|walking)\s+(?:out\s+)?(?:to|for)\s+(?P<to>[^.?!,]{2,60}?)[.,!?]?\s+(?:do\s+you\s+)?"
    r"(?:want|wanna|would\s+you\s+like|fancy|care)\s+(?:to\s+)?(?:come|join|coming)\b",
    r"\b(?:walk|go)\s+(?:\w+\s+){0,2}?to\s+(?P<to>[^.?!,]{2,60}?)\s+with\s+(?:me|us)\b",
    r"\b(?:walk|take)\s+(?P<pet>[\w'-]+)\s+(?:out\s+)?with\s+(?:me|us)\b")]


def _to_it(mind, text, who, present):
    """Was that said to it, and not to someone else in the room, or the dog?"""
    from . import pets
    name = freedom.name(mind)
    if name and re.search(r"\b%s\b" % re.escape(name), text, re.I):
        return True
    if any(re.search(r"\b%s\b" % re.escape(p["name"]), text, re.I) and not re.search(
            r"\b(?:walk|take)\s+%s\b" % re.escape(p["name"]), text, re.I) for p in pets.all_pets(mind)):
        return False
    others = [n for n in present or [] if isinstance(n, str) and n.strip().lower() != str(who or "").strip().lower()]
    return not others


def invited(mind, text, who, present=None):
    """{"place": "park"} (or None for just a walk) when someone from home
    asks it along; None otherwise."""
    from . import errands, pets
    text = errands._plain(text)
    for pat in _GOING:
        m = pat.search(text)
        if not m:
            continue
        g = m.groupdict()
        if g.get("pet"):
            place = None if pets.named(mind, g["pet"]) or g["pet"].lower() in ("dog", "dogs") else False
        else:
            said = re.sub(r"\s+(?:with\s+(?:me|us)|please|now|today|together|again|later|tomorrow|tonight)\b.*$", "", g["to"], flags=re.I)
            if re.match(r"^%s$" % _WALK, said, re.I) or re.match(r"^(?:out|outside)$", said, re.I):
                place = None
            else:
                said = re.split(r"\s+(?:and|to\s+(?:see|get|look|play|feed)|on|by|near)\s+", said)[0]
                k = errands._route_named(mind, said)
                place = freedom.routes(mind)[k]["name"] if k else errands._unknown(mind, said) or \
                    _been(mind, errands._strip(said)) or False
        if place is False:
            continue
        if re.search(r"\b(?:tomorrow|tonight|later|next\s+\w+|on\s+(?:mon|tues|wednes|thurs|fri|satur|sun)day)\b", text, re.I) or \
                not _to_it(mind, text, who, present):
            return None
        return {"place": place}
    return None


def _been(mind, name):
    """Somewhere outside it has been, by its name as held."""
    from . import outings
    from .people import norm_who
    p = ((mind.places_doc.load(default={}) or {}).get("places") or {}).get(norm_who(name))
    return p.get("name") if isinstance(p, dict) and outings.is_outside(mind, name) else None


def come_along(mind, place, who):
    """Someone from home is taking it out: the trip, with their yes."""
    from . import outings, privacy
    if not outings.may_decide(mind, who) or outings.out(mind) or privacy.off_record(mind) or \
            getattr(mind, "readonly", False):
        return None
    key, old = mind.people.resolve(who), outings.current(mind)
    if old and old.get("by") == "person" and old.get("who") != key:
        return outings.status(mind, old)   # it's promised to someone else
    if old:
        outings._end(mind, old, "called off")
    rec = _record(mind, place, who, key, "person")
    if rec is None:
        return None
    freedom.say_yes(mind, outings._yes_name(rec), 2.0, by=who)
    rec["state"], rec["asked_t"] = "ready", now_iso()
    outings._write(mind, rec)
    return outings.status(mind, rec)


def _record(mind, place, leader, key, by):
    from . import errands, outings
    to = place or "a walk"
    if place and errands.kind_of(place) is None and place.lower() in errands._names(mind):
        to = place + "'s"
    rec = make_record("ou", {"kind": "record", "ref": by}, salience=0.6,
                      text="I'd like to go %s %s with %s." % ("for" if not place else "to", outings._the(to), leader),
                      key=freedom.key(to), to=to, errand="", items=[], got=[], who=key, by=by, led=leader,
                      state="asked", news=[], trouble=[])
    if by == "self":
        rec["own"] = True
    return rec if mind.stores["outings"].append(rec) else None


def way(rec):
    """The route of a walk someone leads: whatever way they go."""
    return {"name": rec["to"], "minutes": 10.0, "steps": [], "hours": "always", "alone": False,
            "crossings": [], "roads_open": True, "path": [], "at": None, "fine_in": rec.get("fine_in") or []}


def check(mind, rec, with_=None):
    """What stands in the way of going along now, like `outings.check`."""
    from . import abilities, conduct, outings, wellbeing
    why, level = [], outings._energy(mind)
    if outings._yes(mind, rec) is None:
        why.append("I haven't had a yes for this trip")
    cant = abilities.cannot_do(mind, "go outside for a walk to %s" % rec["to"])
    if cant:
        why.append("my body can't %s" % cant)
    if conduct.hushed(mind):
        why.append("I was told to stop")
    if wellbeing.urgent_now(mind):
        why.append("something may be wrong here, and that comes first")
    around = outings.conditions(mind)
    if outings._too_bad(way(rec), around["weather"]):
        why.append("the weather isn't right for me (%s)" % around["weather"])
    if not outings._escorts(mind, with_ if with_ is not None else rec.get("with") or []):
        why.append("someone from home needs to walk with me")
    if level is None:
        why.append("I don't know how full my battery is")
    elif level < START_BATTERY:
        why.append("my battery is at %d%%, and I'd want %d%% for a walk" % (round(level * 100), round(START_BATTERY * 100)))
    hurt = outings._hurt(mind)
    if hurt:
        why.append("something is wrong with my body (%s)" % hurt.rstrip("."))
    return {"ok": not why, "why_not": why, "minutes": None, "there_and_back": None, "back_by": None, "steps": []}


def words(mind, rec):
    """How it asks to go out together."""
    from . import outings
    last = _last(mind, rec["key"])
    liked = [n for n in (last or {}).get("noticed") or []][:1]
    return "Could we go %s %s%s sometime soon?%s" % (
        "for" if rec["to"] == "a walk" else "to", outings._the(rec["to"]), " again" if last else "",
        " I liked seeing %s." % liked[0] if liked else "")


def _last(mind, k=None):
    return next((r for r in reversed(mind.live("outings")) if r.get("led") and r.get("state") == "home" and
                 (k is None or r.get("key") == k)), None)


def again(mind, present, strangers=False):
    """It would like to go out together again: an ask of its own, now and then,
    where it was happiest to have been. Returns the record, or None."""
    from . import conduct, outings, quiet
    leader = next(iter(outings._escorts(mind, present)), None)
    if leader is None or strangers or outings.current(mind) or conduct.hushed(mind) or quiet.now_quiet(mind) \
            or getattr(mind, "readonly", False):
        return None
    last = _last(mind)
    if last is None or (age_days(last.get("home_t")) or 0) < SINCE_DAYS or any(
            r.get("led") and r.get("own") and (age_days(r.get("t")) or 0) < AGAIN_DAYS for r in mind.live("outings")):
        return None
    around, level = outings.conditions(mind), outings._energy(mind)
    if around["weather"] is None or outings._too_bad(way(last), around["weather"]) or around["dark"] or \
            level is None or level < START_BATTERY:
        return None
    best = max([r for r in mind.live("outings") if r.get("led") and r.get("state") == "home"][-10:],
               key=lambda r: (len(r.get("noticed") or []), r.get("t") or ""))
    return _record(mind, None if best["to"] == "a walk" else best["to"], leader,
                   mind.people.resolve(leader), "self")


# ── on the walk ──────────────────────────────────────────────────────────────
def _say(rec, what, now_t):
    """Something to tell whoever leads, not over and over."""
    said = rec.setdefault("told_leader", {})
    if said.get(what[0]) and (age_days(said[what[0]]) or 0) * 1440.0 < TELL_MINUTES:
        return None
    said[what[0]] = now_t
    return what[1]


def decide(mind, rec, clear=False):
    """What to do now, with someone leading."""
    from . import conduct, outings
    o, now_t = outings, now_iso()
    near, level = rec.get("near"), o._energy(mind)
    by = " near %s" % o._the(near) if near and near not in ("home", rec.get("to")) else ""
    beside = o._escorts(mind, rec.get("with") or [])
    if rec.get("carried") and not beside:
        o._tell(mind, rec, "Someone I don't know is carrying me%s." % by, True, "carried")
        return o._do("stay put", "someone is carrying me", "Please put me down. I have to stay here.")
    o._settled(mind, rec, "carried")
    if conduct.hushed(mind):
        return o._do("wait", "I was told to stop", None)
    if level is not None and level <= 0.05:
        o._tell(mind, rec, "My battery is nearly empty%s. Someone will have to carry me." % by, True, "battery")
        return o._do("stay put", "my battery is nearly empty", _say(rec, ("empty", "I'm nearly out of battery. You'll "
                                                                             "have to carry me."), now_t))
    o._settled(mind, rec, "battery")
    if not beside:
        if o._minutes(rec.get("left_alone")) >= o.ALONE_MINUTES:
            o._tell(mind, rec, "I can't see %s any more%s. I'm staying where I am." % (rec["led"], by), True, "alone")
            return o._do("stay put", "%s isn't here" % rec["led"], None)
        return o._do("wait", "%s isn't here" % rec["led"], None)
    o._settled(mind, rec, "alone")
    rec["lost"] = rec["blocked"] = None   # beside them, it's where they are
    if rec.get("stuck"):
        return o._do("wait", "I'm stuck", _say(rec, ("stuck", "I'm stuck%s. Could you help me?" % (
            ": " + rec["stuck_why"] if rec.get("stuck_why") else "")), now_t))
    road = rec.get("at_road")
    if road:
        if clear:
            rec["at_road"], rec["near"] = None, road["name"]
            if rec["state"] == "out" and road["name"] not in (rec.get("crossed") or []):
                rec["crossed"] = (rec.get("crossed") or []) + [road["name"]]
            return o._do("cross", "my body says the road is clear, and %s is with me" % beside[0], None)
        return o._do("wait", "I don't know that the road is clear", None)
    say = None
    if o._yes_gone(mind, rec):
        say = _say(rec, ("home", "Home would like me back. Could we go?"), now_t)
    around = o.conditions(mind)
    if say is None and o._too_bad(way(rec), around["weather"]):
        say = _say(rec, ("weather", "I'm not made for this weather. Could we go home?"), now_t)
    gone = min(60.0, max(5.0, o._minutes(rec["left_t"]) if rec["state"] != "back" else 5.0))
    if say is None and level is not None and level <= gone * o.PER_MINUTE * 1.25 + o.FLOOR + 0.05 and rec["state"] != "back":
        say = _say(rec, ("low", "My battery is at %d%%. Could we start home?" % round(level * 100)), now_t)
    hurt = o._hurt(mind)
    if say is None and hurt:
        say = _say(rec, ("hurt", "Something is wrong with my body (%s)." % hurt.rstrip(".")), now_t)
    d = o._do("follow", "I'm with %s" % beside[0], say)
    d["who"] = beside[0]
    return d


def fixed(mind, rec, point):
    """Where they've walked, kept while it is being shown the way there."""
    from .outings import metres
    trail = rec.get("trail") or []
    if rec["state"] != "out" or rec["key"] == "a walk" or freedom.routes(mind).get(rec["key"]) or \
            len(trail) >= TRAIL_POINTS or trail and metres(trail[-1], point) < TRAIL_M:
        return False
    rec["trail"] = trail + [[round(point[0], 6), round(point[1], 6)]]
    return True


_DULL = re.compile(r"\b(?:cars?|trucks?|bus(?:es)?|vans?|traffic|motorcycles?|persons?|people|stop\s+signs?|parking\s+meters?|"
                   r"fire\s+hydrants?|chairs?|bottles?|cups?|cell\s+phones?|handbags?|backpacks?)\b", re.I)


def noticed(mind, rec):
    """What it saw and heard out there, worth telling: ["the heron", ...]."""
    out = []
    for x in mind.live("experiences")[-120:]:
        if (x.get("t") or "") < (rec.get("left_t") or "") or x.get("kind") not in ("saw", "heard"):
            continue
        m = re.match(r"^I\s+(?:saw|heard)\s+(?P<x>(?:the|a|an|some)\s+[^.;,]{2,40})\.?$", x.get("text", ""))
        if m and not _DULL.search(m.group("x")) and m.group("x") not in out:
            out.append(m.group("x"))
    return out[:NOTICED]
