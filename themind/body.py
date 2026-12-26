"""A body: what it lives through, where, and how its body is (format 0.13).

Until now everything this mind knew arrived as words: what someone told it,
and what it said back. A mind with a body lives through things nobody says.
Sam walks in. The room goes dark. It is picked up. Its battery runs low in
the garden. This gives those a place, under the same contracts as
everything else it keeps.

- **Provenance still holds.** An experience persists only with the body's
  own report as its evidence: `src.kind` "sensed", the report verbatim as
  the quote, the sense that made it as the ref. It can no more invent having
  been in the kitchen than invent being told something.
- **theMind never moves the body.** It is told what happened; it commands
  nothing. What the body does is the host's, the way sending a message
  first is the host's.
- **What happened around someone stays with the people who were there.** An
  experience with people present is served to them and to no one else.
- **A flood earns nothing.** The same report again within minutes
  strengthens what is held instead of adding to it, and an hour can only add
  so much.
- **An easy body is a quiet one.** A reading is felt only when it is working
  or strained, and only while it is fresh: a battery level from yesterday
  says nothing about now.
"""

import re

from .envelope import make_record, now_iso, parse_iso, age_days, norm_key, ago
from .envelope import now as clock_now
from .people import norm_who

KINDS = ("saw", "heard", "touched", "did", "felt", "arrived", "left", "happened")
_KIND_ALIASES = {"see": "saw", "seen": "saw", "hear": "heard", "touch": "touched",
                 "do": "did", "done": "did", "feel": "felt", "arrive": "arrived",
                 "leave": "left", "happen": "happened"}

MAX_TEXT = 300            # an experience is a moment, not a transcript
REPEAT_MINUTES = 15       # the same report again this soon strengthens what is held
PER_HOUR = 120            # what an hour can add; a sensor stream is not a life
MAX_LIVE = 500            # past this, the faintest old experiences fade to the archive
PLACE_FRESH_HOURS = 12    # past this, where it last was is no longer where it is
VISIT_GAP_HOURS = 3       # back at the same place after this long is a new visit
BODY_FRESH_MINUTES = 30   # past this, a reading no longer says how the body is

# Each body signal reads 0..1. Energy is good when high; the rest are good
# when low. (working, strained) thresholds, and how each level feels.
SIGNALS = {
    "energy": {"low_is_bad": True, "working": 0.35, "strained": 0.15,
               "notes": ("my energy is running low", "my energy is nearly gone"),
               "crossed": ("My energy ran very low.", "My energy came back.")},
    "heat": {"low_is_bad": False, "working": 0.65, "strained": 0.85,
             "notes": ("I am running warm", "I am running hot, close to my limit"),
             "crossed": ("I ran hot, close to my limit.", "I cooled down again.")},
    "strain": {"low_is_bad": False, "working": 0.65, "strained": 0.85,
               "notes": ("my body is working hard", "my body is working at its limit"),
               "crossed": ("My body worked at its limit.", "The strain on my body eased.")},
    "damage": {"low_is_bad": False, "working": 0.2, "strained": 0.5,
               "notes": ("something in my body is not quite right",
                         "part of me is damaged and not working as it should"),
               "crossed": ("Part of me was damaged.", "The damage in me was mended.")},
}
_SIGNAL_ALIASES = {"battery": "energy", "charge": "energy", "power": "energy",
                   "temperature": "heat", "load": "strain", "effort": "strain"}


# ── small readers ────────────────────────────────────────────────────────────
def _clean(text, n=MAX_TEXT):
    from .inject import _clip
    return _clip(" ".join(str(text or "").split()), n)


def _kind(kind):
    k = str(kind or "").strip().lower()
    k = _KIND_ALIASES.get(k, k)
    return k if k in KINDS else "happened"


def _source(source):
    s = "".join(ch if (ch.isalnum() or ch in " -_.:/") else " " for ch in str(source or "body"))
    return " ".join(s.split())[:40] or "body"


