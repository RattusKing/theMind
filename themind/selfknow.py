"""Knowing itself, tested (v1.29, FORMAT.md 0.26, `guesses.jsonl`).

Anyone can say who they are. Whether they know is another matter, and there is
a way to find out: say beforehand what you will do, then look. Each night this
guesses about the next day, only about itself:

- what it will do first with time of its own;
- where it will first want to go;
- how its day will turn out for it: a good one, an ordinary one, a hard one;
- whether it will keep every reminder.

And the next night it looks. "I thought I'd make something first, and I wrote
to Juniper instead."

- **It isn't told its guess when it chooses.** Nothing that decides what it
  does can see what it guessed, so it can't make itself right.
- **Held against its habits.** Going by what it usually does is right quite
  often. Only what it gets right beyond that is knowing itself.
- **Being wrong is worth something.** One it was sure of and got wrong is a
  question about itself, and it may think it through (cognition/think.py).

It is a measure of how well it can tell what it will do. It is no proof of
anything more, and it says so if someone asks.
"""
import re
from datetime import date as _date, timedelta

from .envelope import age_days, local_now, make_record, now_iso, to_local

BACK_DAYS = 60.0
KEEP = 160
SURPRISED = 0.6          # this sure and wrong: it didn't know that about itself
MIN_TO_SAY = 5           # guesses settled before it says how well it knows itself

DAY = {"good": "a good day", "ordinary": "an ordinary day", "hard": "a hard day"}
FIRST = {"made": "make something", "wrote": "write to a friend", "used": "look something up or listen",
         "opened": "open something new", "rested": "let the time go by",
         "practiced": "practice something"}
DID = {"made": "made something", "wrote": "wrote to a friend", "used": "looked something up or "
       "listened", "opened": "opened something new", "rested": "let the time go by",
       "practiced": "practiced something"}
TOPICS = ("first", "go", "day", "word")


# ── what happened, by day ────────────────────────────────────────────────────
def _on(mind, t):
    dt = to_local(t, mind) if t else None
    return dt.date() if dt else None


def happened(mind, back=BACK_DAYS):
    """{(topic, date): (label, t, root id)}: what it really did and how its
    days really were, from its own records."""
    from . import privacy
    from .lessons import _about
    out = {}

    def first(topic, day, label, t, rid):
        k = (topic, day)
        if day and label and (k not in out or t < out[k][1]):
            out[k] = (label, t, rid)
    for r in privacy._everything(mind, "diary"):
        if r.get("act") in FIRST and age_days(r.get("t")) <= back:
            first("first", _on(mind, r["t"]), r["act"], r["t"], r["id"])
    for r in privacy._everything(mind, "intentions"):
        if r.get("kind") == "go" and r.get("target") and r.get("target_kind") != "person" and not (
                r.get("need") or r.get("urgent") or r.get("commitment")) and \
                age_days(r.get("t")) <= back and not privacy.is_private(mind, r["target"]):
            first("go", _on(mind, r["t"]), str(r["target"]).lower(), r["t"], r["id"])
    for r in mind.live("days"):
        try:
            day = _date.fromisoformat(r["date"])
        except (KeyError, TypeError, ValueError):
            continue
        if age_days(r.get("t")) > back:
            continue
        rv, c = r.get("review") or {}, r.get("counts") or {}
        well, wrong = len(rv.get("well") or []), len(rv.get("wrong") or [])
        first("day", day, "good" if well > wrong else "hard" if wrong > well else "ordinary",
              r["t"], r["id"])
        if c.get("kept") or c.get("missed"):
            first("word", day, "no" if c.get("missed") else "yes", r["t"], r["id"])
    return out


