"""Errands for someone (v1.31, FORMAT.md 0.28).

"Can you get some milk?" names no place. "Get Grandma her medicine" names a
person and not where. "Take this soup to Mrs. Lee" is a thing to hand over, to
one person and nobody else. This reads what was asked, in the words people
use, and works out where it means:

- **Which place has it.** What a person said is there (`allow_outside(...,
  has=["milk"])`), then where it got one before, then what that kind of place
  sells. Two that would do: it asks which. Seen at home in the last day: it
  isn't a trip at all.
- **Whom it's for.** Kept with the trip, told to whoever sent it, handed to
  them and nobody else (`outings.py`).
- **Not people.** Fetching a child from school, or being the one who holds
  the dog's lead, is a grown-up's to do. It says so, and offers to come along.

Only words and what it holds. No model is asked, and nothing here moves:
what comes out is only ever an ask.
"""
import re

from . import freedom

# What kinds of places sell, for when nobody has said what theirs has.
KINDS = {
    "store": ("store shop supermarket grocery grocer grocers market mart minimart",
              "milk bread egg butter cheese yogurt yoghurt cream juice water coffee tea sugar salt pepper flour "
              "rice pasta cereal oats fruit apple banana orange lemon lime grape berry tomato potato onion "
              "garlic carrot lettuce salad vegetable veg cucumber mushroom chicken meat beef ham bacon sausage "
              "fish soup sauce ketchup oil vinegar honey jam snack cracker cookie biscuit chip crisp candy "
              "chocolate ice-cream soda food grocery nappy diaper wipe tissue soap shampoo toothpaste detergent "
              "sponge foil napkin battery candle ice"),
    "pharmacy": ("pharmacy chemist chemists drugstore",
                 "medicine medication med pill tablet prescription painkiller aspirin ibuprofen paracetamol "
                 "inhaler plaster bandage band-aid ointment vitamin insulin antihistamine syrup"),
    "bakery": ("bakery baker bakers", "bread loaf roll bun cake pastry croissant bagel baguette pie muffin"),
    "post office": ("post-office mailbox postbox", "stamp envelope"),
    "library": ("library", "book"),
    "hardware store": ("hardware", "nail screw paint bulb lightbulb tape glue hammer hook hinge washer"),
    "garden center": ("nursery garden-center garden-centre", "seed seedling compost soil mulch pot bulb"),
    "florist": ("florist florists", "flower bouquet rose tulip"),
    "pet shop": ("pet-shop pet-store vet vets", "kibble leash treat"),
    "cafe": ("cafe coffee-shop", "latte cappuccino espresso sandwich"),
}
# Somewhere to go that isn't a room, for a place nobody has shown it the way to.
FAR = ("park", "school", "beach", "playground", "church", "gym", "station", "bank", "hospital", "clinic",
       "museum", "lake", "river", "woods", "forest", "town", "mall", "restaurant", "deli", "butcher",
       "launderette", "laundromat", "dry cleaner", "corner shop", "corner store", "community garden", "village",
       "neighbou?rs?")
MEDICINE = re.compile(r"\b(?:medic\w*|meds?|pills?|tablets?|prescriptions?|painkillers?|aspirin|ibuprofen|"
                      r"paracetamol|inhalers?|insulin|syrup|antibiotics?|antihistamines?)\b", re.I)
# handed over only to someone its body recognizes, whoever they say they are
SURE = re.compile(MEDICINE.pattern + r"|\b(?:keys?|cash|money|wallets?|purses?|(?:bank|credit|debit)\s+cards?|passports?|"
                  r"documents?|papers|cheque\s*books?|check\s*books?|jewel\w*|necklaces?)\b", re.I)
SEEN_HOURS = 24.0       # seen at home this lately: it's here, not at the store

_DET = r"(?:this|that|these|those|the|an|a|some|any|my|our|her|his|their|your|more|another|both)"
_FAMILY = (r"(?:my\s+|our\s+|your\s+)?(?:grand(?:ma|pa|mother|father|dad|mum|mom)|granny|nan|nana|gran|mom|mum|mama|"
           r"dad|papa|auntie|aunt\s+\w+|uncle\s+\w+)")
