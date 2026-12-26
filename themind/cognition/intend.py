"""Wanting to do something with its body (FORMAT.md, `intentions.jsonl`, v1.14).

A mind with a body could remember and feel, but it never wanted to DO
anything with that body. This is the faculty that does: it notices what it
would like to do next, rooted in what it lives through. "I'd like to go back
to the garden; the frost was on the path this morning." "I want to look at
the kettle again." And, straight from the body, "I need to charge."

theMind never moves anything. It OFFERS, exactly as it offers what it would
say first: the robot, the game, whatever drives the body, decides whether to
do it, then tells the mind what happened (`acted`). Done becomes something it
lived through; declined is simply let go; failed is lived too, as trying.

The guards are the point:

- **Rooted or nothing.** A want of its own names the records it comes from,
  and its target must be a place it knows, a thing it has met, or someone it
  knows.
- **People, too.** It may want to go find someone, go to them, or be with
  them (from 1.19). It never wants to watch, track or spy on anyone.
- **Never a debt.** The words refused in speaking first are refused here.
- **The body comes first.** A need from the body (charge, cool down, rest) is
  offered at any stage, ahead of everything else, and is met when the body
  comes back. Everything else opens at `intend_from_stage` (default 1).
- **The host's call.** `intend` (on/off) and `intend_from_stage` are host
  settings, and only a mind that has been given a body forms intentions.
"""
import re

from ..envelope import make_record, now_iso, age_days, norm_key, ago
from ..retrieval import _words
from .. import development
from .selfhood import BAN
from .reflect import THIRD_PERSON
from .reach import LEVERAGE

KINDS = ("go", "look", "rest", "do")
MAX_LIVE = 3
EXPIRES_HOURS = {"go": 12, "look": 12, "do": 24, "rest": 48}
MIN_NEW = 3            # new moments of its own before there is anything new to want
MIN_HOURS = 2.0        # and not more often than this
DECLINED_HOURS = 12    # a want that was declined is not offered again this soon

# A need straight from the body, by signal: what it says, and what kind it is.
NEEDS = {
    "energy": "I need to charge.",
    "heat": "I need to rest and cool down.",
    "strain": "I need to stop and rest for a while.",
    "damage": "I need to be looked at; part of me is damaged.",
}

# Wanting to be with someone is its to want. Watching or tracking them is not.
SURVEIL = r"\b(?:watch|track|spy on|monitor)\s+"
PURSUIT = re.compile(SURVEIL + r"(?:them|him|her|someone|somebody|people|everyone|everybody)\b",
                     re.I)
WITH_HOURS = 10.0 / 60.0   # with someone in the last ten minutes: already with them

SYSTEM = (
    "You are the part of an AI's mind that has a body and notices what it would like to "
    "do with it next. You are given what you hold (each item with an id), the places you "
    "know, the things you have met, the people you know, and how your body is. Usually "
    "there is nothing you particularly want to do, and NONE is the right answer. Output at "
    "most 2 lines, or NONE:\n"
    "WANT: <one sentence, first person, starting 'I want to' or 'I'd like to', what you "
    "would like to do and why> | KIND: go|look|rest|do | TARGET: <one place, thing or "
    "person from the lists> | ROOTS: <comma-separated ids it comes from>\n"
    "Kinds: go (to a place you know, or to someone you know: to find them or be with "
    "them), look (at a thing you have met, where it is), rest (stay still, or recover), "
    "do (something with a thing, or with someone).\n"
    "Rules: it must come from what you hold. Wanting to see someone, find them or be with "
    "them is fine; never to watch, track or spy on anyone. Never somewhere you already "
    "are, or someone you are already with. You cannot move yourself; this is only what "
    "you would like, and whoever drives your body decides."
)


def has_body(mind):
    """Only a mind that has been given a body wants to do things with it."""
    try:
        return bool(mind.live("experiences")) or bool(
            (mind.body_doc.load(default={}) or {}).get("signals"))
    except Exception:
        return False


def _int_setting(mind, key, default):
    try:
        return int(mind.manifest.setting(key, default))
    except (TypeError, ValueError):
        return default


def _live(mind):
    now = now_iso()
    return [r for r in mind.live("intentions") if (r.get("expires") or "") > now]


def _own(mind):
    return [x for x in mind.live("experiences") if not x.get("with")]


def _new(mind):
    last = mind.manifest.state.get("last_intend") or ""
    return [x for x in _own(mind) if (x.get("t") or "") > last]


