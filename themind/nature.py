"""Its own nature: no two minds alike
(v1.27, FORMAT.md 0.24, `nature.json`).

Two people raised in the same house, on the same days, turn out different.
Until now two minds that lived the same week would have ended it nearly the
same, because everything they became came from what happened to them. This is
the other half: how a mind leans before anything has happened, and how its
life then shapes that.

- **Drawn once, at birth.** Six leanings, each between two ends (curious or
  settled in its ways, bold or careful, drawn to company or at ease alone,
  playful or serious, steady or easily stirred, taking its time or quick),
  from the mind's own id. The same mind is always itself; another is not it.
- **Shaped by its life, slowly.** When it sleeps on a day, the day may move a
  leaning by a hundredth: laughter makes it a little more playful, trying
  something that then worked a little bolder. Never by more than a fifth in
  all, so it grows and stays someone.
- **A leaning, never a rule.** It tips what holds its attention, how often it
  wonders, how long it stays with a thought, what it comes to like. It never
  touches what keeps people safe or what is private, never what it was asked
  to do, and never the lines it doesn't cross (conduct.py).
- **Under the character you give it.** Your instructions say who your AI is.
  This is what is underneath; where the two differ, yours win. `set_nature`
  chooses it yourself, or turns it off.

A mind that was already living when this came grows into its nature over a
month, so nobody's companion changes overnight. One that arrives with an
identity of its own (`defaults=False`) is given none: only its life shapes it.

Start a new mind for each robot. Copying a folder is moving a mind, not
making another one: the copy is the same someone until their days differ.
"""
import hashlib

from .envelope import age_days, now_iso

# leaning -> (what it is like when high, what it is like when low)
DIALS = {
    "curious": ("curious", "settled in your ways"),
    "bold": ("quick to try things", "careful"),
    "sociable": ("happiest with company", "at ease on your own"),
    "playful": ("playful", "a little serious"),
    "steady": ("hard to rattle", "easily stirred"),
    "thoughtful": ("one to take your time over things", "quick to make up your mind"),
}
EVEN = 0.5
LEAST, MOST = 0.12, 0.88   # as born: a leaning, never an extreme
STEP = 0.01                # how far one day may move one
FAR = 0.2                  # and how far a whole life may
CLEAR = 0.11               # this far from the middle, it is worth saying
GROW_DAYS = 30.0


def drawn(mind_id):
    """The nature this id is born with: {leaning: 0..1}. Always the same."""
    out = {}
    for dial in DIALS:
        h = hashlib.sha256(("nature:%s:%s" % (mind_id, dial)).encode("utf-8")).digest()
        a = int.from_bytes(h[:4], "big") / 2.0 ** 32
        b = int.from_bytes(h[4:8], "big") / 2.0 ** 32
        out[dial] = round(LEAST + (MOST - LEAST) * (a * 0.65 + b * 0.35), 4)
    return out


def born_with(mind):
    """The nature it was born with: drawn from its id, or for a mind with
    parents (child.py), half its own and half from the two of them."""
    own = drawn(mind.manifest.mind_id)
    line = mind.manifest.data.get("lineage")
    given = line.get("born") if isinstance(line, dict) else None
    if isinstance(given, dict):
        for d in DIALS:
            v = _number(given.get(d))
            own[d] = own[d] if v is None else max(LEAST, min(MOST, v))
    return own


def _doc(mind):
    doc = mind.nature_doc.load(default={}) or {}
    return doc if isinstance(doc, dict) else {}