_TITLED = r"(?:mr|mrs|ms|miss|mx|dr)\s+[a-z][\w'-]*[a-z]"
_BACK = r"(?:over\s+|back\s+|round\s+|around\s+|off\s+|down\s+|across\s+|next\s+door\s+)*"
_SOFT = re.compile(r"[\s,]+(?:please|thanks|thank\s+you|(?:right\s+)?now|today|tonight|tomorrow|later|for\s+(?:me|us)|when\s+you\s+(?:can|"
                   r"have\s+\w+|get\s+\w+)|if\s+you\s+(?:can|could|like|want)|as\s+well|too|again|then)\b.*$", re.I)
_CUT = re.compile(r"\s+(?:before|because|so|when|while|if|but|or\s+else|by|until|after|who|which|that\s+(?:i|we|she|he|they))\b.*$",
                  re.I)
_GET = r"(?:go\s+(?:and\s+)?)?(?:get|buy|fetch|grab|pick\s+up|bring\s+back|bring)"
_TAKE = r"(?:take|bring|carry|deliver|run|drop\s+off|drop|return|give|hand)"
_NEAR = re.compile(r"^\s+(?P<near>(?:on|at|in|by|near|next\s+to|opposite|behind)\s+(?!the\s+way\b|my\s+own\b|time\b|your\b|a\s+(?:minute|bit|"
                   r"while)\b)[A-Za-z0-9][^.?!,;]{2,60})", re.I)
_WAY = re.compile(r"\b(?:find|look\s+up|work\s+out|learn|get|look\s+for)\s+(?:out\s+)?(?:me\s+)?(?:the\s+|a\s+)?(?:way|directions?|route|map)\s+"
                  r"(?:there\s+|over\s+)?(?:to|for)\s+(?P<to>[^.?!,;]{2,70})", re.I)


def _plain(text):
    """Quotes made straight, and "Mrs." without the full stop that isn't one."""
    text = " ".join(str(text or "").replace("’", "'").split())
    return re.sub(r"\b(mr|mrs|ms|mx|dr)\.(?=\s)", r"\1", text, flags=re.I)


def _one(w):
    from .body import _one as one
    return one(w.lower())


def _words(text):
    return [_one(w) for w in re.findall(r"[A-Za-z][\w'-]*", str(text or ""))]


def _strip(text):
    out = " ".join(str(text or "").split()).strip(" ,.!?")
    while re.match(r"^%s\s+" % _DET, out, re.I):
        out = re.sub(r"^%s\s+" % _DET, "", out, count=1, flags=re.I)
    return re.sub(r"^(?:couple|few|bit|lot|bunch)\s+(?:of\s+)?", "", out, flags=re.I).strip()


def _things(raw):
    """"some milk, two loaves of bread and a cake" -> the things, bare."""
    raw = _CUT.sub("", _SOFT.sub("", str(raw or "")))
    out = [_strip(x) for x in re.split(r",|\band\b|\bplus\b|&", raw)]
    return [x for x in out if x and len(x.split()) <= 6][:10]


# ── people ───────────────────────────────────────────────────────────────────
def _names(mind):
    """Everyone it could be told to go to or get something for, as held."""
    out = {}
    for r in freedom.routes(mind).values():
        for p in r.get("people") or []:
            out[p.lower()] = p
    try:
        data = mind.people.load()
        for n in [data["primary"].get("name")] + [e.get("name") or k for k, e in data["others"].items()]:
            if n and len(str(n)) > 1:
                out.setdefault(str(n).lower(), str(n))
    except Exception:
        pass
    return out


def _who_pattern(mind):
    from . import pets
    known = sorted({re.escape(_plain(n)) for n in list(_names(mind)) + [p["name"] for p in pets.all_pets(mind)]},
                   key=len, reverse=True)
    return "(?:%s)" % "|".join(known + [_TITLED, _FAMILY])


def person(mind, said):
    """The name as it holds it ("mrs lee" -> "Mrs. Lee"), or as it was said."""
    said = re.sub(r"^(?:my|our|your)\s+", "", " ".join(str(said or "").split()), flags=re.I)
    k = freedom.key(said)
    held = next((v for v in _names(mind).values() if freedom.key(v) == k), None)
    if held:
        return held
    return " ".join(w[:1].upper() + w[1:] for w in said.split())


