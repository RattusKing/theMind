"""Outside jobs (v1.31, FORMAT.md 0.28, `jobs.jsonl`).

Rake the leaves, take the bins out, weed the bed, bring the parcel in. Done a
step at a time, so that a job can stop for the rain and carry on tomorrow:

- **In the yard, when asked.** A grown-up from home asking is enough, once
  the yard is allowed (`yard.py`). Watering what's due it may think of itself.
- **Done the way it's done here.** Shown how ("here's how to take the bins
  out: ..."), those are the steps.
- **Blades, heights, chemicals and fire are different.** Each time takes a
  yes of its own, and that grown-up staying out there with it. Nobody there:
  it stops.
- **Whoever comes close comes first.** A child, a pet or anyone else near
  what it's doing: it waits. With a blade, it stops.
- **It says how it went.** Done, half done, or that it couldn't.

theMind moves nothing: it says "go on", "wait", "stop", "come home", and the
body does the job. Whether a rake is in reach of a small hand is the body's to
see, at that moment, and its own safety always comes first.
"""
import re

from . import freedom
from .envelope import age_days, make_record, now_iso

KEEP = 100              # how many jobs it remembers
KEEP_DAYS = 3.0         # a job half done is offered again this long
ASK_HOURS = 12.0
CLOSE_SECONDS = 60.0    # someone was close: wait this long after the last sign
AGAIN_HOURS = 6.0       # after "I couldn't", it doesn't try the same thing at once
OPEN = ("asked", "ready", "on", "paused")
STOPPED = "I was told to stop"

