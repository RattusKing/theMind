"""Imagining ahead: what it expects to find, and what was different
(v1.26, FORMAT.md 0.23, `imaginings.jsonl`).

People don't meet a room blank. Walking into their own kitchen they already
see it: the keys by the door, someone at the table. What they notice is what
is different. This gives the mind that picture, before it looks, from what
it has lived there:

- **A picture before it arrives.** Entering a place it knows, or wanting to
  go there, it pictures what is usually there (the keys, seen there on most
  days) and who usually is around this hour. For someone it knows: when they
  usually come in, and how they seemed last. Rooted in the moments it rests
  on, or not pictured at all.
- **The picture shapes the looking.** What it expects is recognized a little
  sooner (one frame less from a detector, never a lower score), which is how
  a mind that expects sees. It is never allowed to see something that isn't
  reported.
- **What was different is what stays.** As pictured, the picture fades.
  Different (the keys somewhere else, Sam home three hours early, someone who
  was sad and now is smiling, someone who isn't there), it is a surprise: it
  comes to the front of its mind (workspace.py), and the moment it happened
  in is remembered better.

A picture is imagined, and is kept as imagined: it is in no other store, no
recall reads it as something that happened, and it says "I thought", never
"it is". Whatever it rests on decides who may hear of it: a surprise about
where Sam was is told only to people who were there for what it rests on.
Nothing is pictured of a private room, or off the record.
"""
import re

from .envelope import make_record, to_local, local_now, clock_words, age_days

LOOK_MINUTES = 2.0        # how long it looks around before saying something isn't there
FRESH_MINUTES = 60.0      # seen there this recently, it isn't pictured: it knows
PICTURE_MINUTES = 15.0    # how long a picture waits for what it meets
WINDOW_DAYS = 30.0
PEOPLE_DAYS = 14.0
MIN_DAYS = 3              # once is an event, twice a coincidence (as in rhythms.py)
MAX_ITEMS = 4
KEEP = 40                 # surprises kept close to hand
KEEP_DAYS = 14.0
OFF_HOURS = 1.5           # this far from the usual time, someone coming in is a surprise
MOOD_HOURS = (1.0, 48.0)  # how they seemed this long ago is what it pictures of them now
AGAIN_HOURS = 20.0        # the same surprise is not news again this soon

# Things that don't wander: not finding one says more about the camera than the room.
FIXTURES = {"refrigerator", "fridge", "oven", "stove", "sink", "couch", "sofa", "bed", "table",
            "dining table", "toilet", "tv", "television", "door", "window", "wall", "floor",
            "cabinet", "shelf", "bookshelf", "counter", "bench", "desk", "lamp", "microwave",
            "dishwasher", "washing machine", "dryer", "radiator", "stairs", "rug", "mirror",
            "chair", "potted plant", "plant", "clock"}
GOOD_MOODS = {"happy", "cheerful", "content", "excited", "relaxed"}

_SAW = re.compile(r"^I saw (?:the |a |an |some )?(.+?)\.?$")
_CAME = re.compile(r"^(.+?) came in\.$")


def _the(name):
    """'the kitchen', but 'Cybex' and 'the harbor' as they are."""
    name = str(name or "")
    return name if name[:1].isupper() or name.lower().startswith(("the ", "my ", "our ")) \
        else "the %s" % name


def _wanders(mind):
    """What it never pictures in a place: people, pets, and places themselves."""
    from .body import known_places
    skip = {str(p.get("name", "")).lower() for p in known_places(mind)}
    try:
        skip |= {n.lower() for n in [mind.people.primary_name or ""] +
                 [mind.people.display(k) for k in mind.people.others()] if n}
        for pet in mind.manifest.setting("pets", None) or []:
            skip |= {str(pet.get("name", "")).lower(), str(pet.get("kind", "")).lower()}
    except Exception:
        pass
    return skip | FIXTURES


def _are(name):
    from .body import _one
    last = str(name).split()[-1] if str(name).split() else ""
    return "are" if last and _one(last) != last.lower() else "is"


def _names(x):
    """The things a moment of seeing was about."""
    if x.get("kind") != "saw" or x.get("affect") or x.get("activity"):
        return []
    out = [" ".join(str(e).split()).lower() for e in x.get("entities") or []]
    m = _SAW.match(x.get("text", ""))
    if m:
        out.append(m.group(1).lower())
    return [n for i, n in enumerate(out) if n and n not in out[:i]]


def _hour(dt):
    return dt.hour + dt.minute / 60.0


