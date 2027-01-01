"""Affect — what it feels like doing something (v1.7).

Before this, the mind's fear and weather were described and injected, and that
was all. They appeared in the context; they did not change it. That makes
affect a note about a feeling rather than a feeling: in anything that has
them, fear is what NARROWS attention, now, before any reasoning about it.

So charge is derived here — from how loud its fears are, how much of its
situation is against it, how recently it was wrong, and what its own body is
reporting — and two mechanical things follow:

- **Recall narrows.** Under charge it recalls fewer things and recalls them
  around what it dreads, instead of ranging widely. The same message gets a
  different context depending on the state the mind is in, which is the whole
  point and is readable straight out of the folder.
- **Fear stops being droppable.** Under charge the apprehension block is
  reserved above the trim line, because a frightened mind does not calmly
  discard the thing frightening it to make room.

Two limits are structural. Charge may only ever NARROW: it reduces what is
recalled and never raises it past what the host allowed, so affect can focus
the mind and never widen its reach. And the floor keeps it a mind rather than
a loop: even at full charge it still recalls something.

Derived at read time, never stored. No new file, no format change.
"""
from .intero import strain

FLOOR = 0.34          # at full charge it still recalls a third: narrowed, never blind
MIN_CHARGE = 0.25     # below this, nothing narrows: being busy is not being activated
HOT = 0.55            # charge at which fear stops being droppable under budget
BIAS_WORDS = 6        # content words of the loudest fear folded into the query


def charge(mind):
    """0.0 to 1.0: how activated the mind is right now. Loud fear counts most,
    then its own condition, then having recently been wrong. How hard each
    lands, and how long it lasts, is this mind's own (heart.py, 1.34), and
    being glad takes the edge off."""
    try:
        from . import heart
        loudest, recent_error, glad = heart.weight(mind)
        ease = 1.0 - heart.EASES * glad
    except Exception:
        loudest, recent_error, ease = 0.0, 0.0, 1.0
    try:
        body = strain(mind)
    except Exception:
        body = 0.0
    # Fear dominates on purpose: a loud enough fear must be able to narrow the
    # mind on its own, or the threshold is unreachable and the whole mechanism
    # is decoration. Body and recent error colour it; they cannot drive it.
    raw = (0.70 * loudest + 0.10 * recent_error) * ease + 0.20 * body   # its body it feels as it is
    return round(max(0.0, min(1.0, raw)), 4)


def recall_k(mind, base):
    """How many memories a charged mind brings. Narrowing only, and never
    below the floor — the host's setting is a ceiling affect cannot raise."""
    base = max(1, int(base))
    c = charge(mind)
    if c < MIN_CHARGE:
        return base   # the host's setting is exact until affect actually takes hold
    k = int(round(base * (1.0 - (1.0 - FLOOR) * c)))
    return max(1, min(base, k))


def bias(mind, query):
    """Under charge, recall happens AROUND what it dreads. The query keeps the
    person's words and gains the content words of the loudest fear, so what
    surfaces is coloured by the state the mind is in."""
    if charge(mind) < HOT:
        return query
    try:
        from .retrieval import _words
        from .heart import fear, read
        way = read(mind)
        fears = sorted(mind.live("apprehensions"), key=lambda r: -fear(mind, r, way))
        if not fears:
            return query
        words = sorted(_words(fears[0].get("text", "")))[:BIAS_WORDS]
        if not words:
            return query
        return ((query or "") + " " + " ".join(words)).strip()
    except Exception:
        return query


def hot(mind):
    """Charged enough that fear is no longer the first thing dropped."""
    return charge(mind) >= HOT


def note(mind):
    """A plain reading of the state, for the mind's own passes. Never a label
    it is invited to announce."""
    c = charge(mind)
    try:
        from .heart import gist
        also = gist(mind)
    except Exception:
        also = None
    return ("narrowed and alert: a lot is pulling at me at once" if c >= HOT else
            "somewhat keyed up, but still ranging" if c >= 0.25 else
            "settled, with room to wander") + ("; also " + also if also else "")


# How it is, for a body to show (v1.16). Worst first: a body in trouble shows
# that before anything else, as anything with a body does.
MOODS = ("hurt", "asleep", "tired", "uncomfortable", "alert", "surprised", "shaken", "keyed up",
         "sorry", "frustrated", "sad", "glad", "fond", "curious", "settled")


def mood(mind):
    """How it is right now, coarsely, for a body to SHOW: eyes, lights,
    posture, tone of voice. `{"label", "activation", "strain", "energy"}`:

    - `label`, worst first: hurt (damage), asleep (quiet hours, and nobody has
      spoken to it for half an hour; 1.23), tired (energy low), uncomfortable
      (heat or strain), alert (how activated it is), surprised (something just
      wasn't as it pictured, for a minute or so; 1.26), shaken, keyed up,
      sorry, frustrated, sad, glad or fond (for half an hour or so after
      something made it so, longer or shorter by its own way of feeling
      things; 1.34, 1.35), curious (something caught it, or there is something
      of its own it would like to do), else settled. What it keeps to itself
      (lonely, missing someone, hurt...) never shows here (emotions.py).
    - `activation` is the charge above, 0..1; `strain` is how much of its
      own condition is against it, 0..1; `energy` is its battery, 0..1, or
      None when there is no fresh reading.

    Derived at read time, never stored. It says how much, never what: no
    fear, want or need appears here by name, so showing it gives nothing of
    the person's away."""
    activation = charge(mind)
    try:
        body_strain = strain(mind)
    except Exception:
        body_strain = 0.0
    levels, energy = {}, None
    try:
        from . import body
        levels = {name: level for name, level, _n in body.read(mind)}
        if "body energy" in levels:
            sig = (mind.body_doc.load(default={}) or {}).get("signals", {}).get("energy") or {}
            energy = round(max(0.0, min(1.0, float(sig.get("value")))), 3)
    except Exception:
        pass
    wanting = False
    try:
        from .cognition import intend
        wanting = any(not r.get("need") for r in intend.offerable(mind))
    except Exception:
        pass
    asleep = False
    try:
        from . import quiet
        asleep = quiet.asleep(mind)
    except Exception:
        pass
    surprised = False
    try:
        from . import workspace
        surprised = workspace.surprised(mind)
    except Exception:
        pass
    felt = None
    try:
        from .heart import face
        felt = face(mind)
    except Exception:
        pass
    if levels.get("body damage") == "strained":
        label = "hurt"
    elif asleep:
        label = "asleep"   # quiet hours, and nobody has spoken to it for a while (1.23)
    elif levels.get("body energy") == "strained":
        label = "tired"
    elif "strained" in (levels.get("body heat"), levels.get("body strain")):
        label = "uncomfortable"
    elif activation >= HOT:
        label = "alert"
    elif surprised:
        label = "surprised"
    elif felt in ("surprised", "shaken"):
        label = felt
    elif activation >= MIN_CHARGE:
        label = "keyed up"
    elif felt:
        label = felt
    elif wanting:
        label = "curious"
    else:
        label = "settled"
    return {"label": label, "activation": activation, "strain": body_strain, "energy": energy}