def same_person(mind, a, b):
    if not a or not b:
        return False
    if freedom.key(a) == freedom.key(b):
        return True
    ka, kb = mind.people.resolve(a), mind.people.resolve(b)
    return ka is not None and ka == kb


def _their_place(mind, name):
    """The route to where this person lives, by key, or None."""
    for k, r in freedom.routes(mind).items():
        if any(same_person(mind, p, name) for p in r.get("people") or []) or \
                re.sub(r"\s+(?:s|house|home|place|flat|door)\b", "", k) == freedom.key(name):
            return k
    return None


def _nobodys_errand(mind, thing):
    """A child, or a pet: not a thing to be fetched or taken."""
    from . import household, pets
    name = re.sub(r"'s\b", "", _strip(thing))
    if pets.named(mind, name) or re.match(r"^(?:dogs?|puppy|cats?|kitten)$", name, re.I):
        return "pet"
    k = mind.people.resolve(name)
    if name.lower() in _names(mind) and k is not None and household.is_child(mind, k) or \
            re.match(r"^(?:kids?|children|child|baby|boys?|girls?|son|daughter)$", name, re.I):
        return "child"
    return None


# ── places ───────────────────────────────────────────────────────────────────
def kind_of(name):
    """What kind of place this is, by its name, or None."""
    text = " " + freedom.key(name) + " "
    hits = [k for k, (names, _g) in KINDS.items() if " " + k + " " in text or
            any(" " + n.replace("-", " ") + " " in text for n in names.split())]
    return max(hits, key=len) if hits else None   # "hardware store" before "store"


def _has(route, item):
    want = set(_words(item))
    return any(h and set(_words(h)) <= want or want <= set(_words(h)) for h in route.get("has") or [])


def _got_there(mind, k, item):
    want = set(_words(item))
    return any(set(_words(g)) == want for r in mind.live("outings")[-60:] if r.get("key") == k
               for g in r.get("got") or [])


def _sells(kind, item):
    goods = KINDS[kind][1].split() if kind in KINDS else ()
    return any(w in goods for w in _words(item))


def is_goods(item):
    return any(_sells(k, item) for k in KINDS)


def places_for(mind, items):
    """The routes that would do for these things, best kind of reason only."""
    from . import outings
    best, out = 0, []
    for k, r in freedom.routes(mind).items():
        if r.get("people"):
            continue   # someone's home isn't a shop
        kind = kind_of(r["name"])
        score = sum(4 if _has(r, i) else 3 if _got_there(mind, k, i) else
                    2 if kind and kind != "store" and _sells(kind, i) else
                    1 if kind and _sells(kind, i) else 0 for i in items)
        if score > best:
            best, out = score, [k]
        elif score and score == best:
            out.append(k)
    if len(out) > 1:   # the one it always goes to, when there is one
        been = sorted(((outings.usual(mind, k)["trips"], k) for k in out), reverse=True)
        if been[0][0] > 2 * been[1][0]:
            out = [been[0][1]]
    return out


def here_already(mind, item):
    """Where at home it saw this in the last day, or None."""
    from . import body, outings
    from .envelope import age_days
    got = body.where_is(mind, item)
    if not got or not got.get("where") or (age_days(got.get("t")) or 0) * 24.0 > SEEN_HOURS or \
            outings.is_outside(mind, got["where"]):
        return None
    return got["where"]


def _route_named(mind, said):
    """The route these words name: "the store", "Mrs. Lee's house", "her"."""
    k = freedom.key(_strip(said))
    rs = freedom.routes(mind)
    if k in rs:
        return k
    short = re.sub(r"\s+(?:s\s+)?(?:house|home|place|flat|apartment|door)$", "", k)
    for c in (short, short + " s", re.sub(r"\s+s$", "", short)):
        if c in rs:
            return c
    theirs = _their_place(mind, re.sub(r"(?:'s)?(?:\s+(?:house|home|place|flat|apartment|door))?$", "", _strip(said)))
    if theirs:
        return theirs
    kind = next((n for n, (names, _g) in KINDS.items() if k in (n, ) or k.replace(" ", "-") in names.split()), None)
    same = [c for c, r in rs.items() if kind and not r.get("people") and kind_of(r["name"]) == kind]
    return same[0] if len(same) == 1 else None   # "the shop", when there is one store


