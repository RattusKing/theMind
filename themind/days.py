"""A day, slept on: what mattered, how it went, and what to do better (v1.24, FORMAT.md 0.21).

People don't just live through days; they sleep on them. Once a day this
looks back at the day it lived (when the household goes to sleep in its
quiet hours, or else the first time it is woken or spoken to after the day
is over), and does three things, all of them mechanical:

- **Sorts the day.** What mattered (someone upset, something a child asked
  for that wasn't safe, being touched, something that went wrong) is
  strengthened; what didn't (something glimpsed once, alone) fades, so it
  is what goes first when old moments are let go. With a model, the night
  also puts its thinking first on consolidating and noticing (cognition).
- **Reviews it.** What went well (reminders kept, things it was asked to
  do, checking on someone), what it got wrong (a reminder missed, being
  corrected, something it couldn't do), and one thing to do differently
  tomorrow. Counts and its own wants only: never who said what, so the
  review can be told to anyone.
- **Knows what it's good at.** Over the last month: how many reminders it
  kept, and how often each thing it tried worked. Asked to do something it
  has struggled with, the reply is told to say it isn't sure.

Kept in `days.jsonl`, one record a day; the moments are referenced, not
copied, so forgetting one leaves the day without it.
"""
from datetime import timedelta

from .envelope import make_record, now_iso, local_now, to_local, age_days

SKILL_DAYS = 30.0


def _date(mind, iso):
    dt = to_local(iso, mind)
    return dt.date() if dt else None


def reviewed(mind, day):
    return any(r.get("date") == day.isoformat() for r in mind.live("days"))


def candidate(mind):
    """The day to sleep on now: today, if the household is asleep in its
    quiet hours; else yesterday."""
    from . import quiet
    today = local_now(mind).date()
    try:
        if quiet.asleep(mind):
            return today
    except Exception:
        pass
    return today - timedelta(days=1)


def _on(mind, recs, day, field="t"):
    return [r for r in recs if _date(mind, r.get(field) or r.get("t")) == day]


def _archived(mind, name):
    from .privacy import _everything
    return [r for r in _everything(mind, name) if r.get("retired")]


# ── sorting the day ──────────────────────────────────────────────────────────
def _mattered(x):
    from .feelings import DISTRESS
    a = x.get("affect")
    return bool((isinstance(a, dict) and a.get("label") in DISTRESS) or x.get("flag")
                or x.get("kind") == "touched"
                or (x.get("kind") == "did" and x.get("intensity", 0) >= 0.6))


def _trivial(x):
    return (not x.get("with") and x.get("kind") in ("saw", "heard")
            and int(x.get("times") or 1) == 1 and not x.get("affect") and not x.get("flag"))


def _sort(mind, day):
    recs = mind.stores["experiences"].load()
    strong, faded, moments = 0, 0, []
    for r in recs:
        if r.get("superseded_by") or _date(mind, r.get("t")) != day:
            continue
        s = float(r.get("salience") or 0.5)
        if _mattered(r):
            r["salience"] = round(min(1.0, s + 0.15), 4)
            strong += 1
            moments.append(r["id"])
        elif _trivial(r):
            r["salience"] = round(max(0.05, s - 0.1), 4)
            faded += 1
    if strong or faded:
        mind.stores["experiences"].rewrite(recs)
    return strong, faded, moments


# ── reviewing it ─────────────────────────────────────────────────────────────
def _counts(mind, day):
    from .lessons import _about
    c = {"kept": 0, "missed": 0, "asked_done": 0, "asked_failed": 0, "own_done": 0,
         "own_failed": [], "corrected": 0, "checked_on": 0, "urgent": 0, "asked": 0}
    c["kept"] = len([r for r in _on(mind, mind.live("self_memory"), day)
                     if r.get("kind") == "kept"])
    for r in _archived(mind, "commitments"):
        if r.get("retired") == "missed" and _date(mind, r.get("archived_t")) == day:
            c["missed"] += 1
    for r in mind.live("commitments"):
        if r.get("missed_t") and _date(mind, r.get("missed_t")) == day:
            c["missed"] += 1
    for r in _archived(mind, "intentions"):
        if _date(mind, r.get("archived_t")) != day:
            continue
        why = r.get("retired")
        if r.get("commitment"):
            if why == "done":
                c["asked_done"] += 1
            elif why == "failed":
                c["asked_failed"] += 1
        elif r.get("urgent"):
            continue
        elif why == "done":
            c["own_done"] += 1
        elif why == "failed":
            c["own_failed"].append(_about(r))
    for r in mind.live("lessons"):
        if r.get("kind") == "correction" and day in (_date(mind, r.get("t")),
                                                     _date(mind, r.get("last_t"))):
            c["corrected"] += 1
    from .privacy import _everything
    c["urgent"] = len([r for r in _everything(mind, "intentions")
                       if r.get("urgent") and _date(mind, r.get("t")) == day])
    for x in _on(mind, mind.live("experiences"), day):
        if x.get("kind") == "did" and str(x.get("text", "")).startswith("I checked on "):
            c["checked_on"] += 1
        if x.get("kind") == "did" and str(x.get("text", "")).startswith("I asked "):
            c["asked"] += 1
    try:
        from .effect import helped_on
        c["helped"] = helped_on(mind, day)   # what something good came of (1.26)
    except Exception:
        c["helped"] = 0
    return c


