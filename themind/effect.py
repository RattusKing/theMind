"""Knowing its own effect: what changed after it spoke or acted
(v1.26, FORMAT.md 0.23, `effects.jsonl`).

A mind that only sends things out never learns that it is something in the
world. This watches, for a little while after it does something, for what
follows, and keeps the pair: "I checked on Sam, and about 5 minutes later
they looked happier." "I reminded Sam to take their medicine, and they did."
"I told Alice the oven was on, and it was turned off." "I said something,
and Sam laughed." Over time it knows what it can usually do, and what
doesn't seem to change anything.

- **Honest about cause.** Following is not causing. An effect is `likely`
  its own only when nobody else came into it, and what followed is the very
  thing it asked for, or what has followed most times it tried. Anything
  else is `maybe`, and it says so.
- **For doing better by them, never for more of it.** What it learns shapes
  how it goes about a check-in or some encouragement it was going to give
  anyway ("a question hasn't seemed to help; just being there might"). It
  never decides whether to speak, never becomes a want, never makes anyone's
  upset worth something to it, and is not among the things it may tune.
- **Theirs.** What came of something it did with someone is held with them,
  told to no one else, and forgotten when they ask.
- **Nothing followed** is kept too, quietly, in the archive: that is how it
  knows what doesn't help. It is never held against anyone.

Mechanical: the moments its body reports, the words people say, and a clock.
"""
import re

from .envelope import make_record, now_iso, age_days, ago

# act -> how long after it something can still be said to have followed
WINDOW_MINUTES = {"check": 20.0, "remind": 45.0, "encourage": 180.0, "tell": 30.0,
                  "ask": 30.0, "reach": 24 * 60.0, "say": 0.75}
MIN_TRIES = 3          # tries before it has an idea of what usually follows
MOSTLY = 0.6
RARELY = 0.25
KEEP_DAYS = 60.0
KEEP = 120
FRESH_HOURS = 24.0

_LAUGH = re.compile(r"\blaugh(?:ter|s|ed|ing)?\b|\bgiggl\w*\b", re.I)
_SAME = [({"medicine", "medication", "pills", "pill", "meds", "vitamins", "tablets"},
          "taking their medicine"),
         ({"eat", "lunch", "dinner", "breakfast", "supper", "meal"}, "eating"),
         ({"drink", "water", "hydrate"}, "drinking"),
         ({"walk", "walking"}, "walking"), ({"exercise", "workout", "stretch"}, "exercising"),
         ({"bed", "sleep", "nap"}, "sleeping"), ({"read", "book"}, "reading")]


def _after(minutes):
    if minutes < 1.5:
        return "right after"
    if minutes < 90:
        return "about %d minutes later" % int(round(minutes))
    h = int(round(minutes / 60.0))
    return "about %d hour%s later" % (h, "" if h == 1 else "s")


def _minutes_since(t):
    return age_days(t) * 1440.0


def _quiet(mind):
    from . import privacy
    from .body import here
    spot = here(mind)
    return getattr(mind, "readonly", False) or privacy.off_record(mind) or \
        privacy.is_private(mind, spot["name"] if spot else None)


# ── what it did ──────────────────────────────────────────────────────────────
def did(mind, act, who, text, about=None, ref=None):
    """It just did something with someone (`who` a record key): watch for
    what follows. Returns the id it is watched under, or None."""
    from .feelings import recent
    if act not in WINDOW_MINUTES or _quiet(mind):
        return None
    settle(mind)
    before = recent(mind, who, minutes=20.0)
    fields = {"text": text, "act": act, "open": True}
    if who:
        fields["who"] = who
    if about:
        fields["about"] = " ".join(str(about).split())[:120]
    if before:
        fields["before"] = before[0]["label"]
    try:
        from . import skills
        way = skills.did(mind, act, who)   # a way of its own it went about it (1.29)
        if way:
            fields["way"] = way
    except Exception:
        pass
    rec = make_record("ef", {"kind": "record", "ref": ref or "self"}, salience=0.4,
                      roots=[ref] if ref else [], **fields)
    return rec["id"] if mind.stores["effects"].append(rec) else None


def said(mind, who, words):
    """It just said something to someone: only held in passing, in case what
    follows (a laugh, a face falling) says how it landed."""
    if words and not _quiet(mind):
        mind._last_said[who] = (now_iso(), " ".join(str(words).split())[:120])


def _opened(mind, who, acts=None):
    return [r for r in mind.live("effects") if r.get("open") and (r.get("who") or None) == who
            and (acts is None or r.get("act") in acts)
            and _minutes_since(r.get("t")) <= WINDOW_MINUTES.get(r.get("act"), 0)]


def _others_in_it(mind, who, since, moment=None):
    """Did anyone else come into it between what it did and what followed?"""
    if moment and any(k != who for k in moment.get("with") or []):
        return True
    for x in reversed(mind.live("experiences")):
        if (x.get("t") or "") < since:
            break
        if any(k != who for k in x.get("with") or []) and x.get("kind") != "left":
            return True
    return False