def _when(at):
    """The moment it happened: the host's timestamp if it is a real one
    (a body may report in batches), else now. Never the future."""
    dt = parse_iso(at) if isinstance(at, str) else None
    if dt is None:
        return now_iso()
    now = clock_now()
    if (dt - now).total_seconds() > 300 or (now - dt).days > 365:
        return now_iso()
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def _value(v):
    try:
        v = float(v)
    except Exception:
        return None
    if v != v:          # NaN
        return None
    if 1.0 < v <= 100.0:
        v = v / 100.0   # a percentage
    return max(0.0, min(1.0, v))


def visible(rec, who):
    """An experience with people present is theirs to hear about. One with
    nobody present is the mind's own."""
    present = rec.get("with")
    return not present or (who or None) in present


def meet(a, b):
    """Who may hear of something that rests on two moments: the people who
    were there for both. None is anyone (nobody was there for it but the
    mind); an empty list is no one."""
    if a is None:
        return None if b is None else list(b)
    if b is None:
        return list(a)
    return [k for k in a if k in b]


# ── places ───────────────────────────────────────────────────────────────────
def _places(mind):
    doc = mind.places_doc.load(default={}) or {}
    if not isinstance(doc.get("places"), dict):
        doc["places"] = {}
    return doc


def place_name(mind, key, doc=None):
    if not key:
        return None
    doc = doc or _places(mind)
    return (doc["places"].get(key) or {}).get("name") or key


def _arrive(mind, where, t):
    key = norm_who(where)
    if not key:
        return None
    doc = _places(mind)
    p = doc["places"].get(key)
    if p is None:
        p = doc["places"][key] = {"name": " ".join(str(where).split())[:60],
                                  "first_t": t, "last_t": None, "visits": 0}
    last = p.get("last_t")
    if doc.get("here") != key or not last or age_days(last) * 24.0 >= VISIT_GAP_HOURS:
        p["visits"] = int(p.get("visits") or 0) + 1
    if not last or t >= last:
        p["last_t"] = t
    if not doc.get("here_t") or t >= doc["here_t"]:
        doc["here"], doc["here_t"] = key, t
    mind.places_doc.save(doc)
    return key


def _leave(mind):
    """It has gone somewhere it keeps nothing of: wherever it last was is
    no longer where it is."""
    doc = _places(mind)
    if doc.get("here"):
        doc["here"], doc["here_t"] = None, None
        mind.places_doc.save(doc)


def here(mind):
    """Where it is now, if it knows: {key, name, visits, first_t, since}."""
    doc = _places(mind)
    key, t = doc.get("here"), doc.get("here_t")
    if not key or not t or age_days(t) * 24.0 > PLACE_FRESH_HOURS:
        return None
    p = doc["places"].get(key) or {}
    return {"key": key, "name": p.get("name") or key, "visits": int(p.get("visits") or 0),
            "first_t": p.get("first_t"), "since": t}


def known_places(mind):
    """Every place it has been, most visited first."""
    doc = _places(mind)
    rows = [dict(v, key=k) for k, v in doc["places"].items() if isinstance(v, dict)]
    rows.sort(key=lambda p: (-int(p.get("visits") or 0), p.get("first_t") or ""))
    return rows


# ── experiences ──────────────────────────────────────────────────────────────
def experience(mind, what, kind=None, where=None, present=None, source=None,
               intensity=None, entities=None, at=None, affect=None, activity=None, flag=None):
    """Record something it lived through. Returns the record's id, or None
    when there was nothing to keep (empty, or the hour is full). `affect`
    (0.18) marks a moment that was how someone seemed (feelings.py), and
    `activity` (0.19) one that was what someone was doing (wellbeing.py)."""
    return _record(mind, _clean(what), None, kind, where, present, source, intensity,
                   entities, at, affect, activity, flag)