def _case(topic, day, label, t, rid, before, options):
    at = {"topic": topic, "days": "weekend" if day.weekday() >= 5 else "weekday", "after": before}
    asks = {"first": "What did I do first with my own time?", "go": "Where did I first want to go?",
            "day": "How did my day turn out for me?", "word": "Did I keep every reminder?"}
    return {"id": "self:%s:%s" % (topic, day.isoformat()), "area": "self", "t": t or "",
            "ask": "It was a %s. %s" % (day.strftime("%A"), asks[topic]), "options": options,
            "right": label, "if": {k: str(v).lower() for k, v in at.items() if v}, "with": None,
            "roots": [rid] if rid else []}


def cases(mind, days=BACK_DAYS):
    """Its days, as questions about itself (exam.py)."""
    got, out = happened(mind, min(days, BACK_DAYS)), []
    for (topic, day), (label, t, rid) in got.items():
        opts = sorted({v[0] for k, v in got.items() if k[0] == topic})
        before = got.get((topic, day - timedelta(days=1)))
        out.append(_case(topic, day, label, t, rid, before and before[0], opts))
    return out


# ── guessing ─────────────────────────────────────────────────────────────────
def _say(topic, label, ahead=True):
    if topic == "first":
        return "I'd %s first" % FIRST.get(label, label) if ahead else \
            "I %s first" % DID.get(label, label)
    if topic == "go":
        the = label if label[:4] in ("the ", "my ") else "the %s" % label
        return "I'd first want to go to %s" % the if ahead else "I wanted to go to %s" % the
    if topic == "day":
        return "it would be %s for me" % DAY.get(label, label) if ahead else \
            "it was %s" % DAY.get(label, label)
    if ahead:
        return "I'd keep every reminder" if label == "yes" else "I'd miss a reminder"
    return "I kept them all" if label == "yes" else "I missed one"


def guess(mind, day):
    """What it thinks it will do on `day`: one guess for each side of itself
    it has seen enough of. Returns the new ones."""
    from . import skills
    from .exam import Usual
    if getattr(mind, "readonly", False):
        return []
    have = {(g.get("topic"), g.get("day")) for g in mind.live("guesses")}
    past, new = sorted(cases(mind), key=lambda c: (c["t"], c["id"])), []
    held = skills.kept(mind)
    for topic in TOPICS:
        mine = [c for c in past if c["if"]["topic"] == topic]
        if len(mine) < 3 or (topic, day.isoformat()) in have:
            continue
        usual = Usual()
        for c in mine:
            usual.add(c)
        last = mine[-1]
        c = _case(topic, day, None, now_iso(), None,
                  last["right"] if last["id"].endswith((day - timedelta(days=1)).isoformat())
                  else None, last["options"])
        plain, sure = usual.says(c)
        s = skills.firing(held, c, any_time=True)
        label, by = (s["then"], "skill") if s else (plain, "habit")
        if label is None:
            continue
        rec = make_record("gu", {"kind": "inference", "ref": last["id"]}, salience=0.3, own=True,
                          text="I thought %s." % _say(topic, label), topic=topic,
                          day=day.isoformat(), guess=label, usual=plain, options=last["options"],
                          sure=round(float(s.get("share") or 0.7) if s else sure, 2), by=by,
                          open=True)
        if mind.stores["guesses"].append(rec):
            new.append(rec)
    return new


def _guesses(mind):
    return [g for g in mind.live("guesses") if g.get("topic") in TOPICS and g.get("guess") and
            isinstance(g.get("text"), str)]


def settle(mind):
    """Look: was it right about itself? Returns what was settled."""
    if getattr(mind, "readonly", False):
        return []
    recs, done = mind.stores["guesses"].load(), []
    whole = {g["id"] for g in _guesses(mind)}
    opened = [g for g in recs if g.get("open") and g.get("id") in whole]
    if not opened:
        return []
    got, today = happened(mind, 14.0), local_now(mind).date()
    for g in opened:
        try:
            day = _date.fromisoformat(g["day"])
        except (KeyError, TypeError, ValueError):
            g["open"] = False
            continue
        found = got.get((g.get("topic"), day))
        if found is None:
            if (today - day).days > 1:
                g.update(open=False, came=None)   # no such day came: neither right nor wrong
                done.append(g)
            continue
        right = found[0] == g.get("guess")
        g.update(open=False, came=found[0], right=right, settled_t=now_iso(), text="%s%s." % (
            g["text"].rstrip("."), ", and I was right" if right else ", and %s%s" % (
                _say(g["topic"], found[0], ahead=False), " instead" if g["topic"] in (
                    "first", "go") else "")))
        done.append(g)
    if done:
        mind.stores["guesses"].rewrite(recs)
        for g in [g for g in recs if not g.get("open")][:-KEEP]:
            mind.stores["guesses"].retire(g["id"], "faded")
    return done


