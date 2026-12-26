"""A model of the home: what is on, open or running, and for how long
(v1.25, FORMAT.md 0.22, `home.json`).

A person living in a house carries a quiet picture of it: the oven's on,
the back door's open, the kettle will be done in a minute. This keeps that
picture, mechanically, from what it is told and what its body reports:

- **States.** "I left the oven on." "I turned off the stove." "The back
  door is open." "I locked the front door." "I forgot to turn off the
  iron." Or the body says "The kettle is on.", or the host calls
  `mind.thing("oven", "on")` from a smart-home sensor. Only household
  things (an oven, a door, a tap, a light ...), never a guess at anything
  else. Off the record, or in a private room, nothing is kept.
- **How long things usually take.** Each time something goes on and then
  off, it learns how long that usually lasts, and predicts: "the kettle
  should be done in about a minute."
- **Noticing.** Something hot left on for an hour, water running for half
  an hour, the fridge open, a door open or unlocked at night, or anything
  on much longer than it usually is. Each is worth saying once, to someone
  who lives here, alone with them.

What it holds is how it last knew it: it may have changed since, and it
says so. Told only to the household, never in front of a guest or anyone
it doesn't recognize (whether the back door is unlocked is the
household's business).
"""
import os
import re

from .envelope import now_iso, age_days

HEAT = {"oven", "stove", "stovetop", "hob", "cooktop", "burner", "iron", "heater", "fireplace",
        "grill", "toaster", "fryer", "hotplate"}
WATER = {"tap", "taps", "faucet", "bath", "shower", "hose", "sprinkler", "sprinklers", "water"}
COLD = {"fridge", "freezer", "refrigerator"}
OPENINGS = {"door", "window", "gate", "garage"}
OTHER = {"kettle", "light", "lights", "lamp", "tv", "television", "fan", "radio", "music",
         "dishwasher", "washer", "dryer", "microwave", "computer", "laptop", "ac", "heating",
         "conditioning", "conditioner", "alarm", "machine", "maker", "blinds", "curtains"}
THINGS = HEAT | WATER | COLD | OPENINGS | OTHER

ACTIVE = ("on", "open", "unlocked")
_OPPOSITE = {"on": "off", "off": "on", "open": "closed", "closed": "open",
             "locked": "unlocked", "unlocked": "locked"}
_NORM = {"shut": "closed", "running": "on", "lit": "on", "opened": "open", "closed": "closed",
         "locked": "locked", "unlocked": "unlocked", "on": "on", "off": "off", "open": "open"}

HOT_MINUTES = 60.0        # something hot on this long is worth a word
WATER_MINUTES = 30.0      # water running this long
COLD_MINUTES = 10.0       # the fridge open this long
MIN_SAMPLES = 2           # how many times before it knows how long something takes
MAX_SAMPLES = 10

_T = r"(?P<thing>[a-z][a-z' ]{0,30}?)"
_STOP_AFTER = r"(?=\s*(?:[,.!;]|$)|\s+(?:and|but|so|because|before|after|for|in|at|behind|again|"\
              r"earlier|today|tonight|this|when|while|too)\b)"
_SAID = [
    # "I left the oven on", "Sam turned the heater off", "left the door open"
    (re.compile(r"\b(?:left|turned|switched|kept|put)\s+(?:the\s+|my\s+|our\s+|his\s+|her\s+)?"
                + _T + r"\s+(?P<state>on|off|open|running|unlocked)\b", re.I), None),
    # "I turned off the stove", "switched on the kettle"
    (re.compile(r"\b(?:turned|switched|shut)\s+(?P<state>on|off)\s+(?:the\s+|my\s+|our\s+)?"
                + _T + _STOP_AFTER, re.I), None),
    # "The back door is open", "the oven's still on"
    (re.compile(r"\bthe\s+" + _T + r"(?:\s+(?:is|was|are|were)|'s)\s+(?:still\s+|now\s+|already\s+|"
                r"left\s+)?(?P<state>on|off|open|closed|shut|locked|unlocked|running)\b", re.I), None),
    # "I locked the front door", "we closed the window"
    (re.compile(r"\b(?P<state>locked|unlocked|opened|closed|shut)\s+(?:the\s+|my\s+|our\s+)?"
                + _T + _STOP_AFTER, re.I), None),
    # "I forgot to turn off the iron", "forgot to lock the back door"
    (re.compile(r"\bforgot\s+to\s+(?:turn|switch|shut)\s+off\s+(?:the\s+|my\s+|our\s+)?"
                + _T + _STOP_AFTER, re.I), "on"),
    (re.compile(r"\bforgot\s+to\s+(?:turn|switch)\s+(?:the\s+|my\s+|our\s+)?" + _T + r"\s+off\b",
                re.I), "on"),
    (re.compile(r"\bforgot\s+to\s+lock\s+(?:the\s+|my\s+|our\s+)?" + _T + _STOP_AFTER, re.I),
     "unlocked"),
    (re.compile(r"\bforgot\s+to\s+(?:close|shut)\s+(?:the\s+|my\s+|our\s+)?" + _T + _STOP_AFTER,
                re.I), "open"),
]
_NOT_SAID = re.compile(r"\b(?:did\s*n'?t|did\s+not|have\s*n'?t|has\s*n'?t|never|if|whether|"
                       r"should|could|would|might|can\s+you|please)\b", re.I)