def _record(mind, text, quote, kind, where, present, source, intensity, entities, at,
            affect=None, activity=None, flag=None):
    if not text:
        return None
    from . import privacy
    if privacy.off_record(mind):
        return None   # off the record: nothing lived now is kept
    if where and privacy.is_private(mind, where):
        _leave(mind)  # somewhere private: it is not where it was, and nothing here is kept
        return None
    kind = _kind(kind)
    t = _when(at)
    store = mind.stores["experiences"]
    recs = store.load()
    tail = recs[-PER_HOUR * 2:]
    if sum(1 for r in tail if age_days(r.get("t")) * 24.0 < 1.0) >= PER_HOUR:
        return None
    place = norm_who(where) if where else None
    key = norm_key(text)
    for r in reversed(tail):
        if (r.get("kind") == kind and r.get("where") == place and norm_key(r.get("text")) == key
                and abs(age_days(r.get("last_t") or r.get("t")) - age_days(t)) * 1440.0
                < REPEAT_MINUTES):
            # The same thing again, this soon: it matters more, it is not two things.
            r["times"] = int(r.get("times") or 1) + 1
            r["salience"] = round(min(1.0, float(r.get("salience") or 0.5) + 0.03), 4)
            r["last_t"] = max(t, r.get("last_t") or r.get("t"))
            if affect and isinstance(r.get("affect"), dict):
                r["affect"]["score"] = max(float(r["affect"].get("score") or 0),
                                           float(affect.get("score") or 0))
            store.rewrite(recs)
            if place:
                _arrive(mind, where, t)
            return r["id"]
    try:
        strength = float(intensity) if intensity is not None else 0.4
    except Exception:
        strength = 0.4
    strength = max(0.0, min(1.0, strength))
    fields = {"text": text, "kind": kind, "times": 1}
    was = here(mind)
    if place:
        fields["where"] = _arrive(mind, where, t)
    if present:
        names = present if isinstance(present, (list, tuple)) else [present]
        keys = []
        for n in names:
            if isinstance(n, str) and n.strip():
                # The learning path: like the first voice it hears, the first
                # person its body is ever with becomes the primary.
                k = mind.people.resolve(n, bind=True)
                mind.people.note_seen(k, n)
                if k not in keys:
                    keys.append(k)
        if keys:
            fields["with"] = keys
    ents = [" ".join(str(e).split())[:40] for e in (entities or [])
            if isinstance(e, str) and e.strip()][:5]
    if ents:
        fields["entities"] = ents
    if isinstance(activity, dict) and activity.get("label"):
        fields["activity"] = {k: activity[k] for k in ("who", "label", "pet") if k in activity}
    if isinstance(flag, dict) and flag.get("asked"):
        fields["flag"] = {k: flag[k] for k in ("who", "asked") if k in flag}
    if isinstance(affect, dict) and affect.get("label"):
        fields["affect"] = {k: affect[k] for k in ("who", "label", "source", "score")
                            if k in affect}
    rec = make_record("x", {"kind": "sensed", "quote": (quote or text)[:MAX_TEXT],
                            "ref": _source(source)},
                      salience=0.35 + 0.4 * strength, **fields)
    rec["t"] = t
    if not store.append(rec):
        return None
    labels = list(ents)
    if place:
        labels.append(place_name(mind, place))
    if labels:
        mind.graph.touch(labels, src_ref=rec["id"])
    if kind in ("saw", "heard", "did", "happened", "touched"):
        try:
            from . import home
            home.sensed(mind, text, where)   # "The kettle is on." (1.25)
        except Exception:
            pass
        try:
            from . import garden
            if kind != "heard":
                garden.sensed(mind, text)    # "I watered the roses.", "The roses look droopy." (1.31)
        except Exception:
            pass
    # As it happens, not looking back (`at`): was it as pictured? did it do that? (1.26)
    for faculty in ("imagine", "effect", "project") if age_days(rec.get("t")) * 1440.0 < 5.0 \
            else ():
        try:
            if faculty == "project":
                from . import projects
                projects.lived(mind, rec)   # one more for what it's working on? (1.27)
            elif faculty == "imagine":
                from . import imagine
                imagine.lived(mind, rec, moved=bool(place) and (was or {}).get("key") != place)
            else:
                from . import effect
                effect.lived(mind, rec)
        except Exception:
            pass   # a moment is kept whatever it was held against
    _fade(mind, store)
    return rec["id"]