_WHERE = r"(?:\s+(?:in|on|from|along|by|off|around)\s+(?:the\s+|our\s+)?(?P<where>[a-z][a-z' -]{2,30}?))?"
_END = r"(?=\s*(?:[.,!?;]|$)|\s+(?:please|now|today|for\s+me|when|before|if|and|then|again|tonight|every|this|later|tomorrow)\b)"
_JOBS = [(k, re.compile(r"\b(?P<job>" + p + r")" + _WHERE + _END, re.I)) for k, p in (
    ("rake", r"(?:rake|sweep|clear|gather|pick)(?:\s+up)?\s+(?:the\s+|those\s+|up\s+the\s+|some\s+)?(?:fallen\s+|dead\s+)?leaves"),
    ("sweep", r"(?:sweep|hose\s+down|wash|clean)(?:\s+off|\s+down)?\s+(?:the\s+|our\s+)?(?:back\s+|front\s+)?(?:patio|path|porch|driveway|drive|steps|deck|"
              r"terrace|pavement|sidewalk|yard)"),
    ("weed", r"(?:weed\s+(?:the\s+|our\s+)?(?:[a-z]+\s+){0,2}?(?:beds?|garden|patch|path|borders?|yard|patio|planters?|tomatoes|vegetables|flowers)|"
             r"(?:pull|dig)(?:\s+up|\s+out)?\s+(?:the\s+|some\s+)?weeds|do\s+(?:the\s+|some\s+)weeding)"),
    ("mow", r"(?:mow|cut)\s+(?:the\s+|our\s+)?(?:back\s+|front\s+)?(?:lawn|grass|yard)"),
    ("trim", r"(?:trim|cut\s+back|cut|prune|clip)\s+(?:the\s+|our\s+)?(?:hedges?|bush(?:es)?|branch(?:es)?|tree|trees|roses|shrubs?)"),
    ("water", r"water\s+(?:the\s+|our\s+|my\s+)?(?:[a-z]+\s+){0,2}?[a-z]+"),
    ("bins", r"(?:take|put|bring|wheel|roll|move)\s+(?:out\s+|in\s+|back\s+)?(?:the\s+|our\s+)?(?:trash|garbage|rubbish|recycling|bins?|trash\s+cans?|"
             r"compost)(?:\s+(?:bins?|cans?|bags?))?(?:\s+(?:back\s+)?(?:out|in|down|up|round|to\s+the\s+(?:curb|kerb|street|road|bin)))?"),
    ("parcel", r"(?:bring|get|fetch|take|carry|pick\s+up)\s+(?:in\s+)?(?:the\s+|that\s+|those\s+|our\s+|my\s+)?(?:packages?|parcels?|delivery|deliveries|"
               r"mail|post|newspaper|paper)(?:\s+(?:in|inside|up))?"),
    ("snow", r"(?:shovel|clear|sweep)\s+(?:the\s+|up\s+the\s+)?(?:snow|ice|driveway|path)"),
    ("wash", r"wash\s+(?:the\s+|our\s+|my\s+)?(?:car|van|truck|bikes?|outside\s+windows?)"),
    ("gutters", r"(?:clean|clear)(?:\s+out)?\s+(?:the\s+|our\s+)?(?:gutters?|roof|chimney)"),
    ("spray", r"(?:spray|treat|fertili[sz]e|feed)\s+(?:the\s+|our\s+)?(?:weeds?|lawn|roses|plants|garden|bugs?|trees?|tomatoes|grass)"),
    ("pick", r"(?:pick|harvest)\s+(?:the\s+|some\s+|our\s+)?(?:ripe\s+)?(?:strawberries|tomatoes|apples|beans|peas|berries|raspberries|blueberries|lettuce|"
             r"herbs|flowers|cucumbers|peppers|pears|plums|cherries)"),
    ("plant", r"plant\s+(?:the\s+|some\s+|these\s+|those\s+)?[a-z]+(?:\s+[a-z]+)?"),
    ("birds", r"(?:feed\s+the\s+birds|fill\s+(?:up\s+)?the\s+bird\s+(?:feeder|bath))"),
    ("washing", r"(?:hang(?:\s+out|\s+up)?|bring(?:\s+in)?|take(?:\s+in|\s+down)?)\s+(?:the\s+|our\s+)?(?:washing|laundry)(?:\s+(?:in|out))?"),
    ("wood", r"(?:chop|split|stack|saw)\s+(?:the\s+|some\s+)?(?:fire\s?)?(?:wood|logs?)"),
    ("fire", r"(?:light|start|tend)\s+(?:the\s+|a\s+|up\s+the\s+)?(?:grill|barbecue|bbq|bonfire|fire\s?pit)"),
    ("pool", r"(?:clean|treat|skim)\s+(?:the\s+|our\s+)?(?:pool|hot\s+tub)"))]

DANGER = [(re.compile(p, re.I), why) for p, why in (
    (r"\b(?:mow\w*|cut\s+(?:the\s+)?(?:\w+\s+)?(?:lawn|grass)|chain\s?saws?|saws?|axes?|hatchet|chop\w*|split\w*\s+(?:\w+\s+)?(?:wood|logs?)|hedge\w*|trim\w*|prun\w*|"
     r"shears|secateurs|machete|strimmers?|weed\s?whackers?|weed\s?eaters?|brush\s?cutters?|blades?|knife|knives)\b", "it has blades"),
    (r"\b(?:ladders?|gutters?|roofs?|chimneys?|climb\w*)\b", "it's up high"),
    (r"\b(?:pesticides?|herbicides?|weed\s?killers?|insecticides?|bleach|chemicals?|chlorine|acid|spray\w*|fertili[sz]\w*|treat\w*|poison\w*|pools?|hot\s+tub|"
     r"petrol|gasoline|gas\s+can)\b", "it uses chemicals"),
    (r"\b(?:fires?|fire\s?pit|bonfires?|grills?|barbecues?|bbqs?|burn\w*|matches|lighters?|blow\s?torch)\b", "it's fire"),
    (r"\b(?:pressure\s+wash\w*|power\s+(?:tools?|wash\w*)|drills?|generator)\b", "it's a power tool"))]