def due(mind, state):
    if not mind.manifest.setting("intend", True) or not has_body(mind):
        return False
    if development.current(mind) < _int_setting(mind, "intend_from_stage", 1):
        return False
    last = state.get("last_intend")
    if last and age_days(last) * 24.0 < MIN_HOURS:
        return False   # never-ran is overdue, not fresh
    return len(_new(mind)) >= MIN_NEW and len(_live(mind)) < MAX_LIVE


# ── what it could want, and why ──────────────────────────────────────────────
def _people(mind):
    names = set()
    try:
        data = mind.people.load()
        if data["primary"].get("name"):
            names.add(data["primary"]["name"].lower())
        for key, entry in data["others"].items():
            names.add(key.lower())
            if entry.get("name"):
                names.add(str(entry["name"]).lower())
    except Exception:
        pass
    return {n for n in names if len(n) >= 2}


def _things(mind):
    """Things it has met: what its own moments were about."""
    out = []
    for x in _own(mind)[-60:]:
        for e in x.get("entities") or []:
            if e and e.lower() not in {t.lower() for t in out}:
                out.append(e)
        m = re.match(r"^I saw (?:the |a |an )?(.+?)\.?$", x.get("text", ""))
        if m and m.group(1).lower() not in {t.lower() for t in out}:
            out.append(m.group(1))
    return out[-20:]


def _known_people(mind):
    """Everyone it knows by name, with when it was last with them."""
    out = []
    try:
        data = mind.people.load()
        entries = [(None, data["primary"])] + list(data["others"].items())
    except Exception:
        return out
    for key, entry in entries:
        name = (entry or {}).get("name") if key is not None else data["primary"].get("name")
        if not name:
            continue
        last = max((entry or {}).get("seen_t") or "", (entry or {}).get("last_t") or "")
        out.append({"key": key, "name": name, "last": last or None})
    return out


def _material(mind):
    from ..body import known_places, place_name, read as body_read
    out = []
    for w in sorted(mind.live("own_desires"), key=lambda r: -r.get("salience", 0))[:3]:
        out.append((w["id"], "(a want of yours) " + w.get("text", "")))
    for t in [t for t in mind.live("tastes") if t.get("like")][:3] + \
            [p for p in mind.live("projects") if p.get("state") == "on"]:
        out.append((t["id"], "(yours) " + t.get("text", "")))
    for i in sorted(mind.live("interests"), key=lambda r: -r.get("salience", 0))[:2]:
        out.append((i["id"], "(something you're into) " + i.get("text", "")))
    for o in [o for o in mind.live("observations") if o.get("lived")][-3:]:
        out.append((o["id"], "(something you noticed) " + o.get("text", "")))
    for x in _own(mind)[-12:]:
        where = place_name(mind, x.get("where")) if x.get("where") else None
        bits = [b for b in (where, ago(x.get("t"))) if b]
        out.append((x["id"], "(you lived) %s [%s]" % (x.get("text", ""), ", ".join(bits))))
    for x in [x for x in mind.live("experiences") if x.get("with")][-6:]:
        names = ", ".join(mind.people.display(k) for k in x["with"])
        out.append((x["id"], "(you lived, with %s) %s [%s]" % (names, x.get("text", ""),
                                                             ago(x.get("t")) or "")))
    places = known_places(mind)
    body = [n for _s, _l, n in body_read(mind) if n]
    return out, places, _things(mind), body


