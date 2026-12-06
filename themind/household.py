"""Knowing the family: who is whose, who is a child, who is a guest (v1.22, FORMAT.md 0.19).

A mind living in a home meets a household, not a list of people. "This is
my daughter Alice", "Alice is my sister", "my 8 year old son Leo": it keeps
who someone is to whom, in `people.json`, from their own words or from the
host. Three things follow:

- **Who's who.** When people are together, the reply knows how they are
  related ("Alice is Sam's daughter").
- **A child in the room changes things.** Someone the host marks as a
  child, or whose age was said and is under 18, gets gentleness, nothing
  frightening or adult, and no secrets kept from the people who look after
  them: a child can't put things off the record or make it forget (a grown
  up can), and how a child has seemed (upset, unwell) reaches their
  guardians. What a child said stays theirs, as everyone's does.
- **Guests.** Someone it has met on fewer than three different days is a
  guest, unless the host says otherwise.

All mechanical: the words people use, and the host's settings.
"""
import re

from .envelope import age_days, to_local

REL = (r"daughter|son|kid|child|baby|wife|husband|partner|fianc[eé]e?|mom|mum|mother|dad|"
       r"father|stepmom|stepdad|stepson|stepdaughter|sister|brother|grandma|grandpa|"
       r"grandmother|grandfather|granddaughter|grandson|niece|nephew|aunt|uncle|cousin|"
       r"friend|roommate|flatmate|neighbor|neighbour|girlfriend|boyfriend|nanny|babysitter|"
       r"carer|caregiver|nurse")
_NAME = r"([A-Z][a-z'À-ſ]+(?:-[A-Z][a-z'À-ſ]+)?)"
_AGE = r"(?:(\d{1,2})[- ](?i:years?)[- ](?i:old)\s+)?"
_MY = re.compile(r"\b(?i:my)\s+" + _AGE + r"(?:(?i:little|big|younger|older|eldest|"
                 r"youngest)\s+)?(?P<rel>(?i:" + REL + r"))\s+" + _NAME + r"\b")
_IS = re.compile(r"\b" + _NAME + r"\s+(?i:is)\s+(?i:my)\s+" + _AGE +
                 r"(?:(?i:little|big|younger|older|eldest|youngest)\s+)?(?P<rel>(?i:" + REL +
                 r"))\b")
_PARENT_OF = {"daughter", "son", "kid", "child", "baby", "stepson", "stepdaughter"}
GUEST_DAYS = 3


_NOT = {"Is", "Was", "Are", "Were", "Will", "Can", "Could", "Has", "Had", "Says", "Said", "And",
        "But", "Or", "So", "Who", "Here", "There", "Too", "Again", "Now", "Then"}


def _not_a_name(name):
    from .robot.adapters import NOT_NAMES
    return name in NOT_NAMES or name in _NOT or len(name) < 2


def heard(text, speaker_name=None):
    """[(name, relation, age or None)] said in these words: 'my daughter
    Alice' -> ('Alice', 'daughter', None)."""
    out = []
    text = str(text or "")
    for m in _MY.finditer(text):
        age, rel, name = m.group(1), m.group("rel").lower(), m.groups()[-1]
        if not _not_a_name(name) and name != speaker_name:
            out.append((name, rel, int(age) if age else None))
    for m in _IS.finditer(text):
        name, age, rel = m.group(1), m.group(2), m.group("rel").lower()
        if not _not_a_name(name) and name != speaker_name and \
                not any(o[0] == name for o in out):
            out.append((name, rel, int(age) if age else None))
    return out


def learn(mind, text, who=None):
    """Keep who someone is to the speaker, from their own words. Returns
    the names learned about."""
    speaker = mind.people.display(who) if who or mind.people.primary_name else None
    got = []
    for name, rel, age in heard(text, speaker):
        key = mind.people.resolve(name)
        fields = {"relation": {"of": who, "as": rel}}
        if age is not None:
            fields["age"] = age
            fields["child"] = age < 18
        if rel in _PARENT_OF:
            guardians = list(mind.people.entry(key).get("guardians") or [])
            if who not in guardians:
                guardians.append(who)
            fields["guardians"] = guardians
        mind.people.update(key, name=name, **fields)
        got.append(name)
    return got


def set_person(mind, name, relation=None, of=None, child=None, age=None, guardians=None,
               household=None):
    """The host says who someone is: `relation` ("daughter") of `of`
    (a name), a child or not, their age, who looks after them, and whether
    they live here."""
    key = mind.people.resolve(name)
    fields = {}
    if relation:
        fields["relation"] = {"of": mind.people.resolve(of) if of else None,
                              "as": str(relation).strip().lower()[:30]}
        if guardians is None and of and fields["relation"]["as"] in _PARENT_OF:
            guardians = [of]   # Sam's daughter: Sam looks after her, as when Sam says so (1.23)
    if age is not None:
        fields["age"] = int(age)
        if child is None:
            fields["child"] = int(age) < 18
    if child is not None:
        fields["child"] = bool(child)
    if guardians is not None:
        fields["guardians"] = [mind.people.resolve(g) for g in guardians]
    if household is not None:
        fields["household"] = bool(household)
    return mind.people.update(key, name=name, **fields)