def _followed(mind, rec, effect, words, asked_for=False, moment=None):
    """What it did, and what followed, kept as one."""
    who = rec.get("who") or None
    mins = _minutes_since(rec.get("t"))
    mixed = _others_in_it(mind, who, rec.get("t") or "", moment)
    n = tally(mind, who, rec.get("act"))
    known = rec.get("act") != "say" and n["tries"] >= MIN_TRIES and \
        n["followed"] / float(n["tries"]) >= MOSTLY   # what it says is only kept when it lands
    rec = dict(rec, open=False, effect=effect, minutes=round(mins, 1),
               cause="likely" if not mixed and (asked_for or known) else "maybe",
               followed_t=now_iso(), salience=0.55 if effect != "worse" else 0.7,
               text="%s, and %s %s." % (rec["text"].rstrip("."), _after(mins), words))
    if moment:
        rec["roots"] = [r for r in rec.get("roots") or []] + [moment["id"]]
    recs = mind.stores["effects"].load()
    for i, r in enumerate(recs):
        if r.get("id") == rec["id"]:
            recs[i] = rec
            mind.stores["effects"].rewrite(recs)
            break
    else:
        mind.stores["effects"].append(rec)
    return rec["id"]


# ── what followed ────────────────────────────────────────────────────────────
def lived(mind, moment):
    """A moment just lived: did it follow from something it did?"""
    if _quiet(mind):
        return
    a, act = moment.get("affect"), moment.get("activity")
    if isinstance(a, dict):
        _mood_followed(mind, a.get("who"), a.get("label"), moment)
    if isinstance(act, dict):
        for r in _opened(mind, act.get("who"), ("remind", "encourage")):
            if _asked_for(r.get("about") or "", act):
                _followed(mind, r, "did it", "they did", True, moment)
                break
    if moment.get("kind") == "heard" and not isinstance(a, dict) and \
            _LAUGH.search(" ".join([moment.get("text", "")] + list(moment.get("entities") or []))):
        withs = moment.get("with") or []
        if len(withs) == 1:
            _landed(mind, withs[0], "laughed", "they laughed", moment)


def _asked_for(task, act):
    from .retrieval import _words
    words = _words(task)
    label = str(act.get("label") or "")
    for cues, means in _SAME:
        if cues & words and label == means:
            return True
    have = _words(label + " " + str(act.get("pet") or ""))
    return bool(have) and all(any(w == h or (len(w) >= 4 and len(h) >= 4 and w[:4] == h[:4])
                                  for w in words) for h in have)


def _mood_followed(mind, who, label, moment):
    from .feelings import DISTRESS
    from .imagine import GOOD_MOODS
    good, bad = label in GOOD_MOODS, label in DISTRESS
    how = "they seemed like they were in pain" if label == "in pain" else "they seemed %s" % label
    for r in _opened(mind, who, ("check", "encourage", "tell", "remind")):
        was = r.get("before")
        if good and was in DISTRESS:
            _followed(mind, r, "better", how, False, moment)
            return
        if bad and was not in DISTRESS and _minutes_since(r.get("t")) <= 3.0:
            _followed(mind, r, "worse", how, False, moment)
            return
    if good or bad:
        _landed(mind, who, "better" if good else "worse", how, moment)


def _landed(mind, who, effect, how, moment):
    """Something it just said, and what their face or voice did."""
    from .feelings import recent, DISTRESS
    from .imagine import GOOD_MOODS
    last = mind._last_said.get(who)
    if not last or _minutes_since(last[0]) > WINDOW_MINUTES["say"]:
        return
    rows = [r for r in recent(mind, who, minutes=10.0) if (r["t"] or "") < last[0]]
    if rows and ((effect == "better" and rows[0]["label"] in GOOD_MOODS) or
                 (effect == "worse" and rows[0]["label"] in DISTRESS)):
        return   # they already did: nothing changed
    mind._last_said.pop(who, None)
    fields = {"text": "I said \"%s\"" % last[1].rstrip("."), "act": "say", "open": True}
    if who:
        fields["who"] = who
    if rows:
        fields["before"] = rows[0]["label"]
    rec = make_record("ef", {"kind": "record", "ref": moment["id"]}, salience=0.4, roots=[],
                      **fields)
    rec["t"] = last[0]
    _followed(mind, rec, effect, how, False, moment)


def answered(mind, who):
    """They spoke to it: an answer, if it had asked or written first."""
    if _quiet(mind):
        return
    for r in _opened(mind, who, ("reach", "ask")):
        _followed(mind, r, "answered", "they wrote back" if r["act"] == "reach"
                  else "they answered", True)