def _thing(raw):
    """'the kitchen light' -> 'kitchen light', or None if it isn't a household thing."""
    words = [w for w in re.findall(r"[a-z']+", str(raw or "").lower())
             if w not in ("the", "my", "our", "his", "her", "their", "a", "an")]
    if not words or len(words) > 3 or words[-1] not in THINGS:
        return None
    return " ".join(words)


def parse(text):
    """[(thing, state)] in what someone said, or what the body reported."""
    out = []
    for sentence in re.split(r"(?<=[.!?;])\s+|\s+(?:but|and\s+then)\s+", str(text or "")):
        if "?" in sentence or _NOT_SAID.search(sentence):
            continue
        for pat, fixed in _SAID:
            for m in pat.finditer(sentence):
                thing = _thing(m.group("thing"))
                state = fixed or _NORM.get(m.group("state").lower())
                if thing and state and all(t != thing for t, _s in out):
                    out.append((thing, state))
    return out


def _doc(mind):
    data = mind.home_doc.load(default={}) or {}
    if not isinstance(data, dict):
        data = {}
    for k in ("things", "durations", "told", "ids"):
        if not isinstance(data.get(k), dict):
            data[k] = {}
    return data


def kind_of(thing):
    last = thing.split()[-1]
    for name, group in (("hot", HEAT), ("water", WATER), ("cold", COLD), ("opening", OPENINGS)):
        if last in group:
            return name
    return "other"


def set_state(mind, thing, state, where=None, by=None, at=None):
    """Something is now on, off, open, closed, locked or unlocked. Returns
    the thing's entry, or None when nothing was kept."""
    from . import privacy
    from .people import norm_who
    name = _thing(thing)
    state = _NORM.get(str(state or "").lower().strip())
    if not name or not state:
        return None
    if privacy.off_record(mind) or (where and privacy.is_private(mind, where)):
        return None
    t = at or now_iso()
    data = _doc(mind)
    cur = data["things"].get(name)
    if cur and cur.get("state") == state:
        cur["checked_t"] = t
        mind.home_doc.save(data)
        return dict(cur)
    if cur and cur.get("state") in ACTIVE and state not in ACTIVE:   # it ended: how long it was
        mins = (age_days(cur.get("since")) - age_days(t)) * 1440.0
        if 0.2 <= mins <= 24 * 60:
            data["durations"][name] = ([round(mins, 1)] + list(
                data["durations"].get(name) or []))[:MAX_SAMPLES]
    entry = {"state": state, "since": t}
    if where:
        entry["where"] = norm_who(where)
    if by is not None:
        entry["by"] = by   # "" is the primary
    data["things"][name] = entry
    mind.home_doc.save(data)
    if cur and cur.get("state") != state:
        try:
            from . import effect
            effect.home_changed(mind, name, state)   # was it told, and did that do it? (1.26)
        except Exception:
            pass
    return dict(entry)


def forget(mind, who=None, since=None, topic_words=None):
    """What `who` told it about the house, forgotten when they ask: what
    they said since `since` (their last conversation), or about a thing
    whose name carries every one of `topic_words`. What the body or a sensor
    reported is no one's to forget. Returns how many were removed."""
    data = _doc(mind)
    by = who or ""
    gone = []
    for name, e in list(data["things"].items()):
        if e.get("by") != by:
            continue
        if since is not None and (e.get("since") or "") < since:
            continue
        if topic_words is not None:
            have = name.split()
            if not topic_words or not all(any(w == h or (len(w) >= 4 and len(h) >= 4
                                                         and w[:4] == h[:4]) for h in have)
                                          for w in topic_words):
                continue
        gone.append(name)
    for name in gone:
        data["things"].pop(name, None)
        for k in [k for k in data["told"] if k.split("|", 1)[0] == name]:
            data["told"].pop(k, None)
    if gone:
        mind.home_doc.save(data)
    return len(gone)