# ── reading it ───────────────────────────────────────────────────────────────
def is_child(mind, key):
    return bool(mind.people.entry(key).get("child"))


def guardians_of(mind, key):
    return list(mind.people.entry(key).get("guardians") or [])


def children_of(mind, key):
    """Everyone whose guardians include `key`."""
    out = []
    for other in [None] + mind.people.others():
        if other != key and key in guardians_of(mind, other):
            out.append(other)
    return out


def days_seen(mind, key):
    """How many different days it has lived something with them."""
    from . import body
    days = set()
    for x in mind.live("experiences"):
        if body.visible(x, key) and x.get("with") and key in x["with"]:
            dt = to_local(x.get("t"), mind)
            if dt:
                days.add(dt.date())
    return len(days)


def is_guest(mind, key):
    entry = mind.people.entry(key)
    if entry.get("household") is not None:
        return not entry["household"]
    if key is None:
        return False   # the person it has always known lives here
    if entry.get("relation") or entry.get("guardians"):
        return False   # family
    return days_seen(mind, key) < GUEST_DAYS and int(entry.get("exchanges") or 0) < 20


_LIVES_WITH = {"wife", "husband", "partner", "fiance", "fiancee", "fiancé", "fiancée"} | _PARENT_OF


def lives_here(mind, key, _seen=None):
    """Does this person live here, for what only the household may ask (1.23.1)?
    The person it has always known; anyone the host marks `household`; and
    the partner or child of someone who lives here. Not a friend, a
    neighbour, a carer, or someone who has simply been around a lot: the
    host says so for them."""
    if key is None:
        return True
    entry = mind.people.entry(key)
    if entry.get("household") is not None:
        return bool(entry["household"])
    rel = entry.get("relation")
    seen = (_seen or set()) | {key}
    if isinstance(rel, dict) and rel.get("as") in _LIVES_WITH and rel.get("of") not in seen:
        return lives_here(mind, rel.get("of"), seen)
    return False


def describe(mind, key):
    """'Alice is Sam's daughter (8, a child)', or None."""
    entry = mind.people.entry(key)
    name = mind.people.display(key)
    rel = entry.get("relation")
    head = None
    if isinstance(rel, dict) and rel.get("as"):
        head = "%s is %s's %s" % (name, mind.people.display(rel.get("of")), rel["as"])
    if entry.get("child"):
        kid = "%s, a child" % entry["age"] if entry.get("age") else "a child"
        return "%s (%s)" % (head, kid) if head else "%s is %s" % (name, kid)
    return head


def lines(mind, keys):
    """Who's who among the people in `keys`, and who is a guest."""
    out = []
    for k in keys:
        d = describe(mind, k)
        if d:
            out.append("- %s." % d)
        elif is_guest(mind, k) and k is not None:
            out.append("- %s is a guest (you've met them only %s)." % (
                mind.people.display(k), "today" if days_seen(mind, k) <= 1 else "lately"))
    return out


def child_rules(mind, keys):
    """The lines for a child in the room, or []."""
    kids = [k for k in keys if is_child(mind, k)]
    if not kids:
        return []
    names = ", ".join(mind.people.display(k) for k in kids)
    carers = []
    for k in kids:
        for g in guardians_of(mind, k):
            n = mind.people.display(g)
            if n not in carers:
                carers.append(n)
    keep = (" Don't keep secrets from the grown-ups who look after them (%s): if asked to, say "
            "kindly that you can't." % ", ".join(carers)) if carers else \
        " Don't keep secrets from the grown-ups who look after them: if asked to, say kindly " \
        "that you can't."
    return ["%s %s a child. Keep everything gentle and right for their age: nothing "
            "frightening, nothing adult, and simple words.%s" % (
                names, "is" if len(kids) == 1 else "are", keep)]


def guardian_lines(mind, who, hours=12.0):
    """For someone who looks after a child: how the child has seemed
    lately, if upset. Never what the child said."""
    from .envelope import ago
    from .feelings import DISTRESS
    out = []
    for kid in children_of(mind, who):
        for x in reversed(mind.live("experiences")):
            a = x.get("affect")
            t = x.get("last_t") or x.get("t")
            if isinstance(a, dict) and a.get("who") == kid and a.get("label") in DISTRESS \
                    and age_days(t) * 24.0 <= hours:
                out.append("- %s %s %s, %s." % (
                    mind.people.display(kid),
                    "sounded" if a.get("source") == "voice" else "looked",
                    "like they were in pain" if a.get("label") == "in pain" else a.get("label"),
                    ago(t) or "earlier"))
                break
        for x in reversed(mind.live("experiences")):   # what they asked that wasn't safe (1.23)
            f = x.get("flag")
            t = x.get("last_t") or x.get("t")
            if isinstance(f, dict) and f.get("who") == kid and age_days(t) * 24.0 <= hours:
                out.append("- %s asked you to %s, and you said no (%s)." % (
                    mind.people.display(kid), f.get("asked"), ago(t) or "earlier"))
                break
    return out