# ── what it would picture ────────────────────────────────────────────────────
def _things_here(mind, place, recs):
    """Things it usually finds in `place`: [(name, basis records)]."""
    skip = _wanders(mind)
    seen = {}
    for x in recs:
        if not x.get("where") or age_days(x.get("t")) > WINDOW_DAYS:
            continue
        for n in _names(x):
            if n in skip:
                continue
            dt = to_local(x.get("t"), mind)
            if dt is not None:
                seen.setdefault(n, {})[(dt.date(), x["where"])] = x
    out = []
    for n, days in seen.items():
        at = [(k, x) for k, x in days.items() if k[1] == place]
        if len(days) < MIN_DAYS or len(at) < 2 or len(at) * 2 < len(days):
            continue
        newest = max((x for _k, x in days.items()),
                     key=lambda x: x.get("last_t") or x.get("t") or "")
        if age_days(newest.get("last_t") or newest.get("t")) * 1440.0 < FRESH_MINUTES:
            continue   # it saw it a moment ago, here or elsewhere: nothing to picture
        if newest.get("where") != place and age_days(newest.get("t")) < 0.5:
            continue   # last seen somewhere else today
        out.append((n, [x for _k, x in at], len(at) / float(len(days))))
    out.sort(key=lambda r: (-r[2], -len(r[1]), r[0]))
    return out


def _people_here(mind, place, recs):
    """Who is usually in `place` around this hour: [(key, basis records)]."""
    nowl = local_now(mind)
    h = _hour(nowl)
    days, withs = set(), {}
    for x in recs:
        if x.get("where") != place or age_days(x.get("t")) > PEOPLE_DAYS:
            continue
        dt = to_local(x.get("t"), mind)
        if dt is None or dt.date() == nowl.date() or abs((_hour(dt) - h + 12) % 24 - 12) > 1.0:
            continue
        days.add(dt.date())
        for k in x.get("with") or []:
            withs.setdefault(k, {})[dt.date()] = x
    gone = set()
    for x in recs:   # someone it saw leave from here just now isn't still here
        if x.get("kind") == "left" and x.get("where") == place and age_days(x.get("t")) < 1 / 12.0:
            for k in x.get("with") or []:
                if x.get("text") == "%s left." % mind.people.display(k):
                    gone.add(k)
    out = []
    for k, on in withs.items():
        if k not in gone and len(on) >= MIN_DAYS and len(on) * 2 >= len(days):
            out.append((k, list(on.values()), len(on) / float(len(days))))
    out.sort(key=lambda r: (-r[2], str(r[0] or "")))
    return out


def _scope(recs):
    """Who may hear of something that rests on all of `recs`: None (anyone),
    or the people who were there for every one of them."""
    from .body import meet
    w = None
    for x in recs:
        w = meet(w, x.get("with") or None)
    return w


def picture(mind, place, before=None):
    """What it expects to find in `place` (a key): [{"kind": "thing"|"person",
    "name", "key", "p", "with", "from"}]. `before` leaves out a moment
    just lived, which can't be what it expected."""
    from . import privacy
    from .body import place_name
    if not place or privacy.off_record(mind) or \
            privacy.is_private(mind, place_name(mind, place)):
        return []
    recs = [x for x in mind.live("experiences") if x.get("id") != before]
    items = []
    for key, basis, p in _people_here(mind, place, recs)[:2]:
        items.append({"kind": "person", "name": mind.people.display(key), "key": key,
                      "p": round(min(0.9, p), 2), "with": _scope(basis),
                      "from": [x["id"] for x in basis][-4:]})
    for name, basis, p in _things_here(mind, place, recs):
        if len(items) >= MAX_ITEMS:
            break
        items.append({"kind": "thing", "name": name, "p": round(min(0.9, p), 2),
                      "with": _scope(basis), "from": [x["id"] for x in basis][-4:]})
    return items


def words(items, viewer="*"):
    """'the keys, and probably Sam', from the items `viewer` may hear of
    ("*" is its own view, everything)."""
    shown = [i for i in items if viewer == "*" or _may(i, viewer)]
    things = [_the(i["name"]) for i in shown if i["kind"] == "thing"]
    people = [i["name"] for i in shown if i["kind"] == "person"]
    out = ", ".join(things[:-1]) + (" and " if len(things) > 1 else "") + things[-1] \
        if things else ""
    if people:
        out += (", and probably " if out else "probably ") + " and ".join(people)
    return out


def _may(item, viewer):
    w = item.get("with")
    return w is None or (viewer or None) in w


def expecting(mind, place):
    """The things it would look for in a place, by name: what a detector may
    recognize a little sooner there (robot.adapters.Sightings.expect)."""
    from .people import norm_who
    return [i["name"] for i in picture(mind, norm_who(place)) if i["kind"] == "thing"]


