"""A gardener's memory (v1.31, FORMAT.md 0.28, `garden.json`).

What is planted where, when each thing last had water, and how it was
looking. Kept from what people say ("I planted tomatoes in the back bed",
"the roses look droopy", "it rained last night") and from what its body
reports ("I watered the tomatoes"):

- **Rain counts.** Real rain waters what's outdoors; a drizzle doesn't, and
  nothing reaches a pot in the kitchen.
- **It learns how often.** What someone said comes first. Without that, a
  plant that droops after two dry days is watered sooner from then on, and one
  that's still fine is left a little longer.
- **It knows when it isn't water.** Watered yesterday and still droopy: more
  water won't help, so it tells someone.
- **It waters by itself only where it may be** (`yard.py`), and only if its
  body can. Everywhere else it says what's due.

All of it is what it last knew. No model is asked.
"""
import re

from . import freedom
from .envelope import age_days, now_iso, ago

DAYS = 2.0              # between waterings, until it knows better
USUAL = ((r"cact\w+|succulents?|aloe", 14.0), (r"trees?|hedges?|shrubs?|bush(?:es)?", 7.0), (r"lawn|grass", 4.0))
SOON = 0.75             # droopy this soon after water, it isn't thirst
WORDS = (r"tomato(?:es)?|basil|roses?|beans?|peas?|carrots?|potato(?:es)?|lettuces?|spinach|herbs?|mint|rosemary|thyme|parsley|"
         r"sage|oregano|coriander|cilantro|dill|chives|strawberr(?:y|ies)|blueberr(?:y|ies)|raspberr(?:y|ies)|tulips?|daffodils?|"
         r"sunflowers?|lavender|lil(?:y|ies)|pans(?:y|ies)|petunias?|geraniums?|hydrangeas?|ferns?|cucumbers?|squash(?:es)?|"
         r"zucchinis?|courgettes?|pumpkins?|peppers?|chil(?:i|li|lies|es)|onions?|garlic|corn|kale|cabbages?|broccoli|"
         r"beets?|radish(?:es)?|leeks?|melons?|orchids?|cact(?:us|i|uses)|succulents?|aloe|ivy|jasmine|marigolds?|daisies|"
         r"daisy|begonias?|peon(?:y|ies)|iris(?:es)?|azaleas?|camellias?|trees?|hedges?|shrubs?|bush(?:es)?|lawn|grass|vines?|"
         r"plants?|flowers?|seedlings?|bulbs?|seeds?|vegetables?|veg|flower\s*beds?|vegetable\s+(?:bed|patch|garden)|planters?")
_PLANT = r"(?P<what>(?:[a-z][a-z'-]*\s+){0,2}?(?:%s)(?:\s+(?:plants?|trees?|bush(?:es)?))?)" % WORDS
_ART = r"(?:(?:the|some|a|an|my|our|those|these|a\s+few|two|three|four|five|six|ten|more)\s+){0,2}"
_WHERE = r"(?:\s+(?:out\s+)?(?P<prep>in|by|under|along|next\s+to|behind|on|near|beside)\s+(?:the\s+|our\s+|my\s+|a\s+)?(?P<where>[a-z][a-z' -]{2,40}?))?"
_END = r"(?=\s*(?:[.,!;]|$)|\s+(?:and|but|because|so|today|yesterday|this|last|now|already|again|earlier|when|while)\b)"
_WHO = r"(?P<who>i|we|[a-z][\w'-]*)(?:'ve|\s+have|\s+has)?\s+(?:just\s+|already\s+)?"
_NOT = re.compile(r"\b(?:did\s*n'?t|did\s+not|haven'?t|hasn'?t|never|if|whether|should|could|would|might|can\s+you|please|will|going\s+to|"
                  r"want\s+to|need\s+to|have\s+to|forgot|maybe)\b", re.I)
