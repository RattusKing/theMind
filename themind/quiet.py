"""Quiet hours and sleep (v1.23, FORMAT.md 0.20).

A household sleeps, and a robot that lives in it should too. During the
host's quiet hours (`quiet_hours`, such as "22:00-07:00", on the
household's clock):

- it starts nothing on its own: no speaking first, no checking in, no wants
  of its own. What it was asked for still happens (a reminder set for
  10:30 pm), its body's needs still come (it has to charge), and anything
  urgent breaks the quiet;
- spoken to, it answers softly and briefly;
- once nobody has spoken to it for half an hour, it is asleep: its mood
  says so, for eyes and lights to dim, and its owed thinking (the
  heartbeat's step) is where the day gets sorted into memory.
"""
import re

from .envelope import local_now, age_days

ASLEEP_AFTER_MINUTES = 30.0


def hours(mind):
    """(start, end) as minutes after midnight, or None."""
    v = mind.manifest.setting("quiet_hours", None)
    if isinstance(v, dict):
        v = "%s-%s" % (v.get("from"), v.get("to"))
    m = re.match(r"^\s*(\d{1,2})(?::(\d{2}))?\s*-\s*(\d{1,2})(?::(\d{2}))?\s*$", str(v or ""))
    if not m:
        return None
    a = int(m.group(1)) * 60 + int(m.group(2) or 0)
    b = int(m.group(3)) * 60 + int(m.group(4) or 0)
    if a == b or a >= 1440 or b >= 1440:
        return None
    return a, b


def set_hours(mind, value):
    """quiet_hours: "22:00-07:00", or None to turn them off."""
    mind.manifest.set_setting("quiet_hours", value if value else None)
    return hours(mind)


def now_quiet(mind):
    span = hours(mind)
    if not span:
        return False
    t = local_now(mind)
    m = t.hour * 60 + t.minute
    a, b = span
    return a <= m < b if a < b else (m >= a or m < b)


def asleep(mind):
    """Quiet hours, and nobody has spoken to it for a while, and nothing is wrong."""
    if not now_quiet(mind):
        return False
    try:
        from .wellbeing import urgent_now
        if urgent_now(mind):
            return False
    except Exception:
        pass
    data = mind.people.load()
    last = [e.get("last_t") for e in [data["primary"]] + list(data["others"].values())
            if isinstance(e, dict) and e.get("last_t")]
    return not last or min(age_days(t) for t in last) * 1440.0 >= ASLEEP_AFTER_MINUTES


def words(mind):
    """'10:00 pm to 7:00 am'."""
    from datetime import datetime
    from .envelope import clock_words
    a, b = hours(mind)
    fmt = lambda m: clock_words(datetime(2000, 1, 1, m // 60, m % 60))
    return "%s to %s" % (fmt(a), fmt(b))