def of_person(mind, key, viewer=None):
    """What it pictures of someone before it meets them, from what `viewer`
    may hear of: {"usually", "last_seemed", "text"}, or None."""
    from . import body, rhythms
    from .envelope import ago
    name = mind.people.display(key)
    out = {}
    for r in rhythms.rhythms(mind, viewer):
        if r["person"].lower() == name.lower() and r["event"] == "arrives":
            out["usually"] = "comes in around %s" % r["around"]
    last = _last_mood(mind, key, viewer=viewer)
    if last:
        out["last_seemed"] = last["affect"]["label"]
        out["when"] = ago(last.get("last_t") or last.get("t"))
    if not out:
        return None
    parts = []
    if out.get("usually"):
        parts.append("%s usually %s" % (name, out["usually"]))
    if out.get("last_seemed"):
        parts.append("the last I saw, they seemed %s (%s)" % (out["last_seemed"], out["when"]))
    out["text"] = "; ".join(parts) + "."
    return out


# ── the picture meets the room ───────────────────────────────────────────────
def _open(mind, place=None):
    for r in reversed(mind.live("imaginings")):
        if r.get("open") and (place is None or r.get("place") == place):
            return r
    return None


def _save(mind, rec):
    recs = mind.stores["imaginings"].load()
    for i, r in enumerate(recs):
        if r.get("id") == rec["id"]:
            recs[i] = rec
            mind.stores["imaginings"].rewrite(recs)
            return
    mind.stores["imaginings"].append(rec)


def _enter(mind, place, moment):
    """It has just come into `place`: picture it, from before it looked."""
    from .body import place_name
    old = _open(mind)
    if old is not None:
        _close(mind, old, left=True)
    items = picture(mind, place, before=moment["id"])
    if not items:
        return None
    for i in items:
        i["met"] = None
    where = place_name(mind, place)
    roots = [moment["id"]]
    for i in items:
        roots += [f for f in i["from"] if f not in roots]
    rec = make_record("im", {"kind": "inference", "ref": moment["id"]}, salience=0.4,
                      text="Coming into %s, I pictured %s." % (_the(where), words(items)),
                      place=place, items=items, imagined=True, open=True, surprises=[],
                      roots=roots)
    return rec if mind.stores["imaginings"].append(rec) else None


def _said_lately(mind, tag):
    for r in mind.live("imaginings"):
        for s in r.get("surprises") or []:
            if s.get("tag") == tag and age_days(s.get("t")) * 24.0 < AGAIN_HOURS:
                return True
    return False


def _surprise(mind, tag, text, strength, scope, moment, basis, gist, place=None):
    """Something wasn't as pictured. Kept with the picture it belongs to, and
    the moment it happened in is remembered better for it."""
    if _said_lately(mind, tag):
        return None
    from .envelope import now_iso
    s = {"tag": tag, "text": text, "gist": gist, "strength": round(strength, 2), "with": scope,
         "t": now_iso(), "from": [x for x in [moment.get("id") if moment else None] if x]}
    rec = _open(mind, place) if place else None
    roots = s["from"] + [b["id"] for b in basis[-3:] if b.get("id")]
    if rec is None:
        rec = make_record("im", {"kind": "inference", "ref": (roots or ["im"])[0]}, salience=0.6,
                          text=text, items=[], imagined=True, open=False, surprises=[], roots=[])
        if place:
            rec["place"] = place
    rec["surprises"].append(s)
    rec["salience"] = 0.6
    rec["roots"] = list(rec.get("roots") or []) + [r for r in roots
                                                   if r not in (rec.get("roots") or [])]
    _save(mind, rec)
    if moment:
        recs = mind.stores["experiences"].load()
        for r in recs:
            if r.get("id") == moment["id"]:
                r["salience"] = round(min(1.0, float(r.get("salience") or 0.5) + 0.15), 4)
        mind.stores["experiences"].rewrite(recs)
    _trim(mind)
    return s


def _trim(mind):
    recs = [r for r in mind.live("imaginings") if not r.get("open")]
    old = [r for r in recs if age_days(r.get("t")) > KEEP_DAYS]
    for r in old + recs[:max(0, len(recs) - len(old) - KEEP)]:
        mind.stores["imaginings"].retire(r["id"], "faded")