WIDE = {"rake": r".", "weed": r"\b(?:beds?|borders?|patch|path|patio|garden|planters?)\b", "mow": r"\b(?:lawn|grass)\b",
        "snow": r"\b(?:path|drive\w*|patio|steps|walk\w*|porch)\b"}   # done one part of the yard at a time


def danger(text):
    """Why this takes a yes and a grown-up beside it, or None."""
    return next((why for pat, why in DANGER if pat.search(str(text or ""))), None)


def parse(text):
    """{"kind", "task", "where"} when this is a job for outside, or None."""
    text = " ".join(str(text or "").replace("’", "'").split())
    for kind, pat in _JOBS:
        m = pat.search(text)
        if not m:
            continue
        task, where = m.group("job").lower().strip(), (m.group("where") or "").strip() or None
        if kind == "water" and not re.search(r"\b(?:garden|lawn|grass|yard|beds?|pots?)\b", task):
            from .garden import WORDS
            if not re.search(r"\b(?:%s)$" % WORDS, task, re.I):
                continue
        if kind == "plant":
            from .garden import WORDS
            if not re.search(r"\b(?:%s)\b" % WORDS, task[6:], re.I):
                continue
        whole = task + (" " + text[m.end("job"):m.end("where")].strip() if where else "")
        return {"kind": kind, "task": whole, "where": where}
    return None


def for_here(mind, text):
    """`parse`, for this home: not the pots in the kitchen, nor the parcel
    that is waiting at the post office."""
    from . import errands, garden
    got = parse(text)
    if got is None:
        return None
    if got["where"] and (garden._IN.search(got["where"]) or errands.kind_of(got["where"]) or
                         errands._route_named(mind, got["where"])):
        return None
    if got["kind"] == "water":
        p = garden._find(garden._doc(mind), re.sub(r"^water\s+(?:the\s+|our\s+|my\s+)?", "", got["task"]), got["where"])
        if p and not garden.outdoors(mind, p):
            return None
    return got


# ── the record ───────────────────────────────────────────────────────────────
def _write(mind, rec):
    recs = mind.stores["jobs"].load()
    for i, r in enumerate(recs):
        if r.get("id") == rec["id"]:
            recs[i] = rec
            return mind.stores["jobs"].rewrite(recs)
    return False


def _live(mind):
    out = []
    for r in mind.live("jobs"):
        if r.get("state") not in OPEN:
            continue
        old = age_days(r.get("t")) or 0.0
        if r["state"] == "asked" and old * 24.0 > ASK_HOURS or r["state"] in ("ready", "paused") and old > KEEP_DAYS:
            continue
        if r["state"] == "on" and (age_days(r.get("event_t") or r.get("t")) or 0.0) > 0.5:
            continue   # its body never said how that ended
        out.append(r)
    return out


def current(mind):
    """The job it's on, or would do next: under way first, then those asked
    of it, oldest first, then its own."""
    order = {"on": 0, "asked": 1, "paused": 2, "ready": 2}
    return next(iter(sorted(_live(mind), key=lambda r: (order[r["state"]], r.get("by") == "self", r.get("t") or ""))), None)


def _where_ok(mind, where):
    """Is this part of its yard? A place it doesn't know is taken to be the yard."""
    from . import yard
    y = freedom.yard(mind)
    if y is None:
        return False
    if not where or yard.is_yard(mind, where):
        return True
    return not re.search(r"\b(?:curb|kerb|street|road|pavement|sidewalk|neighbou?r\w*|park|gate|alley|lane)\b", where, re.I)


def _steps(mind, task, kind, where):
    from . import procedures
    shown = procedures.find(mind, task)
    if shown and shown.get("steps"):
        return list(shown["steps"]), mind.people.display(shown.get("who")) if shown.get("who") or \
            mind.people.primary_name else None
    parts = [p for p in (freedom.yard(mind) or {}).get("parts") or [] if kind in WIDE and re.search(WIDE[kind], p, re.I)]
    if kind in WIDE and not where and len(parts) > 1 and not any(freedom.key(p) in freedom.key(task) for p in parts):
        return ["%s: %s" % (task, p) for p in parts[:8]], None
    return [task], None


