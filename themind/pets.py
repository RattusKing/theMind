"""The family's pets (v1.23, FORMAT.md 0.20).

Rex is part of the household too. A pet is never a person: it is never
someone who can hear, never spoken to as one, never counted as company.
But the mind knows them:

- **By name**, from the host (`pets` setting) or from how people talk:
  "our dog Rex", "Milo is my cat", "this is Rex, our dog".
- **Seen and heard as themselves**: a detector's "dog" becomes "I saw
  Rex." when the household has one dog; a sound classifier's "dog bark"
  becomes "I heard Rex barking.", a moment of no alarm at all.
- **Looked after**: someone "feeding the dog" or "walking Rex" (from an
  activity recognizer) is kept, and against the household's own days it
  notices when Rex hasn't been fed or walked by the usual time.
"""
import re

from .envelope import age_days, local_now, to_local, clock_words

KINDS = {"dog": "dog", "puppy": "dog", "cat": "cat", "kitten": "cat", "kitty": "cat",
         "rabbit": "rabbit", "bunny": "rabbit", "parrot": "parrot", "bird": "bird",
         "budgie": "bird", "hamster": "hamster", "guinea pig": "guinea pig", "fish": "fish",
         "tortoise": "tortoise", "turtle": "turtle", "horse": "horse", "pony": "horse"}
_K = r"(?P<kind>guinea pig|" + "|".join(k for k in KINDS if k != "guinea pig") + r")"
_N = r"(?P<name>[A-Z][a-z'À-ſ]+)"
_SAY = [re.compile(r"\b(?i:my|our|the)\s+" + _K.replace("(?P<kind>", "(?P<kind>(?i:") + r")\s+" + _N + r"\b"),
        re.compile(r"\b" + _N + r"\s+(?i:is)\s+(?i:my|our)\s+" + _K.replace("(?P<kind>", "(?P<kind>(?i:")
                   + r")\b"),
        re.compile(r"\b(?i:this is)\s+" + _N + r",?\s+(?i:my|our)\s+" + _K.replace(
            "(?P<kind>", "(?P<kind>(?i:") + r")\b")]
_CARE = re.compile(r"^(?P<act>feeding|feed|fed|walking|walk|letting\s+out|let\s+out)\s+"
                   r"(?:the\s+|our\s+|my\s+)?(?P<what>[\w' -]+?)(?:\s+out)?$", re.I)
CARE_KINDS = {"feeding": "fed", "walking": "walked", "letting out": "let out"}
LATE_HOURS = 2.0


def all_pets(mind):
    v = mind.manifest.setting("pets", []) or []
    return [p for p in v if isinstance(p, dict) and p.get("name")]


def add(mind, name, kind="dog"):
    name = " ".join(str(name).split())[:40]
    kind = KINDS.get(str(kind or "").lower().strip(), str(kind or "pet").lower().strip()[:20])
    pets = [p for p in all_pets(mind) if p["name"].lower() != name.lower()]
    pets.append({"name": name, "kind": kind})
    mind.manifest.set_setting("pets", pets)
    return pets


def learn(mind, text):
    """Pets named in what someone said. Returns the names learned."""
    from .household import _not_a_name
    got = []
    for pat in _SAY:
        for m in pat.finditer(str(text or "")):
            name, kind = m.group("name"), m.group("kind").lower()
            if _not_a_name(name) or any(p["name"] == name and p["kind"] == KINDS.get(kind)
                                        for p in all_pets(mind)):
                continue
            add(mind, name, kind)
            got.append(name)
    return got


def by_kind(mind, kind):
    """The household's one pet of this kind, or None (none, or more than one)."""
    kind = KINDS.get(str(kind or "").lower().strip())
    found = [p for p in all_pets(mind) if p.get("kind") == kind]
    return found[0] if len(found) == 1 else None


def named(mind, name):
    return next((p for p in all_pets(mind) if p["name"].lower() == str(name or "").lower()), None)


def seen_as(mind, label):
    """'dog' -> 'Rex', when the household has the one dog."""
    p = by_kind(mind, label)
    return p["name"] if p else None


def heard_as(mind, label):
    """'dog bark' -> ('I heard Rex barking.', 'Rex'), or None."""
    key = " ".join(str(label or "").lower().replace("_", " ").split())
    sounds = {"dog bark": ("dog", "barking"), "bark": ("dog", "barking"),
              "barking": ("dog", "barking"), "dog": ("dog", "barking"),
              "meow": ("cat", "meowing"), "cat meow": ("cat", "meowing"),
              "purr": ("cat", "purring"), "purring": ("cat", "purring")}
    if key not in sounds:
        return None
    kind, verb = sounds[key]
    p = by_kind(mind, kind)
    return ("I heard %s %s." % (p["name"], verb), p["name"]) if p else None


def care_label(label):
    """'Feeding_the_dog' -> 'feeding the dog': looking after a pet, in an
    activity recognizer's words, whichever pet it is (or None)."""
    text = " ".join(str(label or "").replace("_", " ").replace("-", " ").lower().split())[:60]
    return text if _CARE.match(text) else None


def care_activity(mind, label):
    """'feeding the dog' -> ('feeding', 'Rex'), or None."""
    m = _CARE.match(" ".join(str(label or "").split()))
    if not m:
        return None
    act = m.group("act").lower()
    act = "feeding" if act.startswith("fe") else "walking" if act.startswith("walk") else \
        "letting out"
    what = m.group("what").strip().lower()
    p = named(mind, what) or by_kind(mind, what)
    if p is None and what in ("pet", "pets", "animals"):
        ps = all_pets(mind)
        p = ps[0] if len(ps) == 1 else None
    return (act, p["name"]) if p else None


def notices(mind):
    """What hasn't been done for a pet today, against the household's days."""
    from .wellbeing import DAYS, MIN_DAYS
    out = []
    nowl = local_now(mind)
    h = nowl.hour + nowl.minute / 60.0
    for p in all_pets(mind):
        for act in ("feeding", "walking"):
            firsts, today = {}, False
            for x in mind.live("experiences"):
                a = x.get("activity")
                if not (isinstance(a, dict) and a.get("pet") == p["name"] and a.get("label") == act):
                    continue
                dt = to_local(x.get("t"), mind)
                if dt is None or age_days(x.get("t")) > DAYS:
                    continue
                if dt.date() == nowl.date():
                    today = True
                    continue
                hh = dt.hour + dt.minute / 60.0
                if dt.date() not in firsts or hh < firsts[dt.date()]:
                    firsts[dt.date()] = hh
            if today or len(firsts) < MIN_DAYS:
                continue
            usual = sorted(firsts.values())[len(firsts) // 2]
            if h < usual + LATE_HOURS:
                continue
            q = round(usual * 4) / 4.0
            by = nowl.replace(hour=int(q) % 24, minute=int(round((q % 1) * 60)) % 60)
            out.append("- %s hasn't been %s today; usually by about %s." % (
                p["name"], CARE_KINDS[act], clock_words(by)))
    return out


def lines(mind, incoming_text=None):
    """The pets worth mentioning now: named in what was said, or seen in the
    last hour."""
    out = []
    low = str(incoming_text or "").lower()
    for p in all_pets(mind):
        recent = any(p["name"] in (x.get("entities") or []) and
                     age_days(x.get("last_t") or x.get("t")) * 24.0 <= 1.0
                     for x in mind.live("experiences")[-60:])
        if p["name"].lower() in low or recent:
            out.append("- %s is the family's %s (an animal, not a person)." % (p["name"], p["kind"]))
    return out
