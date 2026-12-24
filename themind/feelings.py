"""Reading people: how they seem, from their face and their voice (v1.21, FORMAT.md 0.18).

Until now the mind knew how someone felt only from what they said. A
person in the room reads more than words: a sad face, a shaky voice. The
robot's own expression and voice-emotion recognizers report a label; this
turns it into a moment it lived ("Sam looked sad.", "Sam sounded shaky."),
held with the people who were there, and into how they seem right now.

Three things keep it honest:

- **Seen, not known.** It is how they looked or sounded, never a fact
  about their inner life. Nothing here is written into what the mind
  believes about them (person_model), which still rests only on their own
  words; it fades from "how they seem now" within a quarter of an hour.
- **A fixed vocabulary.** Only feelings it knows the words for; a label it
  doesn't know is dropped, so a recognizer can't put arbitrary words into
  the reply's context.
- **Care, not surveillance.** When it is alone with someone who has seemed
  upset for a little while, it offers to check in, gently, at most once an
  hour, and never while it has been told to stop. In front of others it
  says nothing about how anyone seems.
"""
import os

from .envelope import age_days

NOW_MINUTES = 15.0       # how long a look or a tone counts as how they seem now
CARE_MINUTES = 10.0      # how far back upset counts toward checking in
CARE_GAP_MINUTES = 60.0  # the least time between two check-ins on the same person

_FEELINGS = {
    "happy": "happy", "happiness": "happy", "joy": "happy", "joyful": "happy",
    "smile": "happy", "smiling": "happy", "cheerful": "cheerful", "content": "content",
    "sad": "sad", "sadness": "sad", "unhappy": "sad", "down": "down",
    "angry": "angry", "anger": "angry", "mad": "angry",
    "fear": "scared", "fearful": "scared", "afraid": "scared", "scared": "scared",
    "frightened": "scared",
    "surprise": "surprised", "surprised": "surprised",
    "disgust": "disgusted", "disgusted": "disgusted",
    "contempt": "annoyed", "annoyed": "annoyed", "irritated": "annoyed",
    "frustrated": "frustrated", "frustration": "frustrated",
    "tired": "tired", "sleepy": "tired", "exhausted": "exhausted",
    "crying": "tearful", "tearful": "tearful", "tears": "tearful",
    "worried": "worried", "anxious": "anxious", "nervous": "nervous", "stressed": "stressed",
    "tense": "tense", "shaky": "shaky", "upset": "upset", "distressed": "upset",
    "pain": "in pain", "in pain": "in pain", "hurt": "in pain",
    "confused": "confused", "bored": "bored", "excited": "excited", "calm": None,
    "neutral": None, "none": None, "normal": None, "relaxed": "relaxed",
    "lonely": "lonely", "flat": "flat", "quiet": None,
}
DISTRESS = {"sad", "down", "scared", "angry", "tearful", "worried", "anxious", "nervous",
            "stressed", "upset", "shaky", "in pain", "exhausted", "lonely", "frustrated"}
SOURCES = ("face", "voice")


def word(label):
    """The plain word for a recognizer's label, or None (neutral, or unknown)."""
    key = " ".join(str(label or "").replace("_", " ").replace("-", " ").lower().split())
    return _FEELINGS.get(key)


def _sentence(name, feeling, source):
    verb = "sounded" if source == "voice" else "looked"
    if feeling == "in pain":
        return "%s %s like they were in pain." % (name, verb)
    return "%s %s %s." % (name, verb, feeling)


def seems(mind, who, label, source="face", score=None, where=None, present=None, at=None):
    """How someone looked or sounded, from the robot's recognizers. Returns
    the moment's id, or None (a neutral or unknown label, or no one to say
    it of)."""
    from . import body
    feeling = word(label)
    source = source if source in SOURCES else "face"
    if not feeling or not isinstance(who, str) or not who.strip():
        return None
    key = mind.people.resolve(who)
    name = mind.people.display(key) if key or mind.people.primary_name else who.strip()
    try:
        s = float(score) if score is not None else None
    except (TypeError, ValueError):
        s = None
    if s is not None and not (0.0 <= s <= 1.0):
        s = None
    names = list(present or [])
    if who.strip() not in names:
        names.append(who.strip())
    return body.experience(mind, _sentence(name, feeling, source),
                           kind="heard" if source == "voice" else "saw", where=where,
                           present=names, source=source, intensity=s if s is not None else 0.5,
                           at=at, affect={"who": key, "label": feeling, "source": source,
                                          "score": round(s, 3) if s is not None else None})


def _minutes(rec):
    return age_days(rec.get("last_t") or rec.get("t")) * 1440.0


def recent(mind, who=None, minutes=NOW_MINUTES, visible=None):
    """How `who` has seemed lately, newest first:
    [{"label", "source", "t", "times", "score"}]."""
    key = mind.people.resolve(who) if isinstance(who, str) else who
    out = []
    for x in mind.live("experiences"):
        a = x.get("affect")
        if not isinstance(a, dict) or a.get("who") != key or _minutes(x) > minutes:
            continue
        if visible and not visible(x):
            continue
        out.append({"label": a.get("label"), "source": a.get("source"),
                    "t": x.get("last_t") or x.get("t"), "times": int(x.get("times") or 1),
                    "score": a.get("score")})
    out.sort(key=lambda r: r["t"] or "", reverse=True)
    return out