def ask(mind, task, who=None, by="person", want=None, kind=None, plants=None):
    """A job outside, for someone, or its own idea. Returns `status`, or None
    when it isn't one, or isn't theirs to give."""
    from . import conduct, outings, privacy
    if getattr(mind, "readonly", False) or privacy.off_record(mind) or conduct.resists(task):
        return None
    if by == "person" and not outings.may_decide(mind, who) or freedom.yard(mind) is None:
        return None
    got = for_here(mind, task) or {"kind": kind or "job", "task": " ".join(str(task or "").split()).strip(" .!?")[:120], "where": None}
    if not got["task"]:
        return None
    old = next((r for r in _live(mind) if freedom.key(r["task"]) == freedom.key(got["task"])), None)
    if old:
        return status(mind, old)
    why = danger("%s %s" % (got["task"], got["where"] or ""))
    steps, shown = _steps(mind, got["task"], got["kind"], got["where"])
    why = why or next((danger(s) for s in steps if danger(s)), None)
    if by == "self" and why:
        return None   # nothing with a blade is its own idea
    left = next((r for r in reversed(mind.live("jobs")) if r.get("state") == "no" and r.get("why") == STOPPED and
                 r.get("steps") == steps and (age_days(r.get("end_t")) or 0) < 1.0), None)
    rec = make_record("jb", {"kind": "record", "ref": want or by}, salience=0.6, text="I'd like to %s." % got["task"],
                      task=got["task"], kind=got["kind"], where=got["where"], steps=steps, at=left["at"] if left else 0,
                      state="asked" if why else "ready", who=mind.people.resolve(who) if who else None, by=by)
    for k, v in (("danger", why), ("shown_by", shown), ("want", want), ("plants", plants), ("own", by == "self" or None)):
        if v:
            rec[k] = v
    if not mind.stores["jobs"].append(rec):
        return None
    for old in mind.live("jobs")[:-KEEP]:
        if old.get("state") not in OPEN:
            mind.stores["jobs"].retire(old["id"], "faded")
    return status(mind, rec)


def _yes_name(rec):
    return "job " + rec["id"]


def answer(mind, yes=True, by=None, job=None):
    """A grown-up's yes (or no) to a job that takes one. For the library, the
    command line and a yes said out loud; never the web API or the MCP door."""
    rec = next((r for r in _live(mind) if (job is None or r["id"] == job) and (not yes or r["state"] == "asked")), None)
    if rec is None or getattr(mind, "readonly", False):
        return None
    if not yes:
        freedom.take_back(mind, _yes_name(rec))
        _end(mind, rec, "no", "I was told not to")
        return status(mind, rec)
    freedom.say_yes(mind, _yes_name(rec), 4.0, by=by)
    rec["state"] = "ready"
    _write(mind, rec)
    return status(mind, rec)


def _yes(mind, rec):
    return not rec.get("danger") or freedom.yes_for(mind, _yes_name(rec)) is not None


def check(mind, rec, names=(), staying=False):
    """What stands in the way of doing it now: {"ok", "why_not": [...]}."""
    from . import abilities, outings, yard
    c = yard.check(mind, names, staying)
    why = list(c["why_not"])
    cant = abilities.cannot_do(mind, rec["task"])
    if cant:
        why.append("my body can't %s" % cant)
    if not _where_ok(mind, rec.get("where") or (re.search(r"\b(?:curb|kerb|street|road)\b", rec["task"]) or [None])[0]):
        why.append("that's past the edge of my yard")
    if rec.get("danger"):
        if not _yes(mind, rec):
            why.append("%s, and I haven't had a yes" % rec["danger"])
        if not outings._escorts(mind, names):
            why.append("%s, so a grown-up has to be out there with me" % rec["danger"])
    return {"ok": not why, "why_not": why}