def lived(mind, moment, moved=False):
    """A moment it just lived, held against what it pictured. Called for
    every new experience, wherever it came from."""
    where = moment.get("where")
    settle(mind)
    if moved and where:
        _enter(mind, where, moment)
    pic = _open(mind, where) if where else None
    if pic is not None:
        changed = False
        names, here = _names(moment), moment.get("with") or []
        for i in pic["items"]:
            if i.get("met") is None and (
                    (i["kind"] == "thing" and i["name"] in names) or
                    (i["kind"] == "person" and i.get("key") in here
                     and moment.get("kind") != "left")):
                i["met"] = True
                changed = True
        if changed:
            _save(mind, pic)
    if where:
        for n in _names(moment):
            _elsewhere(mind, n, where, moment)
    _early_or_late(mind, moment)
    _changed_mood(mind, moment)


def _elsewhere(mind, name, place, moment):
    """Something found where it doesn't usually live."""
    from .body import place_name, meet
    if name in _wanders(mind):
        return
    days = {}
    for x in mind.live("experiences"):
        if x["id"] == moment["id"] or not x.get("where") or name not in _names(x) or \
                age_days(x.get("t")) > WINDOW_DAYS:
            continue
        dt = to_local(x.get("t"), mind)
        if dt is not None:
            days[(dt.date(), x["where"])] = x
    count = {}
    for (_d, w) in days:
        count[w] = count.get(w, 0) + 1
    if len(days) < MIN_DAYS or not count:
        return
    top = max(sorted(count), key=lambda w: count[w])
    if top == place or count.get(place) or count[top] * 2 < len(days):
        return   # it lives here, or has been found here before
    basis = [x for (_d, w), x in days.items() if w == top]
    scope = meet(_scope(basis), moment.get("with") or None)
    _surprise(mind, "elsewhere:%s:%s" % (name, place),
              "I found the %s in %s; I'd have pictured %s in %s." % (
                  name, _the(place_name(mind, place)), "them" if _are(name) == "are" else "it",
                  _the(place_name(mind, top))),
              0.55, scope, moment, basis, "something wasn't where I'd pictured it", place)


def _early_or_late(mind, moment):
    """Someone coming in, first thing, far from when they usually do."""
    from . import rhythms
    m = _CAME.match(moment.get("text", ""))
    if not m or moment.get("kind") != "arrived" or len(moment.get("with") or []) < 1:
        return
    name = m.group(1)
    key = next((k for k in moment["with"] if mind.people.display(k).lower() == name.lower()),
               "?")
    if key == "?":
        return
    today = (to_local(moment.get("t"), mind) or local_now(mind))
    before = []
    for x in mind.live("experiences"):
        if x["id"] == moment["id"] or x.get("text") != moment["text"]:
            continue
        dt = to_local(x.get("t"), mind)
        if dt is not None and dt.date() == today.date():
            return   # not the first time today
        before.append(x)
    usual = [r for r in rhythms.rhythms(mind, key, lambda x: x["id"] != moment["id"])
             if r["person"].lower() == name.lower() and r["event"] == "arrives"]
    if not usual:
        return
    gap = (_hour(today) - usual[0]["hour"] + 12) % 24 - 12
    if abs(gap) < OFF_HOURS:
        return
    n = max(1, int(round(abs(gap))))
    text = "%s came in about %d hour%s %s than I'd pictured (usually around %s)." % (
        name, n, "" if n == 1 else "s", "earlier" if gap < 0 else "later", usual[0]["around"])
    _surprise(mind, "time:%s" % (key or ""), text, 0.6, [key], moment,
              [x for x in before if key in (x.get("with") or [])][-3:],
              "someone came in at a time I hadn't pictured", moment.get("where"))


def _last_mood(mind, key, before=None, viewer="*"):
    """The last moment that showed how someone seemed, long enough ago to be
    what it pictures of them rather than what it is looking at."""
    from .body import visible
    lo, hi = MOOD_HOURS
    for x in reversed(mind.live("experiences")):
        a = x.get("affect")
        if x.get("id") == before or not isinstance(a, dict) or a.get("who") != key:
            continue
        if viewer != "*" and not visible(x, viewer):
            continue
        h = age_days(x.get("last_t") or x.get("t")) * 24.0
        if h > hi:
            return None
        return x if h >= lo else None
    return None


