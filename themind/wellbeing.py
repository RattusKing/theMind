"""Caring that notices (v1.22, FORMAT.md 0.19).

Kara notices that Alice hasn't eaten, and runs when someone falls. A mind
in a home should notice too, from what its body sees people doing, and
never wait to be asked when something is wrong.

- **What people were doing.** An activity recognizer's "eating", "lying
  down", "taking medicine" becomes a moment ("Sam was eating."), with an
  `activity` field, held with whoever was there.
- **What is unusual today.** Against the household's own days: someone who
  usually eats by 12:30 and hasn't been seen eating by 2:30, though they've
  been around; someone lying down in the middle of the day for three hours.
  Read at read time; it reaches the context, and, alone with them, a gentle
  check-in (once a day for each thing, never nagging).
- **Something wrong.** A fall, a call for help ("help!", "I've fallen",
  "I can't get up", "call an ambulance"), a smoke alarm, a scream, breaking
  glass: an **urgent** want to go to them, ahead of everything else, even
  when it has been told to stop, even in a private room (where only the
  urgency is kept, never the room). theMind still never moves anything or
  calls anyone: it offers, says to check on them first, and names who to
  call (`emergency_contact`), and whatever drives the body decides.

Mechanical: fixed words and the household's own clock.
"""
import re
from datetime import timedelta

from .envelope import age_days, local_now, to_local, clock_words, make_record, now

_ACT = {
    "eating": "eating", "eat": "eating", "meal": "eating", "having a meal": "eating",
    "breakfast": "eating", "lunch": "eating", "dinner": "eating", "having breakfast": "eating",
    "having lunch": "eating", "having dinner": "eating", "snacking": "eating",
    "drinking": "drinking", "drink": "drinking",
    "sleeping": "sleeping", "asleep": "sleeping", "sleep": "sleeping", "napping": "sleeping",
    "nap": "sleeping",
    "lying down": "lying down", "lying": "lying down", "in bed": "lying down",
    "lying in bed": "lying down", "resting": "lying down", "lie down": "lying down",
    "cooking": "cooking", "cook": "cooking", "walking": "walking", "walk": "walking",
    "sitting": "sitting", "standing": "standing", "watching tv": "watching TV",
    "reading": "reading", "exercising": "exercising", "working": "working",
    "taking medicine": "taking their medicine", "medicine": "taking their medicine",
    "medication": "taking their medicine", "taking pills": "taking their medicine",
    "pills": "taking their medicine",
    "fall": "fell", "fell": "fell", "fallen": "fell", "falling": "fell", "fall down": "fell",
    "on the floor": "fell", "lying on the floor": "fell",
}
DAILY = ("eating", "taking their medicine")    # things a day usually has
RESTING = ("lying down", "sleeping")
DAYS = 14             # how far back the household's usual days are read
MIN_DAYS = 3          # a habit needs at least this many days
LATE_HOURS = 2.0      # this long past the usual time, and it is worth a word
REST_HOURS = 3.0      # lying down this long in the daytime
URGENT_HOURS = 1.0    # how long something urgent stays urgent

# A call for help: the whole of "help" or "help me", or words that only mean trouble.
_HELP = re.compile(
    r"^\s*(?:please\s+)?(?:(?:somebody|someone|anybody|anyone)\s+)?help(?:\s+me)?(?:\s+please)?"
    r"\s*[!.]*\s*$"
    r"|\bhelp\s*!|\bi(?:'ve| have)\s+fallen\b|\bi\s+fell\s+(?:down|over)\b|\bi\s+fell\b(?!\s+(?:asleep|"
    r"in love|for))|\bi\s+can'?t\s+get\s+up\b"
    r"|\bcall\s+(?:an?\s+)?(?:ambulance|doctor|911|999|112|the\s+police|for\s+help)\b"
    r"|\bi'?m\s+(?:hurt|bleeding|injured)\b|\bi\s+can'?t\s+breathe\b|\bchest\s+pains?\b",
    re.I)
URGENT_SOUNDS = {"smoke alarm", "fire alarm", "smoke detector", "carbon monoxide alarm",
                 "co alarm", "scream", "screaming", "shriek", "glass breaking", "breaking glass",
                 "shatter", "glass shatter", "crash", "explosion", "gunshot"}