# ── doing it ─────────────────────────────────────────────────────────────────
EVENTS = ("start", "step", "near", "clear", "stuck", "still", "done", "stop")


def next_up(mind, names=()):
    """The job, when it could start (or carry on) now: {"id", "do": "start",
    "task", "step", "steps", ...}, or None."""
    from . import outings
    tend(mind)
    rec = current(mind)
    if rec is None or rec["state"] not in ("ready", "paused") or outings.out(mind) or outings._ready(mind, outings.current(mind)):
        return None
    if rec.get("tried_t") and (age_days(rec["tried_t"]) or 0) * 24.0 < 0.25 or not check(mind, rec, names)["ok"]:
        return None
    return _said(rec, "start", "I could do this now")


def _said(rec, do, why, say=None):
    left = rec["steps"][rec["at"]:]
    return {"id": rec["id"], "do": do, "why": why, "say": say, "task": rec["task"], "where": rec.get("where"),
            "step": left[0] if left else None, "steps": left, "done_steps": rec["at"], "state": rec["state"],
            "danger": rec.get("danger")}


def on(mind):
    """The job under way, or None."""
    return next((r for r in _live(mind) if r["state"] == "on"), None)


def report(mind, event="still", names=(), strangers=False, **said):
    """What the body reports, answered with what to do: "go on", "wait",
    "stop" (the tool, now), "come home" (put it down, and in), or "done"."""
    event = str(event or "still").strip().lower().replace("_", " ")
    if event not in EVENTS or getattr(mind, "readonly", False):
        return None
    rec = on(mind)
    names = [n for n in names or [] if isinstance(n, str)]
    if event == "start" and rec is None:
        rec = current(mind)
        if rec is None or rec["state"] not in ("ready", "paused"):
            return None if rec is None else _said(rec, "wait", check(mind, rec, names)["why_not"][0])
        c = check(mind, rec, names)
        if not c["ok"]:
            return _said(rec, "wait", c["why_not"][0], "I can't yet: %s." % "; ".join(c["why_not"]))
        rec.update(state="on", started_t=rec.get("started_t") or now_iso(), why=None, close_t=None, event_t=now_iso())
        _write(mind, rec)
        return _decide(mind, rec, names, strangers)   # a child may be standing right there
    if rec is None:
        return None
    before = repr(rec)
    if event != "still":
        rec["event_t"] = now_iso()
    if event == "near":
        rec["close_t"] = now_iso()
        rec["close"] = " ".join(str(said.get("who") or said.get("what") or "someone").split())[:40]
    elif event == "clear":
        rec["close_t"] = None
    elif event == "step":
        rec["at"] = min(len(rec["steps"]), rec["at"] + 1)
    elif event in ("stuck", "stop"):
        why = " ".join(str(said.get("why") or ("it's too much for me" if event == "stuck" else "I was stopped")).split())[:120].rstrip(".")
        _end(mind, rec, "failed" if event == "stuck" else "no", why)
        return _said(rec, "come home", why)
    if event == "done" or rec["at"] >= len(rec["steps"]):
        rec["at"] = len(rec["steps"])
        _done(mind, rec)
        return _said(rec, "done", "it's finished")
    got = _decide(mind, rec, names, strangers)
    if got["why"] == STOPPED:   # stop means stop: it carries on when it's asked again
        freedom.take_back(mind, _yes_name(rec))
        _end(mind, rec, "no", STOPPED)
        return got
    if got["do"] == "come home":
        rec.update(state="paused", why=got["why"], tried_t=now_iso())
        got["state"] = "paused"
    if repr(rec) != before:
        _write(mind, rec)
    return got


