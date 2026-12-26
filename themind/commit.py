"""Things it was asked to do (v1.20, FORMAT.md 0.17, `commitments.jsonl`).

"Remind me to call Mom at 6." "Can you water the plants tomorrow?" A mind
that only remembers these is friendly; one that does them is reliable. This
catches them from the person's own words, keeps them, and brings them back
at the right time:

- A **reminder** is offered to be said to the person it is for, when they
  are there, the way speaking first is offered (and with the same
  discretion: only in front of people who heard it asked, never in front of
  a stranger). Once said, it is kept as something it did for them.
- A **request to do something** becomes something it would like to do when
  the time comes ("I said I'd water the plants."), offered to whatever
  drives the body.
- One it could not keep in time is let go as missed, and it knows it missed
  it.

Mechanical: the words and the time are read without a model, on the
household's own clock (the host setting `timezone`, else the machine's).
"""
import re
from datetime import timedelta

from .envelope import (make_record, now, now_iso, parse_iso, local_now, to_local,
                       clock_words, norm_key)

REMIND_GRACE_HOURS = 2.0     # a reminder not said within this is missed
DO_GRACE_HOURS = 12.0        # a request not done within this is missed
DEDUPE_MINUTES = 10

_NUM = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "ten": 10,
        "fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40, "forty-five": 45}
_CLOCK = r"(?:\d{1,2}(?::\d{2})?(?:\s*(?:am|pm|a\.m\.|p\.m\.))?|noon|midnight)"
_WHEN = (r"(?:(?:at|by|around)\s+" + _CLOCK
         + r"|in\s+half\s+an\s+hour"
         + r"|in\s+(?:\d+|a|an|one|two|three|four|five|ten|fifteen|twenty|thirty|forty|forty-five)"
           r"\s+(?:minutes?|mins?|hours?|hrs?)"
         + r"|tomorrow(?:\s+(?:morning|afternoon|evening|night)|\s+(?:at|by|around)\s+" + _CLOCK + r")?"
         + r"|tonight|this\s+(?:morning|afternoon|evening))")
_REMIND = re.compile(
    r"\breminds?\s+me\s+(?:(?P<w1>" + _WHEN + r")\s+)?(?:to|that|about)\s+(?P<task>.+?)"
    r"(?:\s+(?P<w2>" + _WHEN + r"))?\s*(?:,?\s*please)?\s*[.!?]*$", re.I)
_DO = re.compile(
    r"\b(?:can|could|will|would)\s+you\s+(?:please\s+)?(?P<task>(?!remind\b).+?)\s+"
    r"(?P<w2>" + _WHEN + r")\s*(?:,?\s*please)?\s*[.!?]*$", re.I)
_PARTS = {"morning": 9, "afternoon": 14, "evening": 18, "night": 21}


def _clock(text):
    """'6', '6:30 pm', 'noon' -> (hour, minute, explicit am/pm?)."""
    t = text.strip().lower().replace(".", "")
    if t == "noon":
        return 12, 0, True
    if t == "midnight":
        return 0, 0, True
    m = re.match(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)?$", t)
    if not m:
        return None
    h, mi, half = int(m.group(1)), int(m.group(2) or 0), m.group(3)
    if h > 23 or mi > 59:
        return None
    if half:
        h = h % 12 + (12 if half == "pm" else 0)
    return h, mi, bool(half) or h >= 13


def when(text, ref):
    """The moment a spoken time means, on the household's clock, or None."""
    w = " ".join(text.lower().split())
    if w == "in half an hour":
        return ref + timedelta(minutes=30)
    m = re.match(r"in (\S+) (minutes?|mins?|hours?|hrs?)$", w)
    if m:
        n = int(m.group(1)) if m.group(1).isdigit() else _NUM.get(m.group(1))
        if not n:
            return None
        return ref + (timedelta(hours=n) if m.group(2).startswith("h") else timedelta(minutes=n))
    if w == "tonight":
        t = ref.replace(hour=20, minute=0, second=0, microsecond=0)
        return t if t > ref else None
    m = re.match(r"this (morning|afternoon|evening)$", w)
    if m:
        t = ref.replace(hour=_PARTS[m.group(1)], minute=0, second=0, microsecond=0)
        return t if t > ref else None
    m = re.match(r"tomorrow(?: (morning|afternoon|evening|night)| (?:at|by|around) (.+))?$", w)
    if m:
        day = (ref + timedelta(days=1)).replace(second=0, microsecond=0)
        if m.group(2):
            c = _clock(m.group(2))
            if not c:
                return None
            h, mi, sure = c
            if not sure and h < 7:
                h += 12   # "tomorrow at 6" is the evening, not the dawn
            return day.replace(hour=h, minute=mi)
        return day.replace(hour=_PARTS.get(m.group(1) or "morning", 9), minute=0)
    m = re.match(r"(?:at|by|around) (.+)$", w)
    if m:
        c = _clock(m.group(1))
        if not c:
            return None
        h, mi, sure = c
        base = ref.replace(second=0, microsecond=0)
        hours = [h] if sure or h == 0 or h >= 12 else [h, h + 12]
        for day in (0, 1):
            for hh in sorted(hours):
                t = (base + timedelta(days=day)).replace(hour=hh, minute=mi)
                if t > ref:
                    return t
    return None