def word(label):
    key = " ".join(str(label or "").replace("_", " ").replace("-", " ").lower().split())
    return _ACT.get(key)


def calls_for_help(text):
    return bool(_HELP.search(str(text or "")))


def urgent_sound(label):
    key = " ".join(str(label or "").replace("_", " ").lower().split())
    return key if key in URGENT_SOUNDS else None


# ── what people were doing ───────────────────────────────────────────────────
def activity(mind, who, label, where=None, present=None, at=None):
    """Someone was doing something, as the robot's activity recognizer saw
    it. Returns the moment's id (and, for a fall, raises the urgent want),
    or None."""
    from . import body, pets
    if not isinstance(who, str) or not who.strip():
        return None
    care = pets.care_activity(mind, label)
    if care:   # someone looking after a pet (1.23)
        act, pet = care
        key = mind.people.resolve(who)
        name = mind.people.display(key) if key or mind.people.primary_name else who.strip()
        names = list(present or [])
        if who.strip() not in names:
            names.append(who.strip())
        verb = {"feeding": "feeding", "walking": "walking", "letting out": "letting out"}[act]
        return body.experience(mind, "%s was %s %s%s." % (name, verb, pet,
                                                         " out" if act == "letting out" else ""),
                               kind="saw", where=where, present=names, source="camera",
                               intensity=0.3, at=at, entities=[pet],
                               activity={"who": key, "label": act, "pet": pet})
    act = word(label)
    if not act:
        return None
    key = mind.people.resolve(who)
    name = mind.people.display(key) if key or mind.people.primary_name else who.strip()
    if act == "fell":
        return urgent(mind, "%s fell." % name, who=who, where=where, source="camera")
    names = list(present or [])
    if who.strip() not in names:
        names.append(who.strip())
    text = "%s was %s." % (name, act) if not act.startswith("taking their") else \
        "%s was taking their medicine." % name
    return body.experience(mind, text, kind="saw", where=where, present=names, source="camera",
                           intensity=0.4, at=at, activity={"who": key, "label": act})


def _acts(mind, key, label):
    out = []
    for x in mind.live("experiences"):
        a = x.get("activity")
        if isinstance(a, dict) and a.get("who") == key and a.get("label") == label:
            out.append(x)
    return out


def _hours(dt):
    return dt.hour + dt.minute / 60.0