_SAY = [
    ("planted", re.compile(r"\b" + _WHO + r"(?:planted|sowed|put\s+in)\s+" + _ART + _PLANT + _WHERE + _END, re.I)),
    ("watered", re.compile(r"\b" + _WHO + r"(?:watered|gave\s+water\s+to)\s+" + _ART + _PLANT + _WHERE + _END, re.I)),
    ("gone", re.compile(r"\b" + _WHO + r"(?:pulled\s+up|dug\s+up|dug\s+out|took\s+out|ripped\s+out|got\s+rid\s+of)\s+" + _ART + _PLANT + _WHERE + _END, re.I)),
    ("gone", re.compile(r"\b" + _ART + _PLANT + r"\s+(?:have\s+|has\s+)?(?:died|are\s+dead|is\s+dead)\b", re.I)),
    ("every", re.compile(r"\b" + _ART + _PLANT + r"\s+(?:only\s+)?(?:needs?|wants?|likes?|gets?)\s+(?:to\s+be\s+)?(?:water(?:ing|ed)?)\s+"
                         r"(?:every\s+(?P<other>other\s+)?(?:(?P<n>\w+)\s+)?(?P<unit>days?|weeks?|morning|evening|night)|(?P<times>once|twice|(?:three|"
                         r"four)\s+times)\s+a\s+week|daily)", re.I)),
    ("every", re.compile(r"\bwater\s+" + _ART + _PLANT + r"\s+every\s+(?P<other>other\s+)?(?:(?P<n>\w+)\s+)?(?P<unit>days?|weeks?|morning|evening|night)", re.I)),
    ("droopy", re.compile(r"\b" + _ART + _PLANT + r"\s+(?:look(?:s|ed|ing)?|(?:are|is|were|was)(?:\s+looking)?|seem(?:s|ed)?)\s+(?:a\s+(?:bit|little)\s+|"
                          r"kind\s+of\s+|really\s+|very\s+|so\s+|pretty\s+|quite\s+)?(?P<how>droop\w*|wilt\w*|thirsty|dry|limp|sad|sick|yellow\w*|brown\w*|dying)\b", re.I)),
    ("ripe", re.compile(r"\b" + _ART + _PLANT + r"\s+(?:look(?:s|ed)?|(?:are|is))\s+(?:nearly\s+|almost\s+)?(?P<how>ripe|ready(?:\s+to\s+pick)?)\b", re.I)),
    ("fine", re.compile(r"\b" + _ART + _PLANT + r"\s+(?:look(?:s|ed)?|(?:are|is)(?:\s+(?:looking|doing))?|seem(?:s|ed)?)\s+(?:much\s+|really\s+|very\s+|so\s+|"
                        r"pretty\s+|quite\s+)?(?P<how>fine|better|happy|happier|great|good|well|healthy|lovely|beautiful)\b", re.I)),
    ("fine", re.compile(r"\b" + _ART + _PLANT + r"\s+(?:have\s+|has\s+)?(?P<how>perked\s+up)\b", re.I)),
]
_RAINED = re.compile(r"\bit\s+(?:has\s+|had\s+|'s\s+)?(?:been\s+)?(?:really\s+)?(?:rained|poured|pouring|raining)\b", re.I)
_LIGHT = re.compile(r"\b(?:light|drizzl\w*|spit\w*|spot\w*|shower(?:s|y)?\s+soon|chance)\b", re.I)
_NUM = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "ten": 10, "couple": 2, "few": 3}
_IN = re.compile(r"\b(?:kitchen|bath\w*|bed\s?room|living|lounge|office|hall\w*|indoors?|inside|window\s?sill|sill|study|dining|conservatory)\b", re.I)


# ── keeping it ───────────────────────────────────────────────────────────────
def _doc(mind):
    d = mind.garden_doc.load(default={}) or {}
    d = d if isinstance(d, dict) else {}
    for k, v in (("plants", {}), ("rain", []), ("lost", [])):
        if not isinstance(d.get(k), type(v)):
            d[k] = v
    d["rain"] = [t for t in d["rain"] if isinstance(t, str)]
    d["lost"] = [x for x in d["lost"] if isinstance(x, dict) and isinstance(x.get("name"), str) and isinstance(x.get("t"), str)]
    d["plants"] = {k: p for k, p in d["plants"].items() if isinstance(p, dict) and isinstance(p.get("name"), str) and p["name"]
                   and all(isinstance(p.get(f, []), list) for f in ("waters", "looks"))
                   and all(isinstance(t, str) for t in p.get("waters") or [])
                   and all(isinstance(x, dict) and isinstance(x.get("t"), str) for x in p.get("looks") or [])
                   and isinstance(p.get("every", 1.0), (int, float)) and isinstance(p.get("where") or "", str)}
    return d