# ── again and again (1.23): "every morning at 8", "every Friday" ────────────────
_DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
_REP = re.compile(
    r"\b(?:(?:every|each)\s+(?:single\s+)?(?P<unit>day|morning|afternoon|evening|night|weekday|"
    r"weekend|week|" + "|".join(_DAYS) + r")s?(?:\s+(?P<dpart>morning|afternoon|evening|night))?"
    r"|(?P<adv>daily|nightly|weekly)|on\s+(?P<on>" + "|".join(d + "s" for d in _DAYS) + r"))\b",
    re.I)
_AT = re.compile(r"\b(?:at|around|by)\s+(?P<clock>" + _CLOCK + r")", re.I)
_REMIND_ANY = re.compile(r"\breminds?\s+me\s+(?:to|that|about)\s+(?P<task>.+?)\s*[.!?]*$", re.I)
_DO_ANY = re.compile(r"\b(?:can|could|will|would)\s+you\s+(?:please\s+)?(?P<task>(?!remind\b).+?)"
                     r"\s*(?:,?\s*please)?\s*[.!?]*$", re.I)
_CANCEL = re.compile(
    r"\bstop\s+reminding\s+me\s+(?:to|about|that)\s+(?P<a>[^.!?]{2,80})"
    r"|\b(?:you\s+)?(?:don'?t|do\s+not)\s+(?:need\s+to\s+|have\s+to\s+)?remind\s+me\s+(?:to|about)\s+"
    r"(?P<b>[^.!?]{2,80}?)(?:\s+any\s*more)?\s*(?:[.!?]|$)"
    r"|\bno\s+more\s+reminders?\s+(?:to|about|for)\s+(?P<c>[^.!?]{2,80})"
    r"|\bcancel\s+(?:the\s+|my\s+)?(?P<d>[^.!?]{2,60}?)\s+reminder\b", re.I)


def _spec(m_rep, clock_text):
    """{"days": [0..6], "at": "HH:MM"} from 'every morning' and 'at 8'."""
    unit = (m_rep.group("unit") or "").lower()
    adv = (m_rep.group("adv") or "").lower()
    on = (m_rep.group("on") or "").lower().rstrip("s")
    part = unit if unit in ("morning", "afternoon", "evening", "night") else \
        (m_rep.group("dpart") or "").lower() or ("night" if adv == "nightly" else None)
    if unit in _DAYS or on:
        days = [_DAYS.index(unit or on)]
    elif unit == "weekday":
        days = [0, 1, 2, 3, 4]
    elif unit == "weekend":
        days = [5, 6]
    elif unit == "week" or adv == "weekly":
        days = None   # the day it was asked
    else:
        days = list(range(7))
    h, mi = _PARTS.get(part, 9), 0
    if clock_text:
        c = _clock(clock_text)
        if not c:
            return None
        h, mi, sure = c
        if not sure and h < 12 and (part in ("evening", "night") or
                                    (part == "afternoon" and h < 7) or (part is None and h <= 6)):
            h += 12   # "every evening at 7" is 7 pm; "every day at 6" is 6 pm
    return {"days": days, "at": "%02d:%02d" % (h, mi)}


def next_time(mind, spec, after=None):
    """The next time this comes round, after `after` (local), as UTC ISO."""
    after = after or local_now(mind)
    h, mi = (int(x) for x in spec["at"].split(":"))
    for d in range(0, 8):
        cand = (after + timedelta(days=d)).replace(hour=h, minute=mi, second=0, microsecond=0)
        if cand.weekday() in spec["days"] and cand > after:
            return cand.astimezone(now().tzinfo).strftime("%Y-%m-%dT%H:%M:%SZ")
    return None


