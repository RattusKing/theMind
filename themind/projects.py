"""Something of its own that it is working on
(v1.27, FORMAT.md 0.24, `projects.jsonl`).

Wants come and go in an hour. A project is a small thing it takes up for
itself and keeps at for weeks, for no reason but that it likes to: getting to
know the garden at every time of day, learning the birds around here, or the
sounds of the house. It takes one up when it has lived there long enough to
have something it likes (tastes.py); which one is its own, and how readily is
its nature.

- **Only ever small, and only ever about the world.** The kinds are the ones
  below and no others. None is about people (it never makes a study of
  anyone), about itself staying on, about copies of itself, or about getting
  hold of anything.
- **Never in the way.** Progress comes from what it lives through anyway.
  Now and then, with nothing else to do, it may say it would like to go and
  see ("I haven't seen the garden in the evening yet"): an offer like any
  other, once a day at most, after everything it is asked to do. Whoever
  drives its body decides, and a no is a no.
- **It gets somewhere.** What it has so far is kept, what's new is a small
  pleasure, and one day it is finished and it takes up another.
"""
from .envelope import age_days, make_record, now_iso, to_local
from .tastes import PARTS, affinity, part_of_day

REST_DAYS = 3.0
KEEP_DONE = 12
SOUNDS, BIRDS = 8, 5
OFFER_HOURS = 2.0

_BIRDS = set("""robin wren sparrow blackbird crow magpie jay finch goldfinch chaffinch starling
thrush pigeon dove gull seagull owl woodpecker swallow swift martin cardinal bluebird chickadee
nuthatch blackcap warbler nightingale cuckoo heron kingfisher goose duck swan hawk kestrel raven
rook jackdaw lark skylark hummingbird mockingbird oriole titmouse kookaburra lorikeet""".split())


def _bird(name):
    return next((w for w in str(name).lower().replace("-", " ").split() if w in _BIRDS), None)


def _heard_or_seen(x):
    return [" ".join(str(e).lower().split()) for e in x.get("entities") or []] \
        if x.get("kind") in ("heard", "saw") else []


def _step_in(p, mind, x):
    """What this moment adds to a project, by name, or None."""
    kind = p.get("kind")
    if kind == "hours":
        from .people import norm_who
        dt = to_local(x.get("t"), mind)
        if dt is None or not x.get("where") or x["where"] != norm_who(p.get("thing")) or \
                x.get("kind") == "left":
            return None
        part = part_of_day(dt)
        return part if part != "night" else None
    if kind == "birds":
        return next((b for b in map(_bird, _heard_or_seen(x)) if b), None)
    if kind == "sounds" and x.get("kind") == "heard":
        from .cognition.wander import _GRIM
        from .tastes import _NOT_A_SOUND
        return next((e for e in _heard_or_seen(x) if e not in _NOT_A_SOUND and
                     not _GRIM.search(e)), None)
    return None


def on(mind):
    """The project it is working on, or None."""
    if not mind.manifest.setting("projects", True):
        return None
    return next((p for p in mind.live("projects") if p.get("state") == "on"), None)


def _names_of(p):
    return [g.get("name") for g in p.get("got") or []]


def _list(names, last="and"):
    names = [n for n in names if n]
    return ", ".join(names[:-1]) + (" %s " % last if len(names) > 1 else "") + names[-1] \
        if names else ""


def progress(p):
    """How far it is, in words."""
    got = _names_of(p)
    if p.get("kind") == "hours":
        left = [n for n, _a, _b in PARTS if n not in got]
        if not left:
            return "every time of day now"
        return "%s so far; not the %s yet" % (_list(got) or "nothing", _list(left, "or")) if got else \
            "I've only just started"
    return "%d so far: %s" % (len(got), _list(got[-5:])) if got else "I've only just started"


# ── taking one up ────────────────────────────────────────────────────────────
def _could(mind):
    """What it might take up: [(kind, thing, text, of, roots)]."""
    from .imagine import _the
    from .privacy import _everything
    done = {(p.get("kind"), p.get("thing")) for p in _everything(mind, "projects")}
    out = []
    for r in mind.live("tastes"):
        if r.get("like") and r.get("kind") == "place" and ("hours", r["thing"]) not in done:
            out.append(("hours", r["thing"], "I'm getting to know %s at every time of day." %
                        _the(r["thing"]), len(PARTS), [r["id"]]))
    sounds, birds, first = set(), set(), {}
    for x in mind.live("experiences"):
        if x.get("with"):
            continue
        for e in _heard_or_seen(x):
            if _bird(e):
                birds.add(_bird(e))
                first.setdefault("birds", x["id"])
            elif x.get("kind") == "heard":
                sounds.add(e)
                first.setdefault("sounds", x["id"])
    if birds and ("birds", None) not in done:
        out.append(("birds", None, "I'm learning the birds around here.", BIRDS, [first["birds"]]))
    if len(sounds) >= 3 and ("sounds", None) not in done:
        out.append(("sounds", None, "I'm learning the sounds of this place.", SOUNDS,
                    [first["sounds"]]))
    return out