def rethink(mind, topic, label):
    """It thought again about today, before it had happened (cognition/
    learn.py). Returns True if that is its guess now."""
    day = local_now(mind).date().isoformat()
    recs = mind.stores["guesses"].load()
    for g in recs:
        if g.get("open") and g.get("topic") == topic and g.get("day") == day and \
                label in (g.get("options") or []):
            g.update(guess=label, by="thought", text="I thought %s." % _say(topic, label))
            return mind.stores["guesses"].rewrite(recs)
    return False


def open_today(mind):
    """Today's guesses it could still think about: nothing of it has happened."""
    day = local_now(mind).date()
    got = happened(mind, 2.0)
    return [g for g in _guesses(mind) if g.get("open") and g.get("by") != "thought" and
            g.get("day") == day.isoformat() and (g.get("topic"), day) not in got]


# ── how well does it know itself? ────────────────────────────────────────────
def how_well(mind, days=30.0):
    """{"n", "right", "usual", "sure": [right, n]} over the last month."""
    out = {"n": 0, "right": 0, "usual": 0, "sure": [0, 0]}
    for g in _guesses(mind):
        if g.get("open") or g.get("came") is None or age_days(g.get("settled_t")) > days:
            continue
        out["n"] += 1
        out["right"] += bool(g.get("right"))
        out["usual"] += g.get("usual") == g["came"]
        if float(g.get("sure") or 0) >= 0.8:
            out["sure"][0] += bool(g.get("right"))
            out["sure"][1] += 1
    return out


def words(mind):
    """That, as it would say it; or None while it can't tell yet."""
    k = how_well(mind)
    if k["n"] < MIN_TO_SAY:
        return None
    more = k["right"] - k["usual"]
    return "I guess each night what I'll do and how I'll be. I was right %d of %d times this month; " \
           "%s." % (k["right"], k["n"], "going only by my habits would have got %d" % k["usual"]
                    if more else "going only by my habits would have done as well")


def surprises(mind, days=3.0):
    """What it was sure of about itself and got wrong, newest first."""
    return [g for g in reversed(_guesses(mind)) if g.get("right") is False and
            float(g.get("sure") or 0) >= SURPRISED and age_days(g.get("settled_t")) <= days]


def skill_words(when, then, time):
    """What it worked out about itself, as it would say it."""
    topic = when.get("topic")
    lead = []
    if when.get("after"):
        v = when["after"] if not isinstance(when["after"], (list, tuple)) else when["after"][0]
        lead.append("the day after %s" % ({"first": "I've %s first" % DID.get(v, v),
                                           "go": "I've wanted to go to the %s" % v,
                                           "day": DAY.get(v, v), "word": "I've %s" % (
                                               "kept every reminder" if v == "yes" else
                                               "missed a reminder")}.get(topic, v)))
    if time:
        lead.append(time)
    head = " ".join(lead)
    tail = {"first": "I usually %s first" % FIRST.get(then, then),
            "go": "I usually want to go to the %s first" % then,
            "day": "I usually have %s" % DAY.get(then, then),
            "word": "I usually %s" % ("keep every reminder" if then == "yes" else "miss a reminder")
            }.get(topic, "I usually %s" % then)
    return "%s%s." % (head + ", " if head else "", re.sub(r"\s+", " ", tail))