def schedule_words(spec):
    """'every day at 8:00 am', 'every weekday at 7:00 am', 'every Friday at 6:00 pm'."""
    from datetime import datetime as _dt
    days = sorted(spec.get("days") or [])
    h, mi = (int(x) for x in spec["at"].split(":"))
    at = clock_words(_dt(2000, 1, 1, h, mi))
    if days == list(range(7)):
        when_ = "every day"
    elif days == [0, 1, 2, 3, 4]:
        when_ = "every weekday"
    elif days == [5, 6]:
        when_ = "every weekend day"
    else:
        names = [_DAYS[d].capitalize() for d in days]
        when_ = "every " + (" and ".join(names) if len(names) <= 2 else
                            ", ".join(names[:-1]) + " and " + names[-1])
    return "%s at %s" % (when_, at)


def parse_repeat(text, ref):
    """("remind" | "do", task, spec) for something asked again and again
    ("remind me to take my pills every morning at 8"), or None."""
    for sentence in re.split(r"(?<=[.!?])\s+", str(text or "")):
        m_rep = _REP.search(sentence)
        if not m_rep:
            continue
        m_at = _AT.search(sentence)
        rest = _REP.sub(" ", sentence)
        rest = _AT.sub(" ", rest) if m_at else rest
        rest = " ".join(rest.split())
        m = _REMIND_ANY.search(rest)
        kind = "remind"
        if not m:
            m, kind = _DO_ANY.search(rest), "do"
        if not m:
            m = re.match(r"^\W*(?:please\s+)?(?P<task>.+?)[.!]*$", rest, re.I)
            from .jobs import parse as outside   # "Take the bins out every Thursday evening." (1.31)
            job = outside(m.group("task")) if m else None
            if not job or not m.group("task").lower().startswith(job["task"].split()[0]):
                continue
        task = _clean(m.group("task"))
        spec = _spec(m_rep, m_at.group("clock") if m_at else None)
        if not task or not spec:
            continue
        if spec["days"] is None:
            spec["days"] = [ref.weekday()]
        return kind, task, spec
    return None


def cancel(mind, text, who=None):
    """'Stop reminding me to take my pills': let that one go. Returns the
    tasks let go."""
    from .people import owner
    from .retrieval import _words
    m = _CANCEL.search(str(text or ""))
    if not m:
        return []
    want = _words(next(g for g in m.groups() if g))
    if not want:
        return []
    gone = []
    for r in _live(mind):
        if owner(r) != (who or None):
            continue
        have = _words(r.get("task", ""))
        if all(any(w == h or (len(w) >= 4 and len(h) >= 4 and w[:4] == h[:4]) for h in have)
               for w in want):
            if mind.stores["commitments"].retire(r["id"], "cancelled"):
                gone.append(r.get("task"))
    return gone


def _advance(mind, rec_id, missed=False):
    """A repeating one comes round again: the next time, and nothing surfaced yet."""
    recs = mind.stores["commitments"].load()
    for x in recs:
        if x.get("id") == rec_id and isinstance(x.get("repeat"), dict):
            if missed:
                x["missed_t"] = x.get("due")
            x["due"] = next_time(mind, x["repeat"],
                                 local_now(mind) + timedelta(minutes=1)) or x["due"]
            x.pop("surfaced", None)
            mind.stores["commitments"].rewrite(recs)
            return True
    return False


def _clean(task):
    task = re.sub(r"\s*,?\s*please$", "", task.strip(), flags=re.I)
    task = re.sub(r"^please\s+", "", task, flags=re.I)
    return task.strip(" ,.;:!?")[:120]


def parse(text, ref):
    """("remind" | "do", task, due) from one person's words, or None."""
    for sentence in re.split(r"(?<=[.!?])\s+", str(text or "")):
        m = _REMIND.search(sentence)
        kind = "remind"
        if not m:
            m, kind = _DO.search(sentence), "do"
        if not m:
            continue
        spoken = (m.groupdict().get("w1") or m.group("w2") or "").strip()
        task = _clean(m.group("task"))
        due = when(spoken, ref) if spoken else None
        if task and due is not None:
            return kind, task, due
    return None


# ── keeping them ─────────────────────────────────────────────────────────────
def _live(mind):
    return [r for r in mind.live("commitments")]


def detect(mind, text, who=None, heard_by=None):
    """Catch a request in what someone said and keep it. Returns its id."""
    if cancel(mind, text, who):
        return None
    again = parse_repeat(text, local_now(mind))
    if again:
        kind, task, spec = again
        if kind == "do":
            from .abilities import cannot_do
            if cannot_do(mind, task):
                return None
        if not _allowed(mind, text, who):
            return None
        return promise(mind, task, next_time(mind, spec), who=who, kind=kind, quote=text,
                       heard_by=heard_by, repeat=spec)
    got = parse(text, local_now(mind))
    if not got:
        return None
    kind, task, due = got
    if not _allowed(mind, text, who):
        return None
    if kind == "do":
        from .abilities import cannot_do
        if cannot_do(mind, task):
            return None   # it can't, so it doesn't promise to (1.22)
    return promise(mind, task, due, who=who, kind=kind, quote=text, heard_by=heard_by)