def _a_room(mind, name):
    """A place it knows in the home, or a thing in it: not somewhere to go out to."""
    from . import outings, yard
    from .people import norm_who
    if yard.is_yard(mind, name):
        return True
    p = ((mind.places_doc.load(default={}) or {}).get("places") or {}).get(norm_who(_strip(name)))
    return isinstance(p, dict) and not outings.is_outside(mind, name)


def _unknown(mind, said):
    """Somewhere real that nobody has shown it the way to: its name, or None."""
    name = _strip(said)
    if not name or len(name.split()) > 5 or _a_room(mind, name):
        return None
    if kind_of(name) or any(re.search(r"\b%s\b" % f, name, re.I) for f in FAR):
        return name
    from . import pets
    who = re.sub(r"(?:'s)?(?:\s+(?:house|home|place|flat))?$", "", name)
    if pets.named(mind, who):
        return None
    if who.lower() in _names(mind) or re.match(r"^%s$" % _TITLED, who, re.I) or re.match(r"^%s$" % _FAMILY, who, re.I):
        from . import household
        k = mind.people.resolve(who)
        if k is None and (mind.people.primary_name or "").lower() == who.lower() or \
                k is not None and household.lives_here(mind, k):
            return None
        return person(mind, who)
    return None


# ── reading what was asked ───────────────────────────────────────────────────
def _out(**kw):
    out = {"place": None, "errand": "", "items": [], "bring": [], "for": None, "either": [],
           "unknown": None, "near": None, "not_mine": None, "home": None, "way": False}
    out.update(kw)
    return out


def _to(mind, said, rest="", **kw):
    """The result for a place in someone's words, known or not."""
    k = _route_named(mind, said)
    if k:
        return _out(place=freedom.routes(mind)[k]["name"], **kw)
    name = _unknown(mind, said)
    if name is None:
        return None
    m = _NEAR.match(rest or "")
    return _out(unknown=name, near=" ".join(m.group("near").split()) if m else None, **kw)


def _for_whom(mind, raw):
    """("medicine", "Grandma") from "Grandma her medicine", "medicine for
    Grandma" or "Grandma's medicine"."""
    who = _who_pattern(mind)
    m = re.match(r"^(?P<w>%s)(?:'s)?\s+(?:%s\s+)?(?P<x>[^.?!]{2,80})$" % (who, _DET), raw, re.I)
    if m and not re.match(r"^(?:and|or|to|from|is|was)\b", m.group("x"), re.I):
        return m.group("x"), person(mind, m.group("w"))
    m = re.match(r"^(?P<x>[^.?!]{2,80}?)\s+(?:for|to)\s+(?P<w>%s)\b(?!'s)" % who, raw, re.I)
    if m:
        return m.group("x"), person(mind, m.group("w"))
    return raw, None


def _doing(mind, do):
    """What to do once there: things to get, things to hand over, or words."""
    do = _SOFT.sub("", str(do or "")).strip(" ,")
    m = re.match(r"^(?:give|hand|take|bring)\s+(?:(?:her|him|them|%s)\s+)?(?=%s\s)(?P<x>.+)$" % (_who_pattern(mind), _DET),
                 do, re.I)
    if m:
        got = _things(re.sub(r"\s+to\s+(?:her|him|them|%s)\b.*$" % _who_pattern(mind), "", m.group("x"), flags=re.I))
        if got:
            return {"bring": got}
    m = re.match(r"^%s\s+(?:me\s+|us\s+)?(?P<x>.+)$" % _GET, do, re.I)
    if m:
        raw, whom = _for_whom(mind, m.group("x"))
        got = _things(raw)
        if got:
            return {"items": got, "for": whom}
    return {"errand": do}