def _fade(mind, store):
    """Past the ceiling, the faintest of the oldest experiences move to the
    archive. Nothing is deleted; it is simply no longer close to hand."""
    recs = store.load()
    over = len(recs) - MAX_LIVE
    if over <= 0:
        return
    oldest = sorted(recs, key=lambda r: r.get("t", ""))[:max(over * 4, 20)]
    for r in sorted(oldest, key=lambda r: (float(r.get("salience") or 0), r.get("t", "")))[:over]:
        store.retire(r["id"], "faded")


def lived(mind, who=None):
    """Every experience this speaker may hear about, oldest first."""
    recs = [r for r in mind.live("experiences") if visible(r, who)]
    return recs


# ── where things are ─────────────────────────────────────────────────────────
_SAW = re.compile(r"^I saw (?:the |a |an |some )?(.+?)\.?$")


def _one(word):
    """keys -> key, glasses -> glass, boxes -> box: enough to match what
    someone asks for with what it saw."""
    w = word.lower()
    if len(w) > 4 and w.endswith(("ches", "shes", "xes", "sses", "zes")):
        return w[:-2]
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def _words_of(text):
    return [_one(w) for w in re.findall(r"[a-z0-9']+", str(text or "").lower())]


def things(mind, who=None, visible=None):
    """Every thing it has seen, and the last time and place it saw it:
    {name: record}. People and places are not things."""
    try:
        people = {n.lower() for n in [mind.people.primary_name or ""] +
                  [mind.people.display(k) for k in mind.people.others()] if n}
    except Exception:
        people = set()
    places = {p.get("name", "").lower() for p in known_places(mind)}
    out = {}
    for x in lived(mind, who):
        if visible and not visible(x):
            continue
        names = list(x.get("entities") or [])
        m = _SAW.match(x.get("text", ""))
        if m:
            names.append(m.group(1))
        for n in names:
            low = " ".join(str(n).split()).lower()
            if not low or low in people or low in places:
                continue
            out[low] = x
    return out


def where_is(mind, thing, who=None, visible=None):
    """Where it last saw `thing`: {"thing", "where", "t", "text"}, or None."""
    want = _words_of(thing)
    if not want:
        return None
    best = None
    for name, x in things(mind, who, visible).items():
        have = _words_of(name)
        if have and all(w in want for w in have) or all(w in have for w in want):
            if best is None or (x.get("last_t") or x.get("t")) > (best[1].get("last_t")
                                                                   or best[1].get("t")):
                best = (name, x)
    if best is None:
        return None
    name, x = best
    return {"thing": name, "where": place_name(mind, x["where"]) if x.get("where") else None,
            "t": x.get("last_t") or x.get("t"), "text": x.get("text"),
            "usually": usual_place(mind, name, who, visible)}


USUAL_DAYS = 30
USUAL_MIN = 3   # sightings on this many days (or visits) before it knows where it usually is


def usual_place(mind, thing, who=None, visible=None):
    """Where `thing` usually is: the place it has been seen on the most
    days in the last month, once it's been seen on three or more, and
    there at least half of them. None otherwise (1.25)."""
    from .envelope import to_local
    want = _words_of(thing)
    if not want:
        return None
    seen = set()
    for x in lived(mind, who):
        if not x.get("where") or (visible and not visible(x)) or age_days(x.get("t")) > USUAL_DAYS:
            continue
        names = list(x.get("entities") or [])
        m = _SAW.match(x.get("text", ""))
        if m:
            names.append(m.group(1))
        if any(_words_of(n) == want for n in names):
            try:
                day = to_local(x.get("t"), mind).strftime("%Y-%m-%d")
            except Exception:
                day = str(x.get("t", ""))[:10]
            seen.add((day, x["where"]))
    if len(seen) < USUAL_MIN:
        return None
    count = {}
    for _day, where in seen:
        count[where] = count.get(where, 0) + 1
    top = max(sorted(count), key=lambda w: count[w])
    if count[top] * 2 < len(seen):
        return None
    return place_name(mind, top)


def mentioned(mind, text, who=None, visible=None):
    """The things a message asks about, with where it last saw each."""
    said = set(_words_of(text))
    out = []
    for name in things(mind, who, visible):
        words = _words_of(name)
        if words and all(w in said for w in words):
            hit = where_is(mind, name, who, visible)
            if hit and hit not in out:
                out.append(hit)
    return out[:3]