def _save(mind, d):
    return False if getattr(mind, "readonly", False) else mind.garden_doc.save(d)


def _stem(name):
    w = re.sub(r"\b(?:plants?|trees?|bush(?:es)?)$", "", freedom.key(name)).strip() or freedom.key(name)
    return re.sub(r"ies$", "y", w) if w.endswith("ies") else re.sub(r"(?<=[ao])es$|(?<=[^s])s$", "", w)


def _find(d, name, where=None):
    """The one this names: "the tomatoes", "back bed tomatoes"."""
    k = _stem(name)
    same = [p for p in d["plants"].values() if _stem(p["name"]) == k or k.split()[-1:] == _stem(p["name"]).split()]
    if where and len(same) > 1:
        same = [p for p in same if freedom.key(p.get("where")) == freedom.key(where)] or same
    return same[0] if len(same) == 1 else next((p for p in same if _stem(p["name"]) == k), None)


def _hours(t):
    return (age_days(t) or 0.0) * 24.0


def add(mind, name, where=None, every=None, by=None, planted=None):
    """Something growing, and where. Returns it."""
    name = " ".join(str(name or "").lower().split())[:40]
    if not name or getattr(mind, "readonly", False):
        return None
    d = _doc(mind)
    where = " ".join(str(where or "").split())[:40] or None
    p = _find(d, name, where)
    if p is None or where and p.get("where") and freedom.key(p["where"]) != freedom.key(where):
        k = _stem(name) if _stem(name) not in d["plants"] else "%s %s" % (_stem(name), freedom.key(where) or len(d["plants"]))
        p = {"name": name, "t": now_iso(), "waters": [], "looks": []}
        d["plants"][k] = p
        while len(d["plants"]) > 80:
            d["plants"].pop(min(d["plants"], key=lambda x: d["plants"][x].get("t") or ""))
    if where:
        p["where"] = where
    if every:
        p.update(every=max(0.5, min(30.0, float(every))), said=True)
    if planted:
        p["planted"] = planted
    if by is not None:
        p["by"] = by
    _save(mind, d)
    return dict(p)


def outdoors(mind, p):
    """Would rain reach it?"""
    where = p.get("where")
    if not where:
        return True
    from . import yard
    if yard.is_yard(mind, re.sub(r"^(?:by|under|along|next to|behind|on|near|beside)\s+the\s+", "", where)):
        return True
    if _IN.search(where):
        return False
    return True


def wet(mind, p, d=None):
    """Hours since it last had water, from anyone or the sky; None if never known."""
    d = d or _doc(mind)
    ts = list(p.get("waters") or [])[-1:] + (list(d["rain"])[-1:] if outdoors(mind, p) else [])
    ts = [t for t in ts if t and (not p.get("planted") or t >= p["planted"][:10])]
    return min(_hours(t) for t in ts) if ts else None


def every(p):
    """How many days it goes between waterings."""
    if p.get("every"):
        return float(p["every"])
    return next((days for pat, days in USUAL if re.search(r"\b(?:%s)\b" % pat, p["name"], re.I)), DAYS)


def watered(mind, name, by=None, when=None):
    d = _doc(mind)
    names = [name] if isinstance(name, str) else list(name)
    hit = []
    for n in names:
        ps = list(d["plants"].values()) if re.match(r"^(?:garden|plants?|flowers?|everything|yard|beds?)$", _stem(n)) and not \
            _find(d, n) else [_find(d, n)]
        for p in [p for p in ps if p]:
            p["waters"] = (p.get("waters") or [])[-9:] + [when or now_iso()]
            p["by_whom"] = by or None
            hit.append(p["name"])
    if hit:
        _save(mind, d)
    return hit