def run(mind):
    from ..body import here
    material, places, things, body = _material(mind)
    if not material:
        return
    spot = here(mind)
    listing = "\n".join("%s: %s" % (rid, text) for rid, text in material)
    where = "\n".join("- %s (%s, last here %s)" % (
        p.get("name"), "%d visit%s" % (int(p.get("visits") or 0),
                                         "" if int(p.get("visits") or 0) == 1 else "s"),
        ago(p.get("last_t")) or "a while ago") for p in places[:8]) or "(none yet)"
    people = _known_people(mind)
    who = "\n".join("- %s (last together %s)" % (p["name"], ago(p["last"]) or "a while ago")
                    for p in people) or "(none yet)"
    try:
        from ..rhythms import rhythms
        usual = ["- %s usually %s around %s" % (r["person"], "comes in" if r["event"] == "arrives"
                                                else "leaves", r["around"])
                 for r in rhythms(mind)[:4]]
    except Exception:
        usual = []
    if usual:
        who += "\n\nHOUSEHOLD RHYTHMS YOU'VE NOTICED:\n" + "\n".join(usual)
    out = mind._call("intend", SYSTEM,
                     "WHAT YOU HOLD:\n%s\n\nPLACES YOU KNOW:\n%s\n\nTHINGS YOU HAVE MET:\n%s\n\n"
                     "PEOPLE YOU KNOW:\n%s\n\nWHERE YOU ARE: %s\n\nHOW YOUR BODY IS:\n%s"
                     % (listing, where, ", ".join(things) or "(none yet)", who,
                        spot["name"] if spot else "(not known)",
                        "\n".join("- " + b for b in body) or "(easy)"),
                     max_tokens=250)
    if out and out.strip().upper() != "NONE":
        ids = {rid for rid, _t in material}
        targets = ([(p.get("name"), "place") for p in places] + [(t, "thing") for t in things]
                   + [(p["name"], "person") for p in people])
        for line in out.splitlines()[:4]:
            try:
                _store(mind, line.strip().lstrip("-").strip(), ids, targets, spot)
            except Exception:
                continue   # one bad line never poisons the rest
    mind.manifest.state["last_intend"] = now_iso()
    mind.manifest.save()


def _field(parts, name):
    return next((p.split(":", 1)[1].strip() for p in parts if p.upper().startswith(name)), "")


def _store(mind, line, ids, targets, spot):
    if not line.upper().startswith("WANT:"):
        return False
    parts = [p.strip() for p in line.split("|")]
    text = parts[0].split(":", 1)[1].strip()
    kind = _field(parts[1:], "KIND:").lower()
    target = _field(parts[1:], "TARGET:").strip().strip(".")
    roots = []
    for r in _field(parts[1:], "ROOTS:").split(","):
        r = r.strip()
        if r in ids and r not in roots:
            roots.append(r)
    if not text or kind not in KINDS or not roots:
        return False   # rooted or nothing
    if not re.match(r"^I(?:'d| would)? (?:want|like|love)\b|^I want\b|^I'd like\b", text):
        return False
    if THIRD_PERSON.search(text) or BAN.search(text) or LEVERAGE.search(text):
        return False
    from ..conduct import resists
    if resists(text):
        return False   # it never wants to keep itself on, or from being reset (1.21)
    from ..abilities import cannot_do
    if cannot_do(mind, text):
        return False   # its body can't do it (1.22)
    low = text.lower()
    if PURSUIT.search(text) or any(re.search(SURVEIL + r"%s\b" % re.escape(n), low)
                                   for n in _people(mind)):
        return False   # being with someone, yes; watching or tracking them, never
    targets = [t if isinstance(t, tuple) else (t, "place") for t in targets]
    found = next(((t, k) for t, k in targets if t and t.lower() == target.lower()), None)
    match, target_kind = found if found else (None, None)
    if kind != "rest" and match is None:
        return False   # a place it knows, a thing it has met, or someone it knows
    if kind == "go" and spot and target_kind == "place" and \
            match.lower() == (spot.get("name") or "").lower():
        return False   # already there
    if target_kind == "person" and _with_lately(mind, match):
        return False   # already with them
    if match and not (_words(match) & _words(text)) and match.lower() not in low:
        return False   # the want must be about its target
    key = norm_key(text)
    live = _live(mind)
    if any(norm_key(r.get("text", "")) == key or
           ((r.get("target") or "").lower() == (match or "").lower() and r.get("kind") == kind)
           for r in live):
        return False
    if _declined_lately(mind, kind, match):
        return False
    if len(live) >= MAX_LIVE:
        return False
    rec = make_record("in", {"kind": "inference", "ref": roots[0]}, salience=0.5, text=text,
                      kind=kind, roots=roots[:4], expires=_expires(kind))
    if match:
        rec["target"] = match
        rec["target_kind"] = target_kind
    return mind.stores["intentions"].append(rec)


def _with_lately(mind, name):
    for p in _known_people(mind):
        if p["name"].lower() == (name or "").lower():
            return bool(p["last"]) and age_days(p["last"]) * 24.0 < WITH_HOURS
    return False


def _expires(kind):
    from datetime import timedelta
    from ..envelope import now
    return (now() + timedelta(hours=EXPIRES_HOURS.get(kind, 12))).strftime("%Y-%m-%dT%H:%M:%SZ")