def _allowed(mind, text, who):
    """Not something it won't do for them (who is asking matters, 1.23)."""
    try:
        from .permissions import check
        return check(mind, text, who) is None
    except Exception:
        return True


def promise(mind, task, due, who=None, kind="remind", quote=None, heard_by=None, repeat=None):
    """Keep a commitment: `due` is an aware datetime or an ISO timestamp.
    `repeat` ({"days": [0..6], "at": "HH:MM"}) makes it come round again."""
    from .people import owner
    task = _clean(str(task or ""))
    if not task or kind not in ("remind", "do"):
        return None
    if not isinstance(due, str):
        due = due.astimezone(now().tzinfo).strftime("%Y-%m-%dT%H:%M:%SZ")
    if parse_iso(due) is None:
        return None
    key = norm_key(task)
    for r in _live(mind):
        if owner(r) == (who or None) and norm_key(r.get("task", "")) == key and (
                (repeat and r.get("repeat") == repeat) or
                (not repeat and not r.get("repeat") and
                 abs((parse_iso(r.get("due")) - parse_iso(due)).total_seconds())
                 < DEDUPE_MINUTES * 60)):
            return r["id"]   # the same request again: one promise, not two
    fields = {"text": ("Remind them: " if kind == "remind" else "Do: ") + task, "task": task,
              "kind": kind, "due": due}
    if repeat:
        fields["repeat"] = {"days": sorted(set(int(d) for d in repeat["days"])),
                            "at": repeat["at"]}
    if who:
        fields["who"] = who
    if heard_by:
        fields["heard_by"] = list(heard_by)
    rec = make_record("cm", {"kind": "exchange", "quote": (quote or task)[:200], "ref": None},
                      salience=0.8, **fields)
    return rec["id"] if mind.stores["commitments"].append(rec) else None


def prune(mind):
    """What it could not keep in time is let go, as missed."""
    t = now()
    for r in _live(mind):
        due = parse_iso(r.get("due"))
        grace = REMIND_GRACE_HOURS if r.get("kind") == "remind" else DO_GRACE_HOURS
        if due and t > due + timedelta(hours=grace):
            if r.get("repeat"):
                _advance(mind, r["id"], missed=True)   # missed this time; it comes round again
            else:
                mind.stores["commitments"].retire(r["id"], "missed")


def due_reminders(mind, present, strangers=False):
    """Reminders that are due for someone in `present` (people keys), and may
    be said in front of everyone there: all the others heard it asked, and
    nobody unrecognized is listening."""
    from .people import owner
    prune(mind)
    if strangers:
        return []
    t = now_iso()
    out = []
    for r in _live(mind):
        if r.get("kind") != "remind" or (r.get("due") or "") > t:
            continue
        key = owner(r)
        if key not in present:
            continue
        others = [p for p in present if p != key]
        if all(o in (r.get("heard_by") or []) for o in others):
            out.append(r)
    return sorted(out, key=lambda r: r.get("due") or "")


def when_words(mind, iso):
    """'6:00 pm today', 'tomorrow at 9:00 am', 'Friday at 6:00 pm'."""
    dt = to_local(iso, mind)
    if dt is None:
        return ""
    today = local_now(mind).date()
    if dt.date() == today:
        day = "today"
    elif (dt.date() - today).days == 1:
        day = "tomorrow"
    elif (dt.date() - today).days == -1:
        day = "yesterday"
    else:
        day = dt.strftime("%A")
    return "%s at %s" % (day, clock_words(dt)) if day != "today" else "%s today" % clock_words(dt)


def offer(mind, rec, present_names=None, strangers=False, messages=None):
    """A due reminder, ready for the host's model to say in its persona."""
    from .inject import build_context
    who = rec.get("who")
    name = mind.people.display(who)
    msgs = [dict(m) for m in (messages or [])]
    try:
        ctx = build_context(mind, None, mind.budget_tokens, who=who,
                            company=mind.company(name if who else None, present_names, strangers))
    except Exception:
        ctx = ""
    cue = ("[IT'S TIME FOR SOMETHING THEY ASKED YOU TO REMIND THEM OF: \"%s\" (they asked for "
           "%s). Remind them now, naturally, in one short sentence, the way a friend would.]"
           % (rec.get("task", ""), when_words(mind, rec.get("due"))))
    extra = (ctx + "\n\n" + cue) if ctx else cue
    for m in msgs:
        if m.get("role") == "system" and isinstance(m.get("content"), str):
            m["content"] = m["content"] + "\n\n" + extra
            break
    else:
        msgs = [{"role": "system", "content": extra}] + msgs
    msgs.append({"role": "user", "content": "(It's time to remind them.)"})
    return {"id": rec["id"], "text": "Remind them: %s" % rec.get("task", ""), "kind": "reminder",
            "messages": msgs}