def _n(k, one, many=None):
    return "%d %s" % (k, one if k == 1 else (many or one + "s"))


def review_of(c):
    """{"well": [...], "wrong": [...], "tomorrow": str or None} from a day's counts."""
    well, wrong = [], []
    if c["kept"]:
        well.append("kept %s" % _n(c["kept"], "reminder"))
    if c["asked_done"]:
        well.append("did %s I was asked to" % _n(c["asked_done"], "thing"))
    if c["checked_on"]:
        well.append("checked on someone who seemed low")
    if c["own_done"]:
        well.append("did %s I wanted to" % _n(c["own_done"], "thing"))
    if c["asked"]:
        well.append("asked about %s I didn't know" % _n(c["asked"], "thing"))
    if c.get("helped"):
        well.append("did %s that seemed to help" % _n(c["helped"], "thing"))
    if c["missed"]:
        wrong.append("missed %s" % _n(c["missed"], "reminder"))
    if c["corrected"]:
        wrong.append("got %s wrong (I was corrected)" % _n(c["corrected"], "thing"))
    if c["asked_failed"]:
        wrong.append("couldn't do %s I was asked to" % _n(c["asked_failed"], "thing"))
    seen = []
    for about in c["own_failed"]:
        if about not in seen:
            seen.append(about)
            wrong.append("couldn't %s%s" % (about, " (%d times)" % c["own_failed"].count(about)
                                            if c["own_failed"].count(about) > 1 else ""))
    tomorrow = None
    if c["missed"]:
        tomorrow = "say reminders the moment they're due, even in a busy moment"
    elif c["corrected"]:
        tomorrow = "check before I assume; ask when I'm not sure"
    elif c["asked_failed"]:
        tomorrow = "ask for help sooner with what I'm asked to do"
    elif seen:
        tomorrow = "try to %s another way, or ask for help" % seen[0]
    return {"well": well, "wrong": wrong, "tomorrow": tomorrow}


def sleep(mind, force_day=None):
    """Sleep on the day, if it is due: sort it, review it, keep it. Returns
    the day's record, or None (not due, or nothing lived)."""
    if getattr(mind, "readonly", False):
        return None
    day = force_day or candidate(mind)
    st = mind.manifest.state
    if not force_day and st.get("sleep_checked") == day.isoformat():
        return None   # already looked at this day: called often, it costs nothing
    if reviewed(mind, day):
        return None
    lived = _on(mind, mind.live("experiences"), day)
    c = _counts(mind, day)
    if not lived and not any(v for v in c.values()):
        st["sleep_checked"] = day.isoformat()   # a day it didn't live: nothing to sleep on
        mind.manifest.save()
        _become(mind, day, _flat(c))   # but a day only talked through makes it someone too (1.27)
        return None
    strong, faded, moments = _sort(mind, day)
    review = review_of(c)
    with_ = []
    for x in lived:
        for k in x.get("with") or []:
            if k not in with_:
                with_.append(k)
    rec = make_record("dy", {"kind": "record", "ref": "day:%s" % day.isoformat()},
                      salience=0.6, date=day.isoformat(), text="I slept on %s." % _day_words(day),
                      review=review, counts=_flat(c),
                      sorted={"strengthened": strong, "faded": faded}, moments=moments[:20],
                      with_people=with_[:12], own=True)
    if not mind.stores["days"].append(rec):
        return None
    mind.manifest.state["slept_t"] = now_iso()
    mind.manifest.state["sleep_checked"] = day.isoformat()
    mind.manifest.save()
    try:
        from .cognition import wander
        wander.drift(mind, "dream")   # sleeping on it, it dreams (1.26)
    except Exception:
        pass
    _become(mind, day, rec["counts"])
    return rec


def _flat(c):
    return {k: (len(v) if isinstance(v, list) else v) for k, v in c.items()}