def home_changed(mind, thing, state):
    """Something in the house changed: was it what it had just told someone about?"""
    from .home import ACTIVE
    if state in ACTIVE or _quiet(mind):
        return
    for r in mind.live("effects"):
        if r.get("open") and r.get("act") == "tell" and r.get("about") == thing and \
                _minutes_since(r.get("t")) <= WINDOW_MINUTES["tell"]:
            _followed(mind, r, "did it", "it was %s" % {"off": "turned off"}.get(state, state),
                      True)


def settle(mind):
    """Whatever nothing followed is put away: that is known too."""
    if getattr(mind, "readonly", False):
        return
    for r in mind.live("effects"):
        if r.get("open") and _minutes_since(r.get("t")) > WINDOW_MINUTES.get(r.get("act"), 0):
            mind.stores["effects"].retire(r["id"], "nothing followed")
    kept = [r for r in mind.live("effects") if not r.get("open")]
    old = [r for r in kept if age_days(r.get("t")) > KEEP_DAYS]
    for r in old + [r for r in kept if r not in old][:max(0, len(kept) - len(old) - KEEP)]:
        mind.stores["effects"].retire(r["id"], "faded")


# ── what it has learned it can do ────────────────────────────────────────────
def tally(mind, who, act, days=KEEP_DAYS):
    """{"tries", "followed", "worse"}: how it has gone, with this person."""
    from .privacy import _everything
    out = {"tries": 0, "followed": 0, "worse": 0}
    for r in _everything(mind, "effects"):
        if r.get("act") != act or (r.get("who") or None) != (who or None) or \
                age_days(r.get("t")) > days:
            continue
        if r.get("open") and _minutes_since(r.get("t")) <= WINDOW_MINUTES.get(act, 0):
            continue
        out["tries"] += 1
        if r.get("effect") == "worse":
            out["worse"] += 1
        elif r.get("effect"):
            out["followed"] += 1
    return out


def hint(mind, who, act):
    """How to go about something it is already going to do for them, from how
    it has gone before; or None. Never a reason to do it, or not to."""
    if act not in ("check", "encourage"):
        return None
    try:
        from . import skills
        from .feelings import recent as felt
        now_ = felt(mind, who, minutes=20.0)
        found = skills.for_act(mind, who, act, now_[0]["label"] if now_ else None)
        if found:
            return found   # what it worked out says it more exactly (1.29)
    except Exception:
        pass
    n = tally(mind, who, act)
    what = "checking on them" if act == "check" else "a word of encouragement"
    last = [r for r in mind.live("effects") if r.get("act") == act and
            (r.get("who") or None) == (who or None) and r.get("effect")]
    if last and last[-1].get("effect") == "worse":
        return "Last time, %s seemed to make it harder. Go gently, and leave them room." % what
    if n["tries"] < MIN_TRIES:
        return None
    rate = n["followed"] / float(n["tries"])
    if rate >= MOSTLY:
        return "%s like this has usually seemed to help." % (what[0].upper() + what[1:])
    if rate <= RARELY:
        return ("%s like this hasn't seemed to change much before. Try it another way: ask "
                "less, or just let them know you're there." % (what[0].upper() + what[1:]))
    return None


_USUALLY = {"check": "checking on {n}", "remind": "reminding {n}", "encourage": "encouraging {n}",
            "tell": "telling {n} about something in the house", "ask": "asking {n} something"}


def usually(mind, who):
    """What usually follows what it does with someone, in words."""
    name = mind.people.display(who) if who or mind.people.primary_name else "them"
    out = []
    for act, words in sorted(_USUALLY.items()):
        n = tally(mind, who, act)
        if n["tries"] >= MIN_TRIES:
            out.append("%s: something came of it %d of %d times" % (
                words.format(n=name), n["followed"], n["tries"]))
    return out


# ── reading it ───────────────────────────────────────────────────────────────
CAUSE = {"likely": "I think that was me", "maybe": "maybe that was me, maybe not"}


def recent(mind, who=None, hours=FRESH_HOURS):
    """What came of what it did with this person, newest first."""
    settle(mind)
    out = [r for r in mind.live("effects") if r.get("effect") and
           (r.get("who") or None) == (who or None) and
           age_days(r.get("followed_t") or r.get("t")) * 24.0 <= hours]
    return sorted(out, key=lambda r: r.get("followed_t") or "", reverse=True)


def lines(mind, who=None):
    return ["- %s (%s; %s)" % (r["text"].rstrip("."), ago(r.get("t")) or "just now",
                               CAUSE.get(r.get("cause"), CAUSE["maybe"]))
            for r in recent(mind, who)[:2]]


def helped_on(mind, day):
    """How many things it did, on this day, that something good followed."""
    from .envelope import to_local
    n = 0
    for r in mind.live("effects"):
        dt = to_local(r.get("followed_t"), mind) if r.get("followed_t") else None
        if dt and dt.date() == day and r.get("effect") in ("better", "did it", "laughed"):
            n += 1
    return n