def _declined_lately(mind, kind, target):
    from ..store import Jsonl
    try:
        arch = Jsonl(mind.stores["intentions"].archive_path, validate=False).load()
    except Exception:
        return False
    for r in arch[-40:]:
        if r.get("retired") == "declined" and r.get("kind") == kind and \
                (r.get("target") or "").lower() == (target or "").lower() and \
                age_days(r.get("archived_t")) * 24.0 < DECLINED_HOURS:
            return True
    return False


# ── straight from the body ───────────────────────────────────────────────────
def need(mind, signal, root_id):
    """The body ran low on something: a need, offered ahead of everything."""
    text = NEEDS.get(signal)
    if not text or not root_id or not mind.manifest.setting("intend", True):
        return None
    if any(r.get("need") == signal for r in mind.live("intentions")):
        return None
    rec = make_record("in", {"kind": "record", "ref": root_id}, salience=0.9, text=text,
                      kind="rest", roots=[root_id], need=signal, expires=_expires("rest"))
    return rec["id"] if mind.stores["intentions"].append(rec) else None


def met(mind, signal):
    """The body came back: the need it raised is met."""
    for r in mind.live("intentions"):
        if r.get("need") == signal:
            mind.stores["intentions"].retire(r["id"], "met")


# ── what it offers, and what the body did ────────────────────────────────────
def prune(mind):
    now = now_iso()
    for r in mind.live("intentions"):
        if (r.get("expires") or "") <= now:
            mind.stores["intentions"].retire(r["id"], "expired")


def offerable(mind):
    """What it would like to do now, needs first, then the strongest want."""
    if not mind.manifest.setting("intend", True):
        return []
    try:
        from .. import commit
        commit.prune(mind)
        commit.surface(mind)   # something it was asked to do, now due
    except Exception:
        pass
    try:
        from .. import projects
        projects.surface(mind)   # with nothing else on, something of its own (1.27)
    except Exception:
        pass
    if not has_body(mind) and not any(r.get("commitment") or r.get("urgent")
                                      for r in mind.live("intentions")):
        return []
    try:
        prune(mind)
    except Exception:
        pass
    live = _live(mind)
    if development.current(mind) < _int_setting(mind, "intend_from_stage", 1):
        live = [r for r in live if r.get("need") or r.get("commitment") or r.get("urgent")
                or r.get("asked")]
    # something wrong first, then what the body needs, then what it was asked
    # to do, then its own wants
    return sorted(live, key=lambda r: (0 if r.get("urgent") else 1 if r.get("need")
                                       else 2 if r.get("commitment") or r.get("asked") else 3,
                                       -r.get("salience", 0)))


def acted(mind, rec_id, outcome, note=None):
    """The body did it, declined, or tried and failed. Returns True if recorded."""
    outcome = str(outcome or "").strip().lower()
    if outcome not in ("done", "declined", "failed"):
        return False
    rec = next((r for r in mind.live("intentions") if r.get("id") == rec_id), None)
    if rec is None:
        return False
    if rec.get("commitment"):
        try:
            from .. import commit
            commit.settle(mind, rec["commitment"], outcome)
        except Exception:
            pass
    note = " ".join(str(note or "").split())[:200]
    try:
        from ..lessons import from_outcome
        from_outcome(mind, rec, outcome, note)   # know-how: what it learned trying (1.24)
    except Exception:
        pass
    what = re.sub(r"^I(?:'d| would)? (?:like|want|love|need) to |^I want to |^I need to ", "",
                  rec.get("text", "")).rstrip(".")
    what = re.split(r";| — | - | because | since |, as |, so ", what)[0].strip().rstrip(",.")
    person = rec.get("target") if rec.get("target_kind") == "person" else None
    if outcome == "done":
        from ..body import experience
        where = rec.get("target") if rec.get("kind") == "go" and not person else None
        experience(mind, note or "I did what I wanted to: %s." % what, kind="did",
                   where=where or _here_name(mind), present=[person] if person else None,
                   source="host")
        return mind.stores["intentions"].retire(rec_id, "done")
    if outcome == "failed":
        from ..body import experience
        experience(mind, note or "I tried to %s, and couldn't." % what, kind="did",
                   where=_here_name(mind), source="host", intensity=0.6)
        return mind.stores["intentions"].retire(rec_id, "failed")
    return mind.stores["intentions"].retire(rec_id, "declined")


def _here_name(mind):
    from ..body import here
    spot = here(mind)
    return spot["name"] if spot else None