def _decide(mind, rec, names, strangers):
    from . import conduct, household, outings
    sharp = rec.get("danger")
    stop = "stop" if sharp else "wait"
    if conduct.hushed(mind):
        return _said(rec, "stop", STOPPED)
    child = next((n for n in names if household.is_child(mind, mind.people.resolve(n)) and (
        mind.people.resolve(n) is not None or n.lower() == (mind.people.primary_name or "").lower())), None)
    close = rec.get("close") if rec.get("close_t") and (age_days(rec["close_t"]) or 0) * 86400.0 < CLOSE_SECONDS else None
    close = close or child or _pet(mind)
    if close:
        return _said(rec, stop, "%s is close" % close, "I'll wait until there's more room." if not sharp else
                     "I've stopped. Please stay back.")
    if sharp and strangers:
        return _said(rec, stop, "someone I don't know is close", "I've stopped. Please stay back.")
    if sharp and (not outings._escorts(mind, names) or not _yes(mind, rec)):
        return _said(rec, stop, "%s, and no grown-up is out here with me" % sharp if _yes(mind, rec) else "I was told not to")
    if not freedom.yard(mind):
        return _said(rec, "come home", "I'm not allowed out there any more")
    c = check(mind, rec, names, staying=True)
    if not c["ok"]:
        return _said(rec, "come home", c["why_not"][0])
    return _said(rec, "go on", "nothing stands in the way")


def _pet(mind):
    """One of the pets, seen in the last minute."""
    from . import pets
    names = [p["name"] for p in pets.all_pets(mind)]
    if not names:
        return None
    for x in mind.live("experiences")[-12:]:
        if (age_days(x.get("t")) or 0) * 86400.0 < CLOSE_SECONDS and x.get("kind") == "saw":
            hit = next((n for n in names if re.search(r"\b%s\b" % re.escape(n), x.get("text", ""), re.I)), None)
            if hit:
                return hit
    return None


def _end(mind, rec, state, why=None):
    rec["state"], rec["end_t"], rec["why"] = state, now_iso(), why
    _write(mind, rec)
    if state != "done":
        _told(mind, rec, "failed" if state == "failed" else "declined", why)
        if state == "failed":
            _lived(mind, "I tried to %s, and couldn't: %s." % (rec["task"], why))


def _told(mind, rec, outcome, note=None):
    """What it came to, for the want or the promise it began as."""
    if not rec.get("want"):
        if outcome == "failed":
            try:
                from .lessons import from_outcome
                from_outcome(mind, {"id": rec["id"], "kind": "do", "target": rec.get("where"), "text": rec["text"]}, "failed", note)
            except Exception:
                pass
        return
    try:
        from .cognition import intend
        intend.acted(mind, rec["want"], outcome, note)
    except Exception:
        pass


def _lived(mind, text):
    try:
        from . import body, yard
        body.experience(mind, text, kind="did", where=yard.there(mind), source="self", intensity=0.5)
    except Exception:
        pass


def _done(mind, rec):
    if rec.get("kind") == "water":
        from . import garden
        garden.watered(mind, rec.get("plants") or [re.sub(r"^water\s+(?:the\s+|our\s+|my\s+)?", "", rec["task"])], "you")
    _end(mind, rec, "done")
    text = "I finished: %s." % rec["task"]
    if rec.get("want"):
        _told(mind, rec, "done", text)
    else:
        _lived(mind, text)
    try:
        from . import freetime
        freetime.write(mind, "worked outside", text, rec["id"])
    except Exception:
        pass


# ── its own idea, and what's owed ────────────────────────────────────────────
def can_water(mind, plant=None):
    """May it water things itself: where it may be, with a body that can?"""
    from . import abilities
    if freedom.yard(mind) is None or abilities.cannot_do(mind, "water the plants"):
        return False
    return plant is None or bool(plant.get("outdoors"))