def usual(mind, key, label):
    """The local hour by which they usually have done `label` (the median
    first time of day), over the last days it was seen, or None."""
    firsts = {}
    for x in _acts(mind, key, label):
        if age_days(x.get("t")) > DAYS:
            continue
        dt = to_local(x.get("t"), mind)
        if dt is None or dt.date() == local_now(mind).date():
            continue
        h = _hours(dt)
        if dt.date() not in firsts or h < firsts[dt.date()]:
            firsts[dt.date()] = h
    if len(firsts) < MIN_DAYS:
        return None
    hours = sorted(firsts.values())
    return hours[len(hours) // 2]


def _around_today(mind, key):
    from . import body
    today = local_now(mind).date()
    for x in reversed(mind.live("experiences")):
        dt = to_local(x.get("last_t") or x.get("t"), mind)
        if dt and dt.date() == today and x.get("with") and key in x["with"] and \
                body.visible(x, key):
            return True
    return False


def notices(mind, key):
    """[(kind, line)]: what is unusual about this person's day so far."""
    out = []
    nowl = local_now(mind)
    h = _hours(nowl)
    name = mind.people.display(key) if key or mind.people.primary_name else "They"
    for label in DAILY:
        u = usual(mind, key, label)
        if u is None or h < u + LATE_HOURS:
            continue
        done = [x for x in _acts(mind, key, label)
                if (to_local(x.get("last_t") or x.get("t"), mind) or nowl).date() == nowl.date()]
        if done or not _around_today(mind, key):
            continue
        q = round(u * 4) / 4.0   # "about" means to the quarter hour, as rhythms say it
        by = nowl.replace(hour=int(q) % 24, minute=int(round((q % 1) * 60)) % 60)
        what = "eating" if label == "eating" else "taking their medicine"
        out.append((label, "%s hasn't been seen %s today; usually by about %s." % (
            name, what, clock_words(by))))
    seen = [x for x in mind.live("experiences")
            if isinstance(x.get("activity"), dict) and x["activity"].get("who") == key]
    if seen and seen[-1]["activity"].get("label") in RESTING and 10.0 <= h <= 20.0 and \
            age_days(seen[-1].get("last_t") or seen[-1].get("t")) * 24.0 <= 0.75:
        # the run of reports that they were resting, each within the hour of the next
        first = seen[-1]
        for x in reversed(seen[:-1]):
            if x["activity"].get("label") not in RESTING:
                break
            gap = (age_days(x.get("last_t") or x.get("t")) - age_days(first.get("t"))) * 24.0
            if gap > 1.0:
                break
            first = x
        lasted = age_days(first.get("t")) * 24.0
        since = to_local(first.get("t"), mind)
        if lasted >= REST_HOURS and since:
            out.append(("resting", "%s has been %s since %s (about %d hours), in the middle of "
                                   "the day." % (name, seen[-1]["activity"]["label"],
                                                 clock_words(since), round(lasted))))
    return out


def lines(mind, keys):
    out = []
    for k in keys:
        out += ["- " + line for _kind, line in notices(mind, k)]
    return out


def unnoticed(mind, key):
    """The first notice about this person not yet raised with them today:
    (kind, line), or None. Marks it raised."""
    today = local_now(mind).date().isoformat()
    done = dict(mind.people.entry(key).get("noticed") or {})
    for kind, line in notices(mind, key):
        if done.get(kind) != today:
            done[kind] = today
            mind.people.update(key, noticed=done)
            return kind, line
    return None


# ── something wrong ──────────────────────────────────────────────────────────
def urgent(mind, what, who=None, where=None, source=None):
    """Something is wrong: a fall, a call for help, an alarm. Kept as a
    moment (unless where it happened keeps nothing), and as an urgent want
    to go to them (or to where it was), ahead of everything. Returns the
    want's id."""
    from . import body, privacy
    what = " ".join(str(what or "").split())[:200]
    if not what:
        return None
    key = mind.people.resolve(who) if isinstance(who, str) and who.strip() else None
    name = (mind.people.display(key) if key or mind.people.primary_name else who) if who else None
    private = bool(where) and privacy.is_private(mind, where)
    for r in mind.live("intentions"):
        if r.get("urgent") and r.get("what") == what and \
                age_days(r.get("t")) * 1440.0 < 10.0:
            return r["id"]   # the same alarm again: one urgent thing, not many
    root = body.experience(mind, what, kind="happened", where=where,
                           present=[who] if who else None, source=source or "sensed",
                           intensity=1.0)
    target, kind_ = (name, "person") if name else ((where, "place") if where and not private
                                                   else (None, None))
    text = ("I need to check on %s: %s" % (name, what)) if name else \
        ("I need to see what's wrong: %s" % what)
    fields = {"text": text, "kind": "go" if target else "look", "roots": [root] if root else [],
              "urgent": True, "what": what,
              "expires": (now() + timedelta(hours=URGENT_HOURS)).strftime("%Y-%m-%dT%H:%M:%SZ")}
    if target:
        fields["target"], fields["target_kind"] = target, kind_
    if where and not private:
        fields["where"] = where
    rec = make_record("in", {"kind": "sensed", "quote": what, "ref": source or "sensed"},
                      salience=1.0, **fields)
    return rec["id"] if mind.stores["intentions"].append(rec) else None


def urgent_now(mind):
    """Urgent wants still open, newest first."""
    out = [r for r in mind.live("intentions") if r.get("urgent")
           and (r.get("expires") or "") > now().strftime("%Y-%m-%dT%H:%M:%SZ")]
    return sorted(out, key=lambda r: r.get("t") or "", reverse=True)


def urgent_lines(mind):
    from .envelope import ago
    out = []
    for r in urgent_now(mind):
        out.append("- %s (%s%s)" % (r.get("what"), ("%s, " % r["where"]) if r.get("where")
                                    else "", ago(r.get("t")) or "just now"))
    return out


def contact(mind):
    c = mind.manifest.setting("emergency_contact", None)
    return " ".join(str(c).split())[:120] if c else None