def _become(mind, day, counts):
    """What the day makes of it (1.27): what it keeps doing, what it could
    have done, what it has come to like, what it takes up, how it leans.
    Each on its own: one failing leaves the rest."""
    from . import heart, hindsight, nature, practice, projects, tastes, values
    for part in (lambda: values.notice(mind, day), lambda: hindsight.look_back(mind, day, counts),
                 lambda: tastes.settle(mind), lambda: projects.tend(mind),
                 lambda: nature.shape(mind, day, counts), lambda: heart.shape(mind, day),
                 lambda: practice.night(mind)):   # and what it can learn from it (1.29)
        try:
            part()
        except Exception:
            continue


def _day_words(day):
    return "%s %d %s" % (day.strftime("%A"), day.day, day.strftime("%B"))


# ── reading it ───────────────────────────────────────────────────────────────
def latest(mind):
    recs = sorted(mind.live("days"), key=lambda r: r.get("date") or "")
    return recs[-1] if recs else None


def recent(mind, n=7):
    return sorted(mind.live("days"), key=lambda r: r.get("date") or "", reverse=True)[:n]


def today_meant(mind):
    """The one thing to do differently today, from the last review (if it
    was of yesterday, or of today's earlier sleep)."""
    r = latest(mind)
    if not r or not (r.get("review") or {}).get("tomorrow"):
        return None
    today = local_now(mind).date()
    try:
        from datetime import date as _d
        d = _d.fromisoformat(r["date"])
    except Exception:
        return None
    return r["review"]["tomorrow"] if (today - d).days in (0, 1) else None


def skills(mind, days=SKILL_DAYS):
    """{"good": [...], "struggles": [...], "counts": {...}} over the last month."""
    from .lessons import outcome_counts
    good, bad = [], []
    kept = len([r for r in mind.live("self_memory") if r.get("kind") == "kept"
                and age_days(r.get("t")) <= days])
    missed = len([r for r in _archived(mind, "commitments") if r.get("retired") == "missed"
                  and age_days(r.get("archived_t")) <= days])
    missed += len([r for r in mind.live("commitments") if r.get("missed_t")
                   and age_days(r.get("missed_t")) <= days])
    if kept + missed >= 3:
        line = "reminders: kept %d of %d" % (kept, kept + missed)
        (good if kept / float(kept + missed) >= 0.8 else bad if kept / float(kept + missed)
         <= 0.5 else []).append(line)
    counts = outcome_counts(mind, days)
    for about, n in sorted(counts.items()):
        total = n["done"] + n["failed"]
        if total >= 2 and n["failed"] >= 2 and n["done"] / float(total) <= 0.5:
            bad.append("%s: worked %d of %d times" % (about, n["done"], total))
        elif total >= 3 and n["done"] / float(total) >= 0.8:
            good.append("%s: worked %d of %d times" % (about, n["done"], total))
    return {"good": good, "struggles": bad, "counts": counts}


_ASKED_HOW = None


def asked_how(text):
    """Are they asking how it's been doing, or what it has learned?"""
    import re
    global _ASKED_HOW
    if _ASKED_HOW is None:
        _ASKED_HOW = re.compile(
            r"\bhow\s+(?:are\s+you\s+doing|have\s+you\s+been(?:\s+doing)?|was\s+(?:your\s+day|"
            r"yesterday|today)|did\s+(?:you|it|yesterday|today)\s+(?:go|do)|did\s+you\s+do|"
            r"are\s+you\s+getting\s+on)\b|\bwhat\s+(?:have|did)\s+you\s+learn(?:ed|t)?\b"
            r"|\bwhat\s+are\s+you\s+good\s+at\b|\bwhat\s+do\s+you\s+struggle\s+with\b"
            r"|\bhow\s+are\s+you\s+getting\s+better\b", re.I)
    return bool(_ASKED_HOW.search(str(text or "")))


def unsure(mind, text):
    """Something it has struggled with, named in what they're asking, as a
    line for the reply; or None."""
    from .retrieval import _words
    want = set(_words(text or "")) - {"go", "look", "find", "the", "get", "try"}
    if not want:
        return None
    for about, n in skills(mind)["counts"].items():
        total = n["done"] + n["failed"]
        if total >= 2 and n["failed"] >= 2 and n["done"] / float(total) <= 0.5 and \
                want & (set(_words(about)) - {"go", "look", "find", "charge"}):
            return ("You've struggled with this: when you tried to %s, it worked %d of %d "
                    "times. Say you'll try, but that you're not sure it will work." % (
                        about, n["done"], total))
    return None