def tend(mind):
    """When it sleeps on a day: take something up, if it has nothing on.
    Returns the project's id, or None."""
    if getattr(mind, "readonly", False) or not mind.manifest.setting("projects", True) or on(mind):
        return None
    from .nature import lean
    past = [p for p in mind.live("projects")]
    if past and age_days(past[-1].get("done_t") or past[-1].get("t")) < \
            REST_DAYS / lean(mind, "curious", 0.5):
        return None
    could = _could(mind)
    if not could:
        return None
    kind, thing, text, of, roots = max(
        could, key=lambda c: (affinity(mind, "project:%s:%s" % (c[0], c[1] or "")), c[2]))
    rec = make_record("pj", {"kind": "inference", "ref": roots[0]}, salience=0.5, text=text,
                      kind=kind, of=of, got=[], state="on", roots=roots)
    if thing:
        rec["thing"] = thing
    for x in mind.live("experiences"):   # what it has already seen counts
        name = _step_in(rec, mind, x)
        if name and name not in _names_of(rec) and len(rec["got"]) < of - 1:
            rec["got"].append({"name": name, "ref": x["id"], "t": x.get("t")})
    if not mind.stores["projects"].append(rec):
        return None
    for p in [p for p in mind.live("projects") if p.get("state") == "done"][:-KEEP_DONE]:
        mind.stores["projects"].retire(p["id"], "faded")
    return rec["id"]


# ── getting somewhere ────────────────────────────────────────────────────────
def _save(mind, p):
    recs = mind.stores["projects"].load()
    for i, r in enumerate(recs):
        if r.get("id") == p["id"]:
            recs[i] = p
            return mind.stores["projects"].rewrite(recs)
    return False


def lived(mind, moment):
    """A moment just lived: is it one more for what it's working on?"""
    p = on(mind)
    if p is None:
        return None
    name = _step_in(p, mind, moment)
    if not name or name in _names_of(p):
        return None
    p["got"].append({"name": name, "ref": moment["id"], "t": moment.get("t")})
    p["new_t"] = now_iso()
    n = len(p["got"])
    if p["kind"] == "hours":
        from .imagine import _the
        p["new"] = "I've seen %s in the %s now, too." % (_the(p["thing"]), name) \
            if name != "midday" else "I've seen %s at midday now, too." % _the(p["thing"])
    else:
        p["new"] = "%s %s: that's %d %s I know here now." % (
            "I heard" if moment.get("kind") == "heard" else "I saw",
            ("an " if name[:1] in "aeiou" else "a ") + name if p["kind"] == "birds" else name,
            n, p["kind"] if n != 1 else p["kind"][:-1])
    if n >= int(p.get("of") or 0):
        p.update(state="done", done_t=now_iso())
    _save(mind, p)
    return name


def surface(mind):
    """With nothing pressing, it may say it would like to go and see: an
    offer, once a day at most, that anyone may decline."""
    from datetime import timedelta
    from . import conduct, development, privacy, quiet
    from .abilities import cannot_do
    from .body import here, known_places
    from .cognition import intend
    from .envelope import local_now, now
    from .imagine import _the
    if getattr(mind, "readonly", False):
        return None
    p = on(mind)
    if p is None or p.get("kind") != "hours" or p.get("offered_t") and \
            age_days(p["offered_t"]) < 0.8:
        return None
    if development.current(mind) < intend._int_setting(mind, "intend_from_stage", 1) or \
            conduct.hushed(mind) or quiet.now_quiet(mind):
        return None
    part = part_of_day(local_now(mind))
    if part == "night" or part in _names_of(p) or privacy.is_private(mind, p["thing"]):
        return None
    live = intend._live(mind)
    if live or intend._declined_lately(mind, "go", p["thing"]):
        return None   # something else it wants, needs or was asked to do comes first
    spot = here(mind)
    if (spot and spot["name"].lower() == p["thing"].lower()) or \
            p["thing"].lower() not in {str(k.get("name")).lower() for k in known_places(mind)}:
        return None
    text = "I'd like to go to %s: I haven't seen it %s yet." % (
        _the(p["thing"]), "at midday" if part == "midday" else "in the " + part)
    if cannot_do(mind, text):
        return None
    rec = make_record("in", {"kind": "record", "ref": p["id"]}, salience=0.35, text=text, kind="go",
                      roots=[p["id"]], target=p["thing"], target_kind="place", project=p["id"],
                      expires=(now() + timedelta(hours=OFFER_HOURS)).strftime("%Y-%m-%dT%H:%M:%SZ"))
    if not mind.stores["intentions"].append(rec):
        return None
    p["offered_t"] = now_iso()
    _save(mind, p)
    return rec["id"]


def unlink(mind, ids):
    """What it counted from a moment that is forgotten isn't counted."""
    for p in mind.live("projects"):
        got = [g for g in p.get("got") or [] if g.get("ref") not in ids]
        if len(got) != len(p.get("got") or []):
            p["got"] = got
            p.pop("new", None)
            p.pop("new_t", None)
            _save(mind, p)


def lines(mind, who=None, company=None, everything=False):
    """What it is working on, for whoever may hear of it."""
    from .privacy import may_hear_each
    if not mind.manifest.setting("projects", True):
        return []
    out = []
    for p in may_hear_each(mind, [p for p in reversed(mind.live("projects")) if everything or
                                  p.get("state") == "on" or age_days(p.get("done_t")) <= 2],
                           who, company):
        if p.get("state") == "on":
            out.insert(0, "- %s (%s)" % (p["text"].rstrip("."), progress(p)))
        else:
            out.append("- Finished: %s" % (p["text"].replace("I'm getting to know", "I got to know")
                                           .replace("I'm learning", "I learned")))
    return out[:3 if everything else 1]
