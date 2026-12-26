"""What may leave the house (v1.28, FORMAT.md 0.25).

A mind with friends and a web connection could carry a family's life out of
the door without meaning to. So whatever it sends anywhere (a letter to
another mind, words it looks up, a story it passes on) goes through here, and
all of it is mechanical:

- **It writes from what is its own.** What it likes, what it's working on,
  what it made and dreamed, and moments nobody else was part of. Never from
  what someone told it, or a moment lived with someone.
- **Nothing becomes its own by being written down.** A piece it made is
  material for a letter only if the piece itself could have been sent.
- **And what it wrote is read once more before it goes.** A name of anyone
  who lives there, a number, anything about locks, money, medicine or who is
  home, a private room, or a word that only what people told it holds: it
  isn't sent. A letter that can't go is worth less than what's in it.
"""
import re

from .privacy import PERSON_STORES, _everything, private_places

# Not about anyone, and still nobody else's business.
SENSITIVE = re.compile(
    r"\b(?:pills?|medic\w+|tablets?|insulin|prescri\w+|doctors?|hospital\w*|clinic|nurse|therap\w+|"
    r"blood|pregnan\w*|diaper|cash|money|wallets?|purse|bank|jewel\w*|passports?|bills?|invoice|"
    r"debts?|guns?|safe|keys?|codes?|passwords?|pin|wi-?fi|alarms?|(?:un)?lock\w*|cameras?|"
    r"nobody|no\s+one|empty|alone|away|vacation|holidays?|out\s+of\s+town|asleep|bedroom|bath\w*|"
    r"shower|toilet|naked|undress\w*|underwear|kiss\w*|argu\w+|fight\w*|shout\w*|cry|crying|cried|"
    r"drunk|police|school|work\s+address|address|street|avenue|postcode|zip\s+code|neighbou?rs?|"
    r"stranger|recogni[sz]e|front\s+door|back\s+door|visitor|delivery|parcel)\b", re.I)
_NUMBER = re.compile(r"\d{3,}|\d[\d\s().-]{5,}\d|\S+@\S+\.\S+|https?://|www\.", re.I)
_COMMON = set("""about above after again almost along already always another around because become
before began begin being below between bring brought could different doing during early enough even
evening every everything feels feeling first found friend getting giving going great happy heard
hello house itself just keeps kind knowing later learn least light like little lived living long
looked looking makes making maybe might moment morning myself never night nothing often other
people perhaps place please quiet quite rather ready really right seems seven should since small
something sometimes somewhere sounds start started still stopped stories story sure talk tell than
thank thanks their there these thing things think thinking those though thought through time times
today together tomorrow tonight tried turned under until usually very watch watching where which
while whole without wonder wondering words world would write writing written wrote years yesterday
your yours animal autumn beautiful bird birds blue breeze bright brown calm cloud clouds cold color
colors colour colours corner curious dance dark dawn dream dreamed dreams dusk earth fall flower
flowers forest fresh frost full funny gentle glad gold golden grass green grow growing hear hill
idea ideas imagine island kinds lake leaf leaves line lines lovely melody moon moonlight music
nice notice noticed ocean paint path pattern patterns picture piece poems question rain rainbow
river robin robins round season seasons shadow shadows shape shapes silver sing singing sings snow
soft song songs sound sparrow spring star stars storm stream summer sunlight sunrise sunset
surprise sweet tree trees tune walk walking warm water wave waves weather white wild wind wing
wings winter wood woods wren yellow garden kitchen hall room rooms attic porch balcony window roof
kettle clock mostly made matters afternoon better called comes days dear favorite favourite home hope letter love mind
minds much name next only poem want wanted week well what when will with would""".split())


def _tokens(text):
    return set(re.findall(r"[a-z][a-z'-]{3,}", str(text or "").lower()))


def _stem(w):
    return re.sub(r"(?:'s|ies|ing|ed|es|s|y)$", "", w)


def names(mind):
    """Everyone and every pet that lives there or that it knows, as words."""
    out = set()
    try:
        data = mind.people.load()
        for k, e in [(None, data["primary"])] + list(data["others"].items()):
            out |= {w for v in (k, (e or {}).get("name")) if v
                    for w in re.findall(r"[^\W\d_]{2,}", str(v).lower())}
    except Exception:
        pass
    try:
        from . import pets
        out |= {str(p["name"]).lower() for p in pets.all_pets(mind)}
    except Exception:
        pass
    return out