def _changed_mood(mind, moment):
    from .body import meet
    from .feelings import DISTRESS
    a = moment.get("affect")
    if not isinstance(a, dict):
        return
    key, label = a.get("who"), a.get("label")
    was = _last_mood(mind, key, before=moment["id"])
    if was is None:
        return
    old = was["affect"]["label"]
    better = old in DISTRESS and label in GOOD_MOODS
    worse = old in GOOD_MOODS and label in DISTRESS
    if not (better or worse):
        return
    name = mind.people.display(key)
    how = lambda w: "like they were in pain" if w == "in pain" else w
    text = "%s seems %s now; I'd still pictured them %s, the way they were." % (
        name, how(label), how(old))
    _surprise(mind, "mood:%s:%s" % (key or "", "better" if better else "worse"), text,
              0.55 if better else 0.65,
              meet(moment.get("with") or None, was.get("with") or None), moment, [was],
              "someone isn't how I'd pictured them")


def settle(mind):
    """It has looked around long enough: what it pictured and didn't find.
    Called whenever its mind is read, so nothing needs a timer."""
    from . import privacy
    from .body import here, place_name
    pic = _open(mind)
    if pic is None or getattr(mind, "readonly", False) or privacy.off_record(mind):
        return
    minutes = age_days(pic.get("t")) * 1440.0
    if minutes < LOOK_MINUTES:
        return
    spot = here(mind)
    if not spot or spot["key"] != pic.get("place"):
        _close(mind, pic, left=True)
        return
    looked = any(x.get("where") == pic["place"] and x.get("kind") == "saw" and
                 (x.get("t") or "") >= (pic.get("t") or "") for x in mind.live("experiences"))
    if not looked and minutes < PICTURE_MINUTES and any(
            i["kind"] == "thing" and i.get("met") is None for i in pic["items"]):
        return   # nothing seen here at all yet: it hasn't really looked
    recs = {x["id"]: x for x in mind.live("experiences")}
    missing = [i for i in pic["items"] if i.get("met") is None and
               (looked or i["kind"] == "person")]
    for i in missing:
        i["met"] = False
    _save(mind, pic)
    where = _the(place_name(mind, pic["place"]))
    for i in missing:
        if i["kind"] == "person":
            text = "I thought %s would be in %s around now, and I don't see them." % (
                i["name"], where)
            gist = "someone I'd pictured here isn't"
        else:
            text = "I'd pictured the %s in %s, and I didn't see %s." % (
                i["name"], where, "them" if _are(i["name"]) == "are" else "it")
            gist = "something I'd pictured here isn't"
        _surprise(mind, "missing:%s:%s" % (i["name"], pic["place"]), text,
                  0.5 * float(i.get("p") or 0.7) + 0.1, i.get("with"), None,
                  [recs[f] for f in i["from"] if f in recs], gist, pic["place"])
    _close(mind, next((r for r in mind.live("imaginings") if r["id"] == pic["id"]), pic))


def _close(mind, pic, left=False):
    pic["open"] = False
    _save(mind, pic)
    if not pic.get("surprises"):   # as pictured, or it left before looking: it fades
        mind.stores["imaginings"].retire(pic["id"], "left" if left and not any(
            i.get("met") for i in pic["items"]) else "as pictured")


# ── reading it ───────────────────────────────────────────────────────────────
def surprises(mind, viewer="*", hours=24.0, others=(), strangers=False):
    """What wasn't as it pictured, lately, newest first, that `viewer` (and
    everyone in `others`) may hear of: [{"id", "text", "t", ...}]."""
    settle(mind)
    out = []
    for r in mind.live("imaginings"):
        for n, s in enumerate(r.get("surprises") or []):
            if age_days(s.get("t")) * 24.0 > hours:
                continue
            w = s.get("with")
            if viewer != "*" and w is not None and (
                    strangers or (viewer or None) not in w or any(o not in w for o in others)):
                continue
            out.append(dict(s, id="%s#%d" % (r["id"], n), record=r["id"]))
    out.reverse()   # the last noticed first, also within the same second
    out.sort(key=lambda s: s.get("t") or "", reverse=True)
    return out


def record(mind, days=30.0):
    """How often a room was as it pictured: {"met", "missed"} over `days`,
    counted from the pictures themselves."""
    from .privacy import _everything
    met = missed = 0
    for r in _everything(mind, "imaginings"):
        if age_days(r.get("t")) > days:
            continue
        for i in r.get("items") or []:
            if i.get("met") is True:
                met += 1
            elif i.get("met") is False:
                missed += 1
    return {"met": met, "missed": missed}


def for_want(mind, rec, viewer="*"):
    """What it pictures of where it would like to go, in words, or None."""
    from .people import norm_who
    if rec.get("kind") != "go" or not rec.get("target"):
        return None
    if rec.get("target_kind") == "person":
        got = of_person(mind, mind.people.resolve(rec["target"]))
        return got["text"] if got else None
    said = words(picture(mind, norm_who(rec["target"])), viewer)
    return ("I expect %s." % said) if said else None