def rained(mind):
    """It has rained, properly."""
    d = _doc(mind)
    if not d["rain"] or _hours(d["rain"][-1]) > 1.0:
        d["rain"] = d["rain"][-9:] + [now_iso()]
        _save(mind, d)
    return True


def weather(mind, text):
    """What the weather is, as it was told: only real rain is a watering."""
    text = re.sub(r"\b(?:no|not|without|stopped|after\s+the)\s+\w+", " ", str(text or "").lower())
    if re.search(r"\b(?:rain\w*|storm\w*|pour\w*|downpour)\b", text) and not _LIGHT.search(text) and "soon" not in text:
        return rained(mind)
    return False


def looked(mind, name, how, by=None):
    """How it was looking: "droopy", "fine" or "ripe". What that says about
    water, it learns."""
    d = _doc(mind)
    p = _find(d, name)
    if p is None or how not in ("droopy", "fine", "ripe"):
        return None
    dry = wet(mind, p, d)
    days, cur = None if dry is None else dry / 24.0, every(p)
    last = (p.get("looks") or [{}])[-1]
    if how == "droopy":
        p["odd"] = days is not None and days < SOON
        if days is not None and not p["odd"]:
            p["droops_after"] = round(days, 1)
            if not p.get("said"):
                p["every"] = round(max(0.5, min(cur, days * 0.75)), 1)
    elif how == "fine":
        if last.get("how") == "droopy" and dry is not None and _hours(last["t"]) >= dry:
            p["helped"] = int(p.get("helped") or 0) + 1   # water brought it back
        elif days is not None and days >= cur and not p.get("said"):
            p["every"] = round(min(14.0, max(cur, min(days, cur * 1.25))), 1)
        p["odd"] = False
    p["looks"] = (p.get("looks") or [])[-9:] + [{"t": now_iso(), "how": how}]
    if by is not None:
        p["looked_by"] = by
    _save(mind, d)
    return dict(p)


def _thirsty(p, dry):
    last = (p.get("looks") or [{}])[-1]
    return last.get("how") == "droopy" and not p.get("odd") and (dry is None or _hours(last["t"]) < dry)


def due(mind):
    """[{"name", "where", "days", "why"}]: what wants water now, driest first."""
    d, out = _doc(mind), []
    for p in d["plants"].values():
        dry = wet(mind, p, d)
        thirsty = _thirsty(p, dry)
        if dry is None and not thirsty:
            if _hours(p.get("t")) / 24.0 < every(p):
                continue
            dry = _hours(p.get("t"))
        if thirsty or dry / 24.0 >= every(p):
            out.append({"name": p["name"], "where": p.get("where"), "days": None if dry is None else round(dry / 24.0, 1),
                        "why": "droopy" if thirsty else "due", "outdoors": outdoors(mind, p)})
    return sorted(out, key=lambda x: (x["why"] != "droopy", -(x["days"] or 0)))


# ── hearing about it ─────────────────────────────────────────────────────────
def _often(m):
    g = m.groupdict()
    if g.get("times"):
        return 7.0 / {"once": 1, "twice": 2}.get(g["times"].lower(), 3 if g["times"].lower().startswith("three") else 4)
    if not g.get("unit"):
        return 1.0
    n = 2 if g.get("other") else 1
    if g.get("n"):
        w = g["n"].lower()
        n = int(w) if w.isdigit() else _NUM.get(w)
        if n is None:
            return None
    return float(n * (7 if g["unit"].lower().startswith("week") else 1))


_MORE = re.compile(r"\s*,?\s*(?:and\s+|&\s*)?" + _ART + _PLANT + _WHERE + _END, re.I)


def _bare(what):
    return re.sub(r"^(?:%s)" % _ART, "", what, flags=re.I).strip()


def _spot(g):
    """"in the back bed", "by the gate": where, as they put it."""
    w = g.get("where")
    return None if not w else w if (g.get("prep") or "in").lower() == "in" else "%s the %s" % (
        " ".join(g["prep"].lower().split()), w)