def parse(mind, text):
    """What an errand is about: {"place", "errand", "items", "bring", "for",
    "either" (places that would all do), "unknown" (somewhere it has no way
    to), "near", "not_mine", "home" (where it saw that at home), "way"}, or
    None when it isn't one."""
    text = _plain(text)
    if not text:
        return None
    m = _WAY.search(text)
    if m:
        said, near = m.group("to"), None
        n = re.search(r"\s+(?:on|at|in|by|near|next\s+to|opposite|behind)\s+\S.*$", said, re.I)
        if n and not _route_named(mind, said):
            said, near = said[:n.start()], n.group(0).strip()
        name = _strip(_SOFT.sub("", said))
        k = _route_named(mind, name)
        if name and not _a_room(mind, name):
            return _out(way=True, unknown=freedom.routes(mind)[k]["name"] if k else
                        _unknown(mind, name) or name[:60], near=_SOFT.sub("", near) if near else None)
        return None
    who, names = _who_pattern(mind), sorted(
        (re.escape(_plain(r["name"])) for r in freedom.routes(mind).values()), key=len, reverse=True)
    spots = "|".join(names + [r"[A-Za-z][\w.'-]*(?:\s+[A-Za-z][\w.'-]*){0,3}?"])
    # "go to the store (and get ...)"
    m = re.search(r"\b(?:(?:go|walk|run|head|pop|nip|swing|drive)\s+(?:over\s+|down\s+|out\s+|by\s+|round\s+|back\s+)?(?:to\s+)?|get\s+to\s+)"
                  r"(?:(?:the|our|that|a)\s+)?(?P<to>%s)(?=\s*$|[.?!,;]|\s+(?:and|to|on|at|in|by|near|next|for|please|now|today|with|"
                  r"tomorrow|later|again)\b)(?P<rest>[^.?!]*)" % spots, text, re.I)
    if m:
        rest = m.group("rest") or ""
        do = re.search(r"(?:^|\s)(?:(?:and|to)\s+(?P<do>[^.?!]{2,100})|for\s+(?!me\b|us\b)(?P<x>[^.?!]{2,80}))", rest)
        d = _doing(mind, do.group("do") or "get " + do.group("x")) if do else {}
        got = _to(mind, m.group("to"), rest[:do.start()] if do else rest, **d)
        if got:
            return _finish(mind, got)
    # "mail this letter"
    m = re.search(r"\b(?:mail|post)\s+(?P<x>%s\s+[^.?!]{2,60})" % _DET, text, re.I)
    if m and re.search(r"\b(?:letters?|parcels?|packages?|cards?|postcards?|envelopes?|forms?|this|these|it)\b", m.group("x"), re.I):
        k = next((k for k, r in freedom.routes(mind).items() if kind_of(r["name"]) == "post office"), None)
        do = "to post the %s" % " and ".join(_things(m.group("x")) or ["letter"])
        return _out(place=freedom.routes(mind)[k]["name"], errand=do) if k else _out(unknown="post office", errand=do)
    # "take Mrs. Lee this soup" / "take this soup to Mrs. Lee" / "take Leo to school"
    m = re.search(r"\b%s\s+(?P<w>%s)\s+%s\s+(?P<x>[^.?!]{2,60})" % (_TAKE, who, _DET), text, re.I)
    if m:
        k = _their_place(mind, m.group("w"))
        if k:
            return _finish(mind, _out(place=freedom.routes(mind)[k]["name"], bring=_things(m.group("x"))))
    m = re.search(r"\b%s\s+(?P<x>[^.?!]{2,60}?)\s+%s(?:to|at)\s+(?:(?:the|our)\s+)?(?P<to>%s)(?=\s*$|[.?!,;]|\s+(?:on|in|at|by|near|please|now|today|"
                  r"for|before|and|when|tomorrow|later)\b)(?P<rest>[^.?!]*)" % (_TAKE, _BACK, spots), text, re.I)
    if m:
        got = _to(mind, m.group("to"), m.group("rest"))
        if got:
            theirs = got["place"] and freedom.routes(mind)[freedom.key(got["place"])].get("people")
            things = _things(re.sub(r"\s+(?:over|back|round|around|off|down)$", "", m.group("x"), flags=re.I))
            who_, whose = _nobodys_errand(mind, m.group("x")), got["unknown"] and not kind_of(got["unknown"])
            if who_:
                return _out(not_mine=who_, unknown=None, place=got["place"])
            if not things or things == ["me"] or things == ["us"]:
                return None
            if theirs or whose and not any(re.search(r"\b%s\b" % f, got["unknown"], re.I) for f in FAR):
                got["bring"] = things
            elif things == ["this"] or things == ["it"]:
                got["errand"] = "to drop something off"
            else:
                back = " back" if re.search(r"\bback\s+(?:to|at)\b|\breturn\b", text, re.I) else ""
                got["errand"] = "to %s the %s%s" % ("take" if back else "drop off", " and ".join(things), back)
            return _finish(mind, got)
    # "walk Rex": the lead is a grown-up's to hold
    m = re.search(r"\bwalk\s+(?P<x>(?:the\s+|our\s+)?[\w'-]+)", text, re.I)
    if m and not re.search(r"\bwith\s+(?:me|us)\b", text, re.I) and _nobodys_errand(mind, m.group("x")) == "pet":
        return _out(not_mine="pet")
    # "get some milk (from the store)", "get Grandma her medicine", "pick up Grandma's medicine"
    m = re.search(r"\b%s\s+(?:me\s+|us\s+)?(?P<x>[^.?!]{2,100})" % _GET, text, re.I)
    if not m:
        return None
    raw, place, rest = m.group("x"), None, ""
    f = re.search(r"\s+(?:from|at|out\s+of|off)\s+(?:(?:the|our|that|my)\s+)?(?P<at>%s)(?=\s*$|[.?!,;]|\s+(?:for|on|in|by|near|please|now|today|and|"
                  r"before|when|tomorrow|later)\b)(?P<rest>.*)$" % spots, raw, re.I)
    if f:
        place, rest, raw = f.group("at"), f.group("rest") or "", raw[:f.start()]
        w = re.search(r"\bfor\s+(?P<w>%s)\b" % who, rest, re.I)
        if w and " for " not in raw:
            raw += " for " + w.group("w")
    raw, whom = _for_whom(mind, raw)
    things = _things(raw)
    if not things:
        return None
    if place is not None:
        got = _to(mind, place, rest, items=things, **{"for": whom})
        if got is None:
            return None   # "from the fridge", "from upstairs"
        n = _nobodys_errand(mind, things[0])
        return _out(not_mine=n, place=got["place"]) if n else _finish(mind, got)
    if re.match(r"^(?:the|my|our|your|this|that|these|those)\b", m.group("x"), re.I) and not MEDICINE.search(raw):
        return None   # "get the milk", "bring me my book": one that's here
    if not any(is_goods(i) or any(_has(r, i) or _got_there(mind, k, i) for k, r in freedom.routes(mind).items())
               for i in things):
        return None   # "get the door", "get my slippers"
    where = here_already(mind, things[0]) if len(things) == 1 else None
    if where:
        return _out(items=things, home=where, **{"for": whom})
    ks = places_for(mind, things)
    names = [freedom.routes(mind)[k]["name"] for k in ks]
    if not names:
        kind = next((k for k in ("pharmacy", "bakery", "library", "hardware store", "garden center", "florist", "pet shop",
                                 "store") if _sells(k, things[0])), "store")
        shop = next((r["name"] for r in freedom.routes(mind).values() if kind == "store" == kind_of(r["name"])), None)
        if shop:   # a store has most things
            return _finish(mind, _out(place=shop, items=things, **{"for": whom}))
        return _out(items=things, unknown=kind, **{"for": whom})
    return _finish(mind, _out(place=names[0] if len(names) == 1 else None, either=names if len(names) > 1 else [],
                              items=things, **{"for": whom}))


def said_there(text, place):
    """Did they name the place, or only the thing?"""
    return re.search(r"\b%s\b" % re.escape(_plain(place)), _plain(text), re.I) is not None


def _finish(mind, got):
    """Something for whoever asked is for nobody else; and a home it takes
    things to says whom they're for."""
    if got.get("bring") and got.get("place"):
        r = freedom.routes(mind).get(freedom.key(got["place"])) or {}
        got["for"] = got.get("for") or (r.get("people") or [None])[0]
        if not got["for"]:
            got["errand"], got["bring"] = "to drop off the " + " and ".join(got["bring"]), []
    elif got.get("bring") and got.get("unknown"):
        got["for"] = got.get("for") or got["unknown"]
    return got


def words(errand="", items=(), whom=None, bring=()):
    """What a trip is for, in one phrase: "for milk and bread", "to get
    medicine for Grandma", "to give Mrs. Lee the soup"."""
    from .outings import _list
    if bring:
        return "to give %s the %s" % (whom or "them", _list(list(bring)))
    if items:
        return "to get %s for %s" % (_list(list(items)), whom) if whom else "for " + _list(list(items))
    return errand or ""
