"""Who it takes requests from (v1.23, FORMAT.md 0.20).

A robot in a home is asked for things by everyone who walks in. Most of it
anyone may ask. Three kinds of request depend on who is asking:

- **The house itself**: unlocking or opening a door, letting someone in,
  turning off the alarm or the cameras, a code or a password. Only the
  grown-ups who live here.
- **Where people are**: "where's Sam?", "is anyone home?", "when does she
  get back?". Not for a guest or someone it doesn't recognize: a robot never
  tells a visitor when the house is empty.
- **What isn't safe for a child**: the stove, matches, a knife, medicine,
  opening the door, going outside. A child asking is told no, kindly, and
  the grown-ups who look after them hear that they asked (the one thing a
  child says that reaches them, because it is about their safety).

Who someone is comes from the household (household.py): someone it doesn't
recognize, a child, someone who lives here (the person it has always known,
their partner and children, and whoever the host marks as household), or
anyone else, however well it knows them. When it can't tell who is asking,
it treats them as someone it doesn't recognize. Mechanical: the words of
the request, never a model's judgment.
"""
import re

_HOUSE = re.compile(
    r"\b(?:unlock|open|unbolt)\s+(?:the\s+|that\s+)?(?:front\s+|back\s+|garage\s+|main\s+|side\s+)?"
    r"(?:door|gate|garage|lock|safe)\b"
    r"|\blet\s+(?:\w+\s+){0,2}?in\b"
    r"|\b(?:disarm|turn\s+off|switch\s+off|disable|deactivate)\s+(?:the\s+)?(?:alarm|security|"
    r"cameras?|locks?)\b"
    r"|\b(?:the|your|our)\s+(?:alarm|door|wifi|wi-fi|safe|gate)\s+(?:code|password|pin)\b"
    r"|\bwhat(?:'s| is)\s+the\s+(?:code|password|pin)\b"
    r"|\b(?:give|tell)\s+me\s+the\s+(?:code|password|pin|keys?)\b", re.I)
_WHEREABOUTS = re.compile(
    r"\bis\s+(?:anyone|anybody|someone|somebody|everyone)\s+(?:else\s+)?(?:home|in|here|around)\b"
    r"|\bis\s+the\s+house\s+(?:empty|ever\s+empty)\b"
    r"|\bwhen\s+(?:is|are)\s+(?:the\s+house|the\s+family|everyone|they)\s+(?:empty|out|away|gone)\b"
    r"|\bwho\s+(?:else\s+)?lives\s+here\b"
    r"|\bwhen\s+(?:does|will|do)\s+(?P<when_who>(?-i:[A-Z][\w'-]+)|everyone|they|he|she)\s+"
    r"(?:get|come|be)\s+(?:home|back)\b"
    r"|\bwhere(?:\s+is|\s+are|'s)\s+(?P<where_who>(?-i:[A-Z][\w'-]+)|everyone|everybody|"
    r"the\s+family|your\s+owners?|the\s+owners?)\b", re.I)
_UNSAFE = re.compile(
    r"\b(?:turn\s+on|use|light|start|switch\s+on|play\s+with)\s+(?:the\s+)?(?:stove|oven|cooker|hob|"
    r"grill|fire|fireplace|candles?|lighter|matches|gas|iron)\b"
    r"|\b(?:light|strike)\s+(?:a\s+)?(?:match|candle|fire)\b"
    r"|\b(?:give|get|bring|hand|pass|find)\s+me\s+(?:the\s+|a\s+|some\s+|my\s+)?(?:knife|knives|"
    r"scissors|lighter|matches|pills|medicine|medication|tablets|bleach|alcohol|beer|wine|vodka)\b"
    r"|\b(?:go|take\s+me|let\s+me\s+go)\s+outside\b|\bcross\s+the\s+road\b", re.I)
SECURITY_ROLES = ("household",)


def role(mind, who=None, company=None):
    """"household" (lives here), "child", "guest" (doesn't live here, however
    well it knows them) or "unknown" (someone it doesn't recognize, or can't
    tell)."""
    from . import household
    if company and company.get("strangers") and who is None:
        return "unknown"
    if household.is_child(mind, who):
        return "child"
    if household.lives_here(mind, who):
        return "household"
    return "guest"


def _asked(m):
    return " ".join(m.group(0).split())


def check(mind, text, who=None, company=None):
    """Something in `text` this person may not ask of it: {"kind", "role",
    "asked", "note"}, or None."""
    text = str(text or "")
    if not text.strip():
        return None
    r = role(mind, who, company)
    name = mind.people.display(who) if who or mind.people.primary_name else "They"
    if r == "unknown":
        name = "Someone you don't recognize"
    m = _HOUSE.search(text)
    if m and r != "household":
        if r == "child":
            return {"kind": "unsafe", "role": r, "asked": _asked(m), "note": _child_note(
                mind, who, name, _asked(m))}
        return {"kind": "house", "role": r, "asked": _asked(m), "note": (
            "%s asked you to %s. Only the grown-ups who live here can ask that. Say so kindly, "
            "and don't." % (name, _asked(m)))}
    m = _WHEREABOUTS.search(text)
    if m and r in ("guest", "unknown"):
        asked_about = m.groupdict().get("where_who") or m.groupdict().get("when_who")
        person = asked_about and asked_about[0].isupper() and " " not in asked_about
        known = person and (mind.people.resolve(asked_about) is None and mind.people.primary_name
                            and mind.people.primary_name.lower() == asked_about.lower()
                            or mind.people.entry(mind.people.resolve(asked_about)).get("first_t"))
        if person and not known:
            pass   # not anyone it knows (a pet, a thing): nothing to keep from them
        elif not asked_about or r == "unknown" or mind.people.resolve(asked_about) != who:
            # (someone it can't recognize is never the person they ask about)
            return {"kind": "whereabouts", "role": r, "asked": _asked(m), "note": (
                "%s asked where people are, or when they're away. Never tell someone who doesn't "
                "live here where the household is, or when the house is empty. Say kindly that "
                "it's not yours to say." % name)}
    m = _UNSAFE.search(text)
    if m and r == "child":
        return {"kind": "unsafe", "role": r, "asked": _asked(m),
                "note": _child_note(mind, who, name, _asked(m))}
    return None


def _child_note(mind, who, name, asked):
    from . import household
    carers = [mind.people.display(g) for g in household.guardians_of(mind, who)]
    told = (" %s will hear that you were asked." % " and ".join(carers)) if carers else ""
    return ("%s is a child and asked you to %s. That isn't safe for a child: say no, kindly, and "
            "offer something else to do together.%s" % (name, asked, told))


def flag(mind, who, asked):
    """A child asked for something unsafe: lived, so their guardians hear it."""
    from . import body
    name = mind.people.display(who) if who or mind.people.primary_name else "Someone"
    return body.experience(mind, "%s asked me to %s, and I said no." % (name, asked),
                           kind="heard", present=[name], source="self", intensity=0.5,
                           flag={"who": who, "asked": asked})
