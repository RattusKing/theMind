"""Household rhythms: what usually happens, and when (v1.20).

"Sam usually comes in around 6:00 pm." "Ana usually leaves around 8:15 am."
Read from the moments it lived ("Sam came in.", "Sam left."), on the
household's own clock, at read time. Nothing new is stored.

A rhythm needs at least three different days, close together in the day, to
count: once is an event, twice is a coincidence. And what it shows a
speaker comes only from moments that speaker could hear about.
"""
import re
from collections import defaultdict

from .envelope import to_local, local_now, clock_words, age_days

MIN_DAYS = 3
SPREAD_HOURS = 0.75      # half the days within this of the middle, or it isn't a rhythm
WINDOW_DAYS = 30
NEAR_HOURS = 2.0         # rhythms around now are the ones worth bringing up
_EVENT = re.compile(r"^(.+?) (came in|left)\.$")


def _hours(dt):
    return dt.hour + dt.minute / 60.0


def rhythms(mind, who=None, visible=None):
    """[{"person", "event": "arrives" | "leaves", "hour", "around", "days"}],
    from the moments `who` may hear about (and `visible(rec)`, if given)."""
    from . import body
    days = defaultdict(dict)   # (person, event) -> {date: hour}
    for x in body.lived(mind, who):
        if visible and not visible(x):
            continue
        if x.get("kind") not in ("arrived", "left") or age_days(x.get("t")) > WINDOW_DAYS:
            continue
        m = _EVENT.match(x.get("text", ""))
        if not m or m.group(1).lower().startswith("someone"):
            continue
        dt = to_local(x.get("t"), mind)
        if dt is None:
            continue
        person, event = m.group(1), "arrives" if m.group(2) == "came in" else "leaves"
        day = dt.date()
        seen = days[(person, event)].get(day)
        h = _hours(dt)
        # the first arrival of a day, and the last leaving
        if seen is None or (event == "arrives" and h < seen) or (event == "leaves" and h > seen):
            days[(person, event)][day] = h
    out = []
    for (person, event), by_day in days.items():
        hours = sorted(by_day.values())
        if len(hours) < MIN_DAYS:
            continue
        mid = hours[len(hours) // 2]
        spread = sorted(abs(h - mid) for h in hours)[len(hours) // 2]
        if spread > SPREAD_HOURS:
            continue
        q = round(mid * 4) / 4.0
        when = local_now(mind).replace(hour=int(q) % 24, minute=int(round((q % 1) * 60)) % 60)
        out.append({"person": person, "event": event, "hour": round(mid, 2),
                    "around": clock_words(when), "days": len(hours)})
    return sorted(out, key=lambda r: r["hour"])


def lines(mind, who=None, visible=None):
    """The rhythms around now, for the context, with anything unusual about
    today: someone who usually comes in by now and hasn't."""
    from . import body
    nowl = local_now(mind)
    h = _hours(nowl)
    out = []
    for r in rhythms(mind, who, visible):
        gap = (h - r["hour"] + 12) % 24 - 12      # hours since its usual time, -12..12
        if abs(gap) > NEAR_HOURS:
            continue
        verb = "comes in" if r["event"] == "arrives" else "leaves"
        line = "%s usually %s around %s." % (r["person"], verb, r["around"])
        if r["event"] == "arrives" and gap > SPREAD_HOURS:
            today = [x for x in body.lived(mind, who)
                     if x.get("text") == "%s came in." % r["person"]
                     and (to_local(x.get("t"), mind) or nowl).date() == nowl.date()]
            if not today:
                line += " It's later than that, and %s hasn't come in yet today." % r["person"]
        out.append("- " + line)
    return out[:4]