def _in(where):
    return where if re.match(r"^(?:by|under|along|next|behind|on|near|beside)\b", where) else "in the " + where


def parse(text):
    """[(what happened, plant, where, extra)] in what someone said."""
    out = []
    for s in re.split(r"(?<=[.!?;])\s+", " ".join(str(text or "").replace("’", "'").split())):
        if "?" in s:
            continue
        for act, pat in _SAY:
            m = pat.search(s)
            if not m or act != "every" and _NOT.search(s) or act == "every" and re.search(r"\b(?:if|whether|don'?t)\b", s, re.I):
                continue
            g = m.groupdict()
            out.append((act, _bare(g["what"]), _spot(g), _often(m) if act == "every" else g.get("who")))
            rest = s[m.end():]
            while act in ("planted", "watered", "gone") and g.get("who"):   # "... and some basil on the windowsill"
                more = _MORE.match(rest)
                if not more:
                    break
                out.append((act, _bare(more.group("what")), _spot(more.groupdict()), g["who"]))
                rest = rest[more.end():]
            break
        else:
            if _RAINED.search(s) and not _NOT.search(s) and not _LIGHT.search(s):
                out.append(("rain", None, None, None))
    return out


def _keep(mind, got, by=None, body=False):
    kept = []
    for act, what, where, extra in got:
        d = _doc(mind)
        if act == "rain":
            rained(mind)
        elif act == "planted":
            add(mind, what, where, by=by, planted=now_iso())
        elif act == "every":
            if extra is None:
                continue
            add(mind, what, where, every=extra, by=by)
        elif act == "watered":
            if not _find(d, what) and not re.match(r"^(?:garden|plants?|flowers?|lawn|grass)$", what, re.I) and not body:
                add(mind, what, where, by=by)
            who = str(extra or "").lower()
            whom = extra if who not in ("i", "we", "") else "you" if body else mind.people.display(by or None)
            if not watered(mind, what, whom):
                continue
        elif act == "gone":
            p = _find(d, what, where)
            if p is None:
                continue
            d["plants"] = {k: v for k, v in d["plants"].items() if v is not p}
            if not extra:   # it died; nobody took it out (1.35)
                d["lost"] = d["lost"][-4:] + [{"name": p["name"], "t": now_iso(), "by": by or ""}]
            _save(mind, d)
        elif not looked(mind, what, act, by):
            if act == "ripe" or body:
                continue
            add(mind, what, where, by=by)
            looked(mind, what, act, by)
        kept.append((act, what))
    return kept


def heard(mind, text, who=None):
    """Someone who lives here about the garden. Returns what was kept."""
    from . import household
    if not household.lives_here(mind, who):
        return []
    return _keep(mind, parse(text), by=who or "")


def sensed(mind, text):
    """What its body did or saw out there: "I watered the tomatoes.", "The
    tomatoes look droopy.\""""
    return _keep(mind, parse(text), body=True)


def forget(mind, who=None, since=None, topic_words=None):
    """What someone told it was planted, forgotten when they ask."""
    d, by, gone = _doc(mind), who or "", 0
    for k, p in list(d["plants"].items()):
        if p.get("by") != by or since is not None and (p.get("t") or "") < since:
            continue
        have = freedom.key(p["name"] + " " + str(p.get("where") or "")).split()
        if topic_words is not None and not (topic_words and all(
                any(w == h or len(w) >= 4 and len(h) >= 4 and w[:4] == h[:4] for h in have) for w in topic_words)):
            continue
        d["plants"].pop(k)
        gone += 1
    kept = [x for x in d["lost"] if x.get("by") != by or since is not None and x["t"] < since or topic_words is not None and not (
        topic_words and set(topic_words) & set(freedom.key(x["name"]).split()))]
    if gone or len(kept) < len(d["lost"]):
        d["lost"] = kept
        _save(mind, d)
    return gone


# ── saying so ────────────────────────────────────────────────────────────────
def _s(name):
    """"the tomatoes look", "the basil looks"."""
    last = name.split()[-1].lower()
    return "" if last.endswith("s") and last not in ("grass", "cactus", "iris", "chives") else "s"