def tend(mind):
    """What the garden wants, as a job of its own. Returns it, or None."""
    from . import garden, projects
    if getattr(mind, "readonly", False) or not can_water(mind):
        return None
    mine = next((r for r in _live(mind) if r.get("kind") == "water"), None)
    if mine:
        names = [x["name"] for x in garden.due(mind) if x["outdoors"]][:5]
        if mine.get("own") and mine["state"] == "ready" and names != mine.get("plants"):
            if not names:   # it rained, or someone else did it
                _end(mind, mine, "no", "it isn't needed now")
                return None
            task = "water the %s" % projects._list(names)
            mine.update(plants=names, task=task, steps=[task], text="I'd like to %s." % task)
            _write(mind, mine)
        return None
    late = next((r for r in reversed(mind.live("jobs")) if r.get("kind") == "water" and r.get("state") in ("failed", "no")), None)
    if late and (age_days(late.get("end_t")) or 0) * 24.0 < AGAIN_HOURS:
        return None
    names = [x["name"] for x in garden.due(mind) if x["outdoors"]][:5]
    return ask(mind, "water the %s" % projects._list(names), by="self", kind="water", plants=names) if names else None


def takes(mind, want):
    """Is this want an outside job? Then it becomes one, and isn't handed to
    the body as it is. Returns True if so."""
    if freedom.yard(mind) is None or want.get("urgent") or want.get("need"):
        return False
    if any(r.get("want") == want["id"] for r in _live(mind)):
        return True
    got = for_here(mind, want.get("text"))
    if not got or getattr(mind, "readonly", False):
        return False
    who = None
    if want.get("commitment"):
        c = next((r for r in mind.live("commitments") if r.get("id") == want["commitment"]), {})
        who = mind.people.display(c.get("who")) if c.get("who") or mind.people.primary_name else None
    return ask(mind, got["task"] , who=who, by="person" if who else "self", want=want["id"]) is not None


_LATER = re.compile(r"\b(?:(?:every|each)\s+\w+|tomorrow|tonight|later|next\s+\w+|at\s+\d|in\s+(?:an?|\d+|\w+)\s+(?:hours?|minutes?)|"
                    r"on\s+\w+day)\b", re.I)


def _asked(text, got):
    """Asking it to do the job, not talking about it."""
    from .outings import _asks_it
    return bool(_asks_it(text) or re.match(r"^\W*(?:please\s+|\w+,\s*(?:please\s+)?)?%s\b" % re.escape(
        got["task"].split()[0]), str(text or ""), re.I))


def heard(mind, text, who, present=None):
    """Someone from home asked for a job outside. Returns `status`, or None."""
    from .outings import may_decide
    got = for_here(mind, text)
    if not got or not may_decide(mind, who) or not _asked(text, got) or _LATER.search(str(text)):
        return None   # "tomorrow", "every Friday": a promise (commit.py), which comes back when it's time
    st = ask(mind, got["task"], who=who)
    if st and st["state"] == "asked":
        rec = next(r for r in _live(mind) if r["id"] == st["id"])
        rec["asked_t"] = now_iso()
        _write(mind, rec)
    return st


# ── saying so ────────────────────────────────────────────────────────────────
def words(mind, rec):
    return "You'd like me to %s. That takes a yes, because %s. May I, and will you stay out there with me the whole time?" % (
        rec["task"], rec["danger"])


def offer(mind, present, strangers=False, messages=None):
    """A yes it needs, or how a job went, for a grown-up from home: once."""
    from . import conduct, outings, quiet
    if strangers or conduct.hushed(mind) or quiet.now_quiet(mind) or getattr(mind, "readonly", False):
        return None
    who = next(iter(outings._escorts(mind, present)), None)
    if who is None:
        return None
    rec = next((r for r in _live(mind) if r["state"] == "asked" and not r.get("asked_t")), None)
    if rec:
        return outings.to_say(rec["id"], words(mind, rec), who, "job", messages)
    k = mind.people.resolve(who)
    for rec in reversed(mind.live("jobs")[-6:]):
        if rec.get("told_t") or rec.get("by") != "person" or rec.get("who") != k or \
                rec["state"] not in ("done", "failed") or (age_days(rec.get("end_t")) or 0) > 0.5:
            continue
        text = "I've finished: %s." % rec["task"] if rec["state"] == "done" else \
            "I couldn't %s: %s." % (rec["task"], rec.get("why") or "it was too much for me")
        return outings.to_say(rec["id"], text, who, "job", messages)
    return None