def _told(mind):
    """The words of everything anyone told it, or lived with it."""
    words = set()
    for store in PERSON_STORES:
        if store not in mind.stores:
            continue
        for r in _everything(mind, store):
            if r.get("own"):
                continue
            words |= _tokens(" ".join(str(x) for x in (
                r.get("text"), r.get("task"), r.get("question"),
                (r.get("src") or {}).get("quote")) if x))
            words |= _tokens(" ".join(str(e) for e in r.get("entities") or []))
    for r in _everything(mind, "experiences"):
        if r.get("with"):
            words |= _tokens(r.get("text")) | _tokens(" ".join(
                str(e) for e in r.get("entities") or []))
    return words


def plain(mind, text, known=None):
    """Nothing in this names anyone, or is nobody else's business."""
    text = str(text or "")
    if SENSITIVE.search(text) or _NUMBER.search(text):
        return False
    low = set(re.findall(r"[^\W\d_]{2,}", text.lower()))
    if low & (names(mind) if known is None else known):
        return False
    flat = " ".join(text.lower().split())
    return not any(" ".join(p.lower().split()) in flat for p in private_places(mind))


def fit_to_send(mind, text, given=""):
    """May this leave the house? `given` is what it was written from, already
    known to be its own; a word people used and `given` doesn't have stays."""
    if not str(text or "").strip():
        return False
    try:
        if not plain(mind, text):
            return False
        from . import freedom, outings
        if outings.gives_away(text, freedom.private_words(mind)):
            return False   # their street, their door (1.30)
        return not _says(text, _words_of(given), {_stem(w) for w in _told(mind)})
    except Exception:
        return False   # it can't tell: it stays


def _words_of(given):
    return {_stem(w) for w in _tokens(given)} | {_stem(w) for w in _COMMON}


def _says(text, ours, theirs):
    """Does it hold a word that is only its people's?"""
    return any(_theirs(_stem(w), theirs) for w in _tokens(text) if _stem(w) not in ours)


def _theirs(w, theirs):
    """Their word, or part of it: "chemo" for "chemotherapy"."""
    return w in theirs or len(w) >= 4 and any(
        t.startswith(w) or len(t) >= 5 and w.startswith(t) for t in theirs)


def its_own(mind, limit=14):
    """[(id, kind, text)]: what it may write from when it writes to someone
    outside: its own, and nobody else's."""
    from .body import place_name
    from .cognition.wander import _GRIM
    known, out, moments = names(mind), [], []
    for x in mind.live("experiences"):
        if not (x.get("with") or x.get("affect") or x.get("flag") or x.get("activity")) and \
                x.get("kind") in ("heard", "saw", "noticed"):
            where = place_name(mind, x["where"]) if x.get("where") else None
            moments.append((x["id"], "%s%s" % (str(x.get("text") or "").rstrip("."),
                                               " (in the %s)" % where if where else "")))
    ours, theirs = _words_of(" ".join(t for _i, t in moments)), {_stem(w) for w in _told(mind)}

    def add(rid, kind, text):
        if text and not _GRIM.search(text) and plain(mind, text, known) and \
                not _says(text, ours, theirs):   # it met the thing by itself, or nobody spoke of it
            out.append((rid, kind, " ".join(text.split())[:240]))
    for r in mind.live("tastes"):
        add(r["id"], "taste", r.get("text"))
    for r in mind.live("projects"):
        add(r["id"], "project", r.get("text"))
    for r in mind.live("works")[-4:]:
        if r.get("goes_out"):
            add(r["id"], "work", "I made a %s called \"%s\"." % (r.get("kind") or "thing",
                                                                 r.get("title") or "untitled"))
    for r in mind.live("dreams")[-6:]:
        if not r.get("with"):
            add(r["id"], "dream", r.get("text"))
    for rid, text in moments[-60:]:
        add(rid, "moment", text)
    kept, seen = [], set()
    for row in out[:6] + out[6:][-limit:]:
        if row[2] not in seen:
            seen.add(row[2])
            kept.append(row)
    return kept[:limit]