def describe(mind, p, d=None):
    d = d or _doc(mind)
    dry, last = wet(mind, p, d), (p.get("looks") or [None])[-1]
    bits = []
    if p.get("where"):
        bits.append(_in(p["where"]))
    if p.get("planted"):
        bits.append("planted %s" % (ago(p["planted"]) or "today"))
    if dry is None:
        bits.append("you don't know when it last had water")
    else:
        w = (p.get("waters") or [None])[-1]
        by_rain = outdoors(mind, p) and d["rain"] and (not w or d["rain"][-1] > w)
        bits.append(("rained on %s" if by_rain else "watered %s%s") % ((ago(d["rain"][-1]) or "just now",) if by_rain else (
            ago(w) or "just now", " by %s" % p["by_whom"] if p.get("by_whom") else "")))
    bits.append("wants water about every %s%s" % ("day" if every(p) < 1.25 else "%g days" % every(p),
                                                  ", as you were told" if p.get("said") else ""))
    if last:
        bits.append("%s looking %s" % (ago(last["t"]) or "just now", last["how"]))
    if p.get("odd"):
        bits.append("water isn't what's wrong with it")
    elif p.get("helped"):
        bits.append("water brought it back before")
    return "The %s: %s." % (p["name"], "; ".join(bits))


def report(mind):
    """Everything it knows is growing, for the household."""
    d = _doc(mind)
    want = {(x["name"], x["where"]): x["why"] for x in due(mind)}
    return [{"name": p["name"], "where": p.get("where"), "planted": p.get("planted"), "every": every(p),
             "last_wet_days": None if wet(mind, p, d) is None else round(wet(mind, p, d) / 24.0, 1),
             "looking": (p.get("looks") or [{}])[-1].get("how"), "wants_water": want.get((p["name"], p.get("where"))),
             "text": describe(mind, p, d)} for p in d["plants"].values()]


def notices(mind):
    """What's worth telling the household about it, like the house's own."""
    from . import jobs
    d, out = _doc(mind), []
    wants = [x for x in due(mind) if not jobs.can_water(mind, x)]
    for p in d["plants"].values():
        last = (p.get("looks") or [None])[-1]
        if not last or _hours(last["t"]) > 36.0:
            continue
        key_, s = "garden %s|%s" % (_stem(p["name"]), last["t"]), _s(p["name"])
        if last["how"] == "droopy" and p.get("odd"):
            out.append({"key": key_, "thing": p["name"], "level": "notice", "text":
                        "The %s look%s droopy, and it isn't for want of water." % (p["name"], s)})
        elif last["how"] == "ripe":
            out.append({"key": key_, "thing": p["name"], "level": "notice", "text":
                        "The %s look%s ripe." % (p["name"], s)})
    if wants:
        from .outings import _list
        names = list(dict.fromkeys(w["name"] for w in wants))[:4]
        out.append({"key": "garden water|%s" % now_iso()[:10], "thing": names[0], "level": "notice", "text":
                    "The %s could do with water%s." % (_list(names), " (droopy)" if any(w["why"] == "droopy" for w in wants) else "")})
    return out


def lines(mind, who=None, incoming_text=None, company=None):
    """What it knows about the garden, when it comes up."""
    from .procedures import household_only
    text = str(incoming_text or "")
    d = _doc(mind)
    if not d["plants"] or not text or not household_only(mind, who, company):
        return []
    said = {_stem(w) for w in re.findall(r"[a-z']+", text.lower())}
    hit = [p for p in d["plants"].values() if _stem(p["name"]).split()[-1] in said]
    if not hit and re.search(r"\b(?:garden|plants?|water(?:ing|ed)?|flowers?|beds?|yard)\b", text, re.I) and not \
            re.search(r"\b(?:glass|bottle|cup|drink)\b", text, re.I):
        wants = {x["name"] for x in due(mind)}
        hit = sorted(d["plants"].values(), key=lambda p: p["name"] not in wants)
    return ["- " + describe(mind, p, d) for p in hit[:5]]