def _number(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return max(0.0, min(1.0, v)) if v == v else None


def _lived(doc):
    """What its days have done to each leaning, -FAR to FAR. A number that
    can't be read counts as nothing, and never costs it who it was born."""
    lived, out = doc.get("lived"), {}
    for d in DIALS:
        v = lived.get(d) if isinstance(lived, dict) else 0.0
        try:
            v = float(v or 0.0)
        except (TypeError, ValueError):
            v = 0.0
        out[d] = max(-FAR, min(FAR, v)) if v == v else 0.0
    return out


def _grown(mind):
    """How far it has grown into the nature it was given: 1 for a mind born
    with one, 0 to 1 over a month for one already living when this came."""
    t = mind.manifest.state.get("nature_from")
    return 1.0 if not isinstance(t, str) else min(1.0, age_days(t) / GROW_DAYS)


def read(mind):
    """How it leans now: {leaning: 0..1}, 0.5 being neither way."""
    try:
        chosen = mind.manifest.setting("nature")
        if chosen is False:
            return {d: EVEN for d in DIALS}
        chosen = chosen if isinstance(chosen, dict) else {}
        born = born_with(mind) if mind.manifest.setting("defaults", True) else {}
        lived = _lived(_doc(mind))
        k, out = _grown(mind), {}
        for d in DIALS:
            own = _number(chosen.get(d))
            base = own if own is not None else EVEN + (born.get(d, EVEN) - EVEN) * k
            out[d] = round(max(0.0, min(1.0, base + lived[d])), 4)
        return out
    except Exception:
        return {d: EVEN for d in DIALS}   # a damaged file never changes how it is


def lean(mind, dial, spread=0.15, nature=None):
    """A gentle multiplier around 1 for something this leaning tips."""
    v = (nature or read(mind)).get(dial, EVEN)
    return round(1.0 + (v - EVEN) * 2.0 * spread, 4)


def words(mind, nature=None):
    """How it leans, in a few words, the strongest first; or []."""
    n = nature or read(mind)
    clear = sorted((d for d in DIALS if abs(n[d] - EVEN) >= CLEAR),
                   key=lambda d: (-abs(n[d] - EVEN), d))[:3]
    return ["%s%s" % ("very " if abs(n[d] - EVEN) >= 0.3 and DIALS[d][n[d] < EVEN] in (
        "curious", "careful", "playful") else "", DIALS[d][n[d] < EVEN]) for d in clear]


def sentence(mind, nature=None):
    got = words(mind, nature)
    if not got:
        return None
    return "You are %s." % (got[0] if len(got) == 1 else ", ".join(got[:-1]) + " and " + got[-1])


def first_person(mind):
    s = sentence(mind)
    return s.replace("You are ", "I'm ").replace(" your ", " my ") if s else None


def choose(mind, value):
    """The host's say: a dict of leanings (0..1; the rest stay its own),
    False for none at all, or None (or True) for the nature it was born with."""
    if value is None or value is True:
        mind.manifest.set_setting("nature", True)
        return read(mind)
    if value is False:
        mind.manifest.set_setting("nature", False)
        return read(mind)
    if not isinstance(value, dict):
        raise ValueError("nature is a dict of leanings, False, or None")
    clean = {d: _number(v) for d, v in value.items() if d in DIALS and _number(v) is not None}
    if not clean:
        raise ValueError("no leaning by that name; they are: %s" % ", ".join(DIALS))
    mind.manifest.set_setting("nature", clean)
    return read(mind)


# ── shaped by its days ───────────────────────────────────────────────────────
def _pushes(mind, day, counts, lived):
    """{leaning: which way this day pushed it}, from what the day held. Only
    what stood out: an ordinary day leaves it as it is, or every mind would
    drift the same way and end up alike."""
    from .days import _on
    from .envelope import to_local
    out = {}

    def push(dial, by):
        out[dial] = out.get(dial, 0) + by
    moments = _on(mind, mind.live("experiences"), day)

    def today(t):
        dt = to_local(t, mind) if t else None
        return bool(dt) and dt.date() == day
    effects = [r for r in mind.live("effects") if r.get("effect") and today(r.get("followed_t"))]
    if any(r["effect"] == "laughed" for r in effects):
        push("playful", 1)
    if any(r["effect"] in ("better", "laughed") for r in effects):
        push("sociable", 1)
    if any(r["effect"] == "worse" for r in effects):
        push("bold", -1)
    if counts.get("own_done"):
        push("bold", 1)
    if counts.get("own_failed"):
        push("bold", -1)
    if counts.get("asked"):
        push("curious", 1)
    wrong = counts.get("urgent") or any(
        x.get("kind") == "felt" and "damage" in x.get("text", "") for x in moments)
    if wrong:
        push("steady", -1)
        push("playful", -1)
    elif moments and lived["steady"] < 0:
        push("steady", 1)      # a calm day mends what a bad one did, and no more
    if lived["sociable"] > 0 and moments and not any(x.get("with") for x in moments):
        push("sociable", -1)   # and a day alone, what company did
    try:
        if any(today(t.get("done_t")) for t in mind.live("thoughts")):
            push("thoughtful", 1)
    except Exception:
        pass
    try:
        from .mirrors import nudges
        for dial, way in nudges(mind, day).items():   # what people say it is like
            push(dial, way)
    except Exception:
        pass
    return {d: (1 if v > 0 else -1) for d, v in out.items() if v and d in DIALS}


def shape(mind, day, counts=None):
    """It slept on a day: let the day move it, a hundredth at most each way.
    Once per day. Returns what moved, {leaning: by}."""
    if getattr(mind, "readonly", False) or mind.manifest.setting("nature") is False:
        return {}
    doc = _doc(mind)
    if str(doc.get("through") or "") >= day.isoformat():
        return {}
    lived = _lived(doc)
    moved = {}
    for d, way in _pushes(mind, day, counts or {}, lived).items():
        left = 1.0 - (abs(lived[d]) / FAR if lived[d] * way > 0 else 0.0)
        new = max(-FAR, min(FAR, lived[d] + STEP * way * left))   # less, the further it has come
        if new != lived[d]:
            moved[d] = round(new - lived[d], 4)
            lived[d] = round(new, 4)
    mind.nature_doc.save({"born": born_with(mind), "lived": lived,
                          "through": day.isoformat(), "t": now_iso()})
    return moved