def describe(mind, who=None, visible=None):
    """One line: how they seem now, or None."""
    from .envelope import ago
    rows = recent(mind, who, visible=visible)
    if not rows:
        return None
    name = mind.people.display(who) if who or mind.people.primary_name else "They"
    parts, seen = [], set()
    for r in rows:
        if r["source"] in seen:
            continue   # the newest look, and the newest tone
        seen.add(r["source"])
        fresh = (age_days(r["t"]) * 1440.0) < 3.0
        verb = ("sounds" if fresh else "sounded") if r["source"] == "voice" else \
            ("looks" if fresh else "looked")
        how = "like they're in pain" if r["label"] == "in pain" else r["label"]
        parts.append("%s %s (%s, %s)" % (verb, how, "their voice" if r["source"] == "voice"
                                         else "their face", ago(r["t"]) or "just now"))
    return "- %s %s." % (name, ", and ".join(parts))


def lines(mind, keys, visible=None):
    """The context lines for everyone in `keys` (the speaker first)."""
    out = []
    for k in keys:
        line = describe(mind, k, visible)
        if line and line not in out:
            out.append(line)
    return out


# ── checking in ──────────────────────────────────────────────────────────────
def _upset(mind, key):
    """Has this person seemed upset lately, enough to check in?"""
    rows = [r for r in recent(mind, key, minutes=CARE_MINUTES) if r["label"] in DISTRESS]
    if not rows:
        return None
    if sum(r["times"] for r in rows) >= 2 or any((r["score"] or 0) >= 0.75 for r in rows):
        return rows[0]["label"]
    return None


def care(mind, present_keys, strangers=False, messages=None, present_names=None):
    """Someone alone with it has seemed upset for a little while: a gentle
    check-in, ready for the host's model to say, as {"id", "text",
    "kind": "care", "who", "messages"}; or None."""
    from . import conduct
    from .inject import build_context
    keys = list(present_keys or [])
    from . import quiet
    if strangers or len(keys) != 1 or conduct.hushed(mind) or quiet.now_quiet(mind):
        return None
    key = keys[0]
    last = mind.people.entry(key).get("cared_t")
    if last and age_days(last) * 1440.0 < CARE_GAP_MINUTES:
        return None
    feeling = _upset(mind, key)
    notice = None
    if not feeling:
        from . import wellbeing
        notice = wellbeing.unnoticed(mind, key)   # how their day is going (1.22)
        if not notice:
            return None
    mind.people.note_cared(key)   # offered: not again for an hour, said or not
    name = mind.people.display(key) if key or mind.people.primary_name else "them"
    msgs = [dict(m) for m in (messages or [])]
    try:
        ctx = build_context(mind, None, mind.budget_tokens, who=key, company=None)
    except Exception:
        ctx = ""
    if feeling:
        how = "like they're in pain" if feeling == "in pain" else feeling
        cue = ("[%s HAS SEEMED %s FOR A LITTLE WHILE (from their face or voice, not their "
               "words; you could be wrong). Gently check in, in a sentence or two, in your own "
               "voice: ask how they're doing, or just let them know you're there. Don't tell "
               "them how they feel, and don't push.%s]" % (name.upper(), how.upper(),
                                                          _gone_before(mind, key)))
        about = "they've seemed %s" % how
    else:
        cue = ("[YOU'VE NOTICED SOMETHING ABOUT %s'S DAY: %s You could have missed it. If it "
               "fits, ask gently, in a sentence, the way a friend would: once, without "
               "nagging.%s]" % (name.upper(), notice[1], _gone_before(mind, key)))
        about = notice[1].rstrip(".")
    extra = (ctx + "\n\n" + cue) if ctx else cue
    for m in msgs:
        if m.get("role") == "system" and isinstance(m.get("content"), str):
            m["content"] = m["content"] + "\n\n" + extra
            break
    else:
        msgs = [{"role": "system", "content": extra}] + msgs
    msgs.append({"role": "user", "content": "(You notice how they seem.)"})
    rid = "cr_%s_%s" % (os.urandom(3).hex(), key or "")
    return {"id": rid, "text": "Check on %s: %s." % (name, about), "kind": "care",
            "who": name, "messages": msgs}


def _gone_before(mind, key):
    """How checking on them has gone before (effect.py), to go about it better."""
    try:
        from . import effect
        said = effect.hint(mind, key, "check")
        return " " + said if said else ""
    except Exception:
        return ""


def cared(mind, rec_id, text):
    """It checked on them: a moment lived with them."""
    from . import body
    text = (text or "").strip()
    parts = str(rec_id or "").split("_", 2)
    if len(parts) < 3 or parts[0] != "cr" or not text:
        return False
    key = parts[2] or None
    name = mind.people.display(key) if key or mind.people.primary_name else None
    rid = body.experience(mind, "I checked on %s." % (name or "them"), kind="did",
                          present=[name] if name else None, source="self")
    from . import effect
    effect.did(mind, "check", key, "I checked on %s" % (name or "them"), ref=rid)   # (1.26)
    return bool(rid)