def describe(mind, rec, who=None, doc=None):
    """'Sam walked in (kitchen, with Sam, 2 hours ago)'."""
    parts = []
    if rec.get("where"):
        parts.append(place_name(mind, rec["where"], doc))
    names = [mind.people.display(k) for k in (rec.get("with") or [])]
    if names:
        parts.append("with " + ", ".join(names))
    if int(rec.get("times") or 1) > 1:
        parts.append("%d times" % int(rec["times"]))
    a = ago(rec.get("t"))
    if a:
        parts.append(a)
    return rec.get("text", "") + (" (%s)" % ", ".join(parts) if parts else "")


# ── the body's condition ─────────────────────────────────────────────────────
def level_of(name, value):
    spec = SIGNALS[name]
    if spec["low_is_bad"]:
        if value <= spec["strained"]:
            return "strained"
        if value <= spec["working"]:
            return "working"
        return "easy"
    if value >= spec["strained"]:
        return "strained"
    if value >= spec["working"]:
        return "working"
    return "easy"


def sense(mind, readings, at=None):
    """Take the body's readings. A reading that crosses into strain, or
    comes all the way back from it, is also something it lived through.
    Coming back is judged from the whole way down, not the last reading: a
    battery charges up through the middle, and wavering around the line
    in between is one low, not many, until it has truly recovered."""
    if not isinstance(readings, dict):
        return read(mind)
    t = _when(at)
    doc = mind.body_doc.load(default={}) or {}
    signals = doc.get("signals") if isinstance(doc.get("signals"), dict) else {}
    levels = doc.get("levels") if isinstance(doc.get("levels"), dict) else {}
    # Which signals have run low and not yet come all the way back. A folder
    # written before this was kept reads its strained levels as down.
    down = doc.get("down") if isinstance(doc.get("down"), dict) else \
        {n: True for n, lv in levels.items() if lv == "strained"}
    crossings = []
    for raw, v in readings.items():
        name = _SIGNAL_ALIASES.get(str(raw).strip().lower(), str(raw).strip().lower())
        if name not in SIGNALS:
            continue
        value = _value(v)
        if value is None:
            continue
        signals[name] = {"value": round(value, 4), "t": t}
        level = level_of(name, value)
        if level == "strained" and not down.get(name):
            crossings.append((name, 0, value))
            down[name] = True
        elif level == "easy" and down.get(name):
            crossings.append((name, 1, value))
            down[name] = False
        levels[name] = level
    doc["signals"], doc["levels"] = signals, levels
    doc["down"] = {n: True for n, d in down.items() if d}
    mind.body_doc.save(doc)
    spot = here(mind)
    for name, which, value in crossings:
        rid = _record(mind, SIGNALS[name]["crossed"][which], "%s %.2f" % (name, value), "felt",
                      spot["name"] if spot else None, None, "body",
                      0.8 if which == 0 else 0.4, None, t)
        try:   # a body running low needs something; coming back, the need is met
            from .cognition import intend
            if which == 0:
                intend.need(mind, name, rid)
            else:
                intend.met(mind, name)
        except Exception:
            pass
    return read(mind)


def read(mind):
    """[(signal, level, note)] for every fresh reading, worst first."""
    doc = mind.body_doc.load(default={}) or {}
    signals = doc.get("signals") if isinstance(doc.get("signals"), dict) else {}
    out = []
    for name, spec in SIGNALS.items():
        s = signals.get(name)
        if not isinstance(s, dict) or s.get("value") is None:
            continue
        if age_days(s.get("t")) * 1440.0 > BODY_FRESH_MINUTES:
            continue
        level = level_of(name, float(s["value"]))
        note = {"working": spec["notes"][0], "strained": spec["notes"][1]}.get(level, "")
        out.append(("body " + name, level, note))
    rank = {"strained": 0, "working": 1, "easy": 2}
    out.sort(key=lambda row: rank.get(row[1], 9))
    return out


def felt(mind):
    """Only what is working or strained."""
    return [row for row in read(mind) if row[1] in ("working", "strained")]