def heard(mind, text, who=None):
    """What someone who lives here said about the house. Returns [(thing, state)]."""
    from . import household
    if not household.lives_here(mind, who):
        return []
    got = []
    for thing, state in parse(text):
        if set_state(mind, thing, state, by=who or ""):
            got.append((thing, state))
    return got


def sensed(mind, text, where=None):
    """What the body reported ("The kettle is on."), kept the same way."""
    got = []
    for thing, state in parse(text):
        if set_state(mind, thing, state, where=where):
            got.append((thing, state))
    return got


def usual_minutes(mind, thing, data=None):
    """How long `thing` usually stays on (or open), in minutes, or None."""
    data = data or _doc(mind)
    xs = sorted(data["durations"].get(thing) or [])
    if len(xs) < MIN_SAMPLES:
        return None
    return xs[len(xs) // 2]


def _for(mins):
    mins = int(round(mins))
    if mins < 1:
        return "less than a minute"
    if mins < 90:
        return "%d minute%s" % (mins, "" if mins == 1 else "s")
    h = mins / 60.0
    return "%s hours" % (("%.1f" % h).rstrip("0").rstrip("."))


def state_of(mind, thing):
    """{"thing", "state", "since", "minutes", "where", "by", "usually",
    "expect"} for one thing, or None."""
    data = _doc(mind)
    name = _thing(thing)
    if not name:
        return None
    e = data["things"].get(name)
    if not e:
        return None
    mins = age_days(e.get("since")) * 1440.0
    usual = usual_minutes(mind, name, data) if e.get("state") in ACTIVE else None
    expect = None
    if usual is not None:
        left = usual - mins
        expect = ("should be done in about %s" % _for(left)) if left >= 0.5 else \
            ("on longer than usual (usually about %s)" % _for(usual))
    from .body import place_name
    return {"thing": name, "state": e.get("state"), "since": e.get("since"),
            "minutes": round(mins, 1), "where": place_name(mind, e["where"]) if e.get("where")
            else None, "by": mind.people.display(e["by"] or None) if "by" in e else None,
            "usually": usual, "expect": expect}


def everything(mind):
    """Every thing it knows the state of, newest first."""
    data = _doc(mind)
    names = sorted(data["things"], key=lambda n: data["things"][n].get("since") or "",
                   reverse=True)
    return [state_of(mind, n) for n in names]


def _night(mind):
    from . import quiet
    from .envelope import local_now
    if quiet.now_quiet(mind):
        return True
    if quiet.hours(mind):
        return False
    h = local_now(mind).hour
    return h >= 22 or h < 6


def notices(mind):
    """[{"key", "thing", "text", "level"}]: what's worth saying about the house now."""
    data = _doc(mind)
    out = []
    night = None
    for name, e in data["things"].items():
        st = e.get("state")
        if st not in ACTIVE:
            continue
        mins = age_days(e.get("since")) * 1440.0
        k = kind_of(name)
        text, level = None, "notice"
        usual = usual_minutes(mind, name, data)
        if k == "hot" and st == "on" and mins >= HOT_MINUTES:
            text, level = "The %s has been on for %s." % (name, _for(mins)), "safety"
        elif k == "water" and st == "on" and mins >= WATER_MINUTES:
            text, level = "The %s has been running for %s." % (name, _for(mins)), "safety"
        elif k == "cold" and st == "open" and mins >= COLD_MINUTES:
            text = "The %s has been open for %s." % (name, _for(mins))
        elif k == "opening" and st in ("open", "unlocked"):
            if night is None:
                night = _night(mind)
            if night:
                text, level = "The %s is %s, and it's night." % (
                    name, "still open" if st == "open" else "unlocked"), "safety"
        if text is None and usual is not None and mins >= 10.0 and \
                mins > max(2.0 * usual, usual + 10.0):
            text = "The %s has been %s for %s; usually it's about %s." % (
                name, st, _for(mins), _for(usual))
        if text:
            out.append({"key": "%s|%s" % (name, e.get("since")), "thing": name, "text": text,
                        "level": level})
    try:
        from . import garden
        out += garden.notices(mind)   # the roses could do with water (1.31)
    except Exception:
        pass
    return sorted(out, key=lambda n: n["level"] != "safety")


def lines(mind, who=None, incoming_text=None, company=None):
    """Context lines about the house: what's worth saying, and anything the
    message asks about."""
    from .procedures import household_only
    from .envelope import ago
    if not household_only(mind, who, company):
        return []
    out = ["- %s" % n["text"] for n in notices(mind)]
    said = set(re.findall(r"[a-z']+", str(incoming_text or "").lower()))
    if said:
        for s in everything(mind):
            words = s["thing"].split()
            if words[-1] not in said and not (words[-1] == "tv" and "television" in said):
                continue
            if len(words) > 1 and not any(w in said for w in words[:-1]) and \
                    sum(1 for x in everything(mind) if x["thing"].split()[-1] == words[-1]) > 1:
                continue   # "the door": which one? only the ones it names
            bits = ["%s%s" % (s["state"], ", since %s" % (ago(s["since"]) or "just now"))]
            if s.get("where"):
                bits.append("in the %s" % s["where"])
            if s.get("by"):
                bits.append("%s said so" % s["by"])
            if s.get("expect"):
                bits.append(s["expect"])
            line = "- The %s: %s." % (s["thing"], "; ".join(bits))
            if line not in out:
                out.append(line)
    return out[:6]


def offer(mind, present_keys, strangers=False, messages=None):
    """One thing about the house worth saying to the one person here, once:
    {"id", "text", "kind": "home", "who", "thing", "messages"}, or None."""
    from . import conduct, household
    from .inject import build_context
    keys = list(present_keys or [])
    if strangers or len(keys) != 1 or conduct.hushed(mind):
        return None
    key = keys[0]
    if not household.lives_here(mind, key) or household.is_child(mind, key):
        return None
    data = _doc(mind)
    fresh = [n for n in notices(mind) if n["key"] not in data["told"]]
    if not fresh:
        return None
    n = fresh[0]
    tag = os.urandom(3).hex()
    data["told"][n["key"]] = now_iso()   # offered: once, said or not
    for old in sorted(data["told"], key=lambda k: data["told"][k])[:-100]:
        data["told"].pop(old, None)
    data["ids"][tag] = n["text"]
    for old in list(data["ids"])[:-50]:
        data["ids"].pop(old, None)
    mind.home_doc.save(data)
    name = mind.people.display(key) if key or mind.people.primary_name else "them"
    msgs = [dict(m) for m in (messages or [])]
    try:
        ctx = build_context(mind, None, mind.budget_tokens, who=key, company=None)
    except Exception:
        ctx = ""
    extra = (ctx + "\n\n" if ctx else "") + (
        "[SOMETHING ABOUT THE HOUSE: %s Tell %s, simply and calmly, in a sentence; it may "
        "have changed since you last knew, so say it as what you last knew.]" % (n["text"], name))
    for m in msgs:
        if m.get("role") == "system" and isinstance(m.get("content"), str):
            m["content"] = m["content"] + "\n\n" + extra
            break
    else:
        msgs = [{"role": "system", "content": extra}] + msgs
    msgs.append({"role": "user", "content": "(You noticed something about the house.)"})
    return {"id": "hm_%s_%s" % (tag, key or ""), "text": "Tell %s: %s" % (name, n["text"]),
            "kind": "home", "who": name, "thing": n["thing"], "level": n["level"],
            "messages": msgs}


def told(mind, rec_id, text):
    """It said it: a moment lived with them."""
    from . import body
    parts = str(rec_id or "").split("_", 2)
    if len(parts) < 3 or parts[0] != "hm" or not (text or "").strip():
        return False
    what = _doc(mind)["ids"].get(parts[1])
    if not what:
        return False
    key = parts[2] or None
    name = mind.people.display(key) if key or mind.people.primary_name else None
    rid = body.experience(mind, "I told %s: %s" % (name or "them", what[0].lower() + what[1:]),
                          kind="did", present=[name] if name else None, source="self")
    thing = next((t for t in sorted(_doc(mind)["things"], key=len, reverse=True)
                  if t in what.lower()), None)
    if thing:
        from . import effect   # does anything come of it? (1.26)
        effect.did(mind, "tell", key, "I told %s %s" % (name or "them",
                                                        what[0].lower() + what[1:].rstrip(".")),
                   about=thing, ref=rid)
    return bool(rid)