def delivered(mind, rec_id, text):
    """It said it: kept as something it did for them."""
    rec = next((r for r in _live(mind) if r.get("id") == rec_id), None)
    text = (text or "").strip()
    if rec is None or not text:
        return False
    fields = {"text": "I reminded them, as they asked: %s" % rec.get("task", ""), "kind": "kept"}
    if rec.get("who"):
        fields["who"] = rec["who"]
    said = make_record("sm", {"kind": "exchange", "quote": text[:200], "ref": rec_id},
                       salience=0.5, **fields)
    mind.stores["self_memory"].append(said)
    try:
        from . import effect   # do they do it? (1.26)
        who = rec.get("who") or None
        name = mind.people.display(who) if who or mind.people.primary_name else "them"
        effect.did(mind, "remind", who, "I reminded %s: %s" % (name, _theirs(rec.get("task", ""))),
                   about=rec.get("task"), ref=said["id"])
    except Exception:
        pass
    if rec.get("repeat"):
        return _advance(mind, rec_id)   # until next time
    return mind.stores["commitments"].retire(rec_id, "done")


def settle(mind, rec_id, outcome):
    """A request it surfaced as a want was done, declined or failed."""
    rec = next((r for r in _live(mind) if r.get("id") == rec_id), None)
    if rec is None:
        return False
    if rec.get("repeat"):
        return _advance(mind, rec_id, missed=outcome != "done")
    return mind.stores["commitments"].retire(rec_id, {"done": "done", "failed": "failed"}.get(
        outcome, "declined"))


_SWAP = [(r"\bmy\b", "their"), (r"\bme\b", "them"), (r"\bmine\b", "theirs"),
         (r"\bI\b", "they"), (r"\bmyself\b", "themselves")]


def _theirs(task):
    for a, b in _SWAP:
        task = re.sub(a, b, task)
    return task


def surface(mind):
    """A request whose time has come becomes something it would like to do."""
    t = now_iso()
    for r in _live(mind):
        if r.get("kind") != "do" or r.get("surfaced") or (r.get("due") or "") > t:
            continue
        from .cognition.intend import _expires
        rec = make_record("in", {"kind": "record", "ref": r["id"]}, salience=0.85,
                          text="I said I'd %s." % _theirs(r.get("task", "")), kind="do",
                          roots=[r["id"]], commitment=r["id"], expires=_expires("do"))
        if mind.stores["intentions"].append(rec):
            recs = mind.stores["commitments"].load()
            for x in recs:
                if x.get("id") == r["id"]:
                    x["surfaced"] = True
            mind.stores["commitments"].rewrite(recs)


def lines(mind, who=None, audible=None):
    """What it said it would do for `who`, for the context: pending, and
    missed lately."""
    from .people import of
    from .store import Jsonl
    from .envelope import age_days
    out = []
    for r in sorted(of(_live(mind), who), key=lambda r: r.get("due") or ""):
        if audible and not audible(r):
            continue
        verb = "remind them" if r.get("kind") == "remind" else "do"
        if r.get("repeat"):
            out.append('- %s %s: "%s" (next: %s)' % (verb, schedule_words(r["repeat"]),
                                                    r.get("task", ""),
                                                    when_words(mind, r.get("due"))))
            if r.get("missed_t") and age_days(r["missed_t"]) * 24.0 <= 12.0:
                out.append('- (missed) you didn\'t get to "%s" %s' % (
                    r.get("task", ""), when_words(mind, r["missed_t"])))
            continue
        out.append('- %s: "%s", %s' % (verb, r.get("task", ""), when_words(mind, r.get("due"))))
    try:
        store = mind.stores["commitments"]
        arch = Jsonl(store.archive_path, validate=False).load() if store.archive_path else []
    except Exception:
        arch = []
    for r in of([a for a in arch if a.get("retired") == "missed"], who)[-2:]:
        if age_days(r.get("archived_t")) * 24.0 > 12.0 or (audible and not audible(r)):
            continue
        out.append('- (missed) you didn\'t get to "%s" by %s' % (r.get("task", ""),
                                                                 when_words(mind, r.get("due"))))
    return out[:5]