def asked(mind, rec_id):
    rec = next((r for r in mind.live("jobs") if r.get("id") == rec_id), None)
    if rec is None:
        return False
    rec["asked_t" if rec["state"] == "asked" else "told_t"] = now_iso()
    return _write(mind, rec)


def status(mind, rec=None, names=()):
    """{"id", "task", "state", "why_not", "ask", "step", "steps", ...} or None."""
    rec = rec or current(mind)
    if rec is None:
        return None
    s = {k: rec.get(k) for k in ("id", "task", "kind", "where", "state", "danger", "steps", "at", "why", "shown_by", "by")}
    if rec["state"] in OPEN:
        s["why_not"] = [] if rec["state"] == "on" else check(mind, rec, names)["why_not"]
        s["ask"] = words(mind, rec) if rec["state"] == "asked" else None
        s["step"] = rec["steps"][rec["at"]] if rec["at"] < len(rec["steps"]) else None
    return s


def lines(mind, incoming_text=None, who=None, company=None):
    """What a reply should know about a job outside, for the household."""
    from . import outings, permissions
    from .procedures import household_only
    text = str(incoming_text or "")
    got = for_here(mind, text) if text else None
    asks = got and _asked(text, got)
    if asks and not outings.may_decide(mind, mind.people.display(who) if who or mind.people.primary_name else None):
        return ["%s asked you to do a job outside. Kindly say a grown-up who lives here has to ask." % (
            "A child" if permissions.role(mind, who, company) == "child" else "Someone who doesn't live here")] \
            if freedom.yard(mind) else []
    if not household_only(mind, who, company):
        return []
    if asks and freedom.yard(mind) is None:
        # only a body that could go outside has a yard to be told about; the bins may be by the door
        if outings._energy(mind) is None or got["kind"] in ("bins", "parcel", "washing"):
            return []
        return ["Nobody has said where your yard ends, so you can't work out there yet. Say so: they can set it "
                "in your settings (allow-yard)."]
    out, now_ = [], on(mind)
    if now_:
        out.append("You're in the middle of a job outside: %s (step %d of %d)." % (now_["task"], now_["at"] + 1, len(now_["steps"])))
    rec = next((r for r in _live(mind) if got and freedom.key(r["task"]) == freedom.key(got["task"])), None)
    if rec and rec["state"] == "asked":
        out.append("Ask before you do it, with every fact: %s" % words(mind, rec))
    elif rec and rec["state"] in ("ready", "paused"):
        no = check(mind, rec, [mind.people.display(who)] if who or mind.people.primary_name else [])["why_not"]
        out.append("You said yes to a job outside: %s.%s" % (rec["task"], " It has to wait: %s. Say so plainly." % "; ".join(no)
                                                            if no else " You can start now."))
        if rec["state"] == "paused":
            out.append("It's %d of %d steps done; you'll carry on from there." % (rec["at"], len(rec["steps"])))
    elif text and re.search(r"\b(?:finish\w*|done|how\s+(?:is|are|did)|did\s+you)\b", text, re.I):
        for r in reversed(mind.live("jobs")[-4:]):
            if r["state"] in ("done", "failed", "paused") and (age_days(r.get("end_t") or r["t"]) or 0) < 1.5:
                out.append("Your last jobs outside: %s, %s." % (r["task"], {
                    "done": "finished", "failed": "you couldn't: %s" % r.get("why"),
                    "paused": "stopped for now: %s" % r.get("why")}[r["state"]]))
    return out[:4]
