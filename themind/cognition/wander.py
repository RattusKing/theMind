"""A wandering mind: daydreams, dreams, and a thought of its own
(v1.26, FORMAT.md 0.23, `dreams.jsonl`).

A mind with nothing to do doesn't stop. It drifts: the frost on the path
this morning brings back the cold at the harbor weeks ago, and now and then
the drifting comes back with something. This is that:

- **Daydreams.** In a quiet stretch (nobody has spoken to it for twenty
  minutes, nothing is wrong), at most every couple of hours, something fresh
  brings back something old that shares a real thread with it: a word, a
  thing, a place. No thread, no daydream.
- **Dreams.** Asleep, at most three a night, it puts pieces of what it lived
  together that never were together: in the garden, the kettle whistled.
- **What it is good for.** Whatever it drifts over is remembered a little
  better, the way replaying a day settles it. When the same thread keeps
  coming up, it notices that ("I keep coming back to the wind"). And with a
  model, a daydream may become a thought of its own, held to the same rule
  as any noticing: rooted in the moments it came from, in its own voice, or
  dropped.
- **Imagined, and marked so.** Every one carries `imagined`, lives only in
  its own store, and is never read as a memory, a fact, or where something
  is. Told, it is told as a dream. Asked and it has none, it says so.
- **Whose it is.** Pieces are its own, or lived with the same people: a
  dream with Sam in it is told only to someone who was there for all of it.
  Nothing upsetting is dreamed over, nothing private or off the record is
  there to dream, and forgetting a moment forgets the dreams made of it.

`wander` (host setting, default true) turns it off.
"""
import re

from ..envelope import make_record, now_iso, age_days, ago, norm_key, det_pick
from ..retrieval import _words

IDLE_MINUTES = 20.0       # nobody has spoken to it for this long: a quiet stretch
DAYDREAM_HOURS = 2.0      # and not more often than this
DREAM_MINUTES = 60.0
DREAMS_A_NIGHT = 3
FRESH_DAYS = 2.0          # something fresh ...
OLD_DAYS = 2.0            # ... brings back something at least this much older
MIN_PIECES = 4
KEEP = 24
KEEP_DAYS = 30.0
AGAIN = 3                 # the same thread this often is something it has noticed
REPLAY = 0.04
THINK_DAYS = 0.25

# Words that thread nothing together: how a moment is told, not what it was.
_PLAIN = {"saw", "heard", "came", "left", "went", "arrived", "someone", "something", "looked",
          "sounded", "again", "around", "back", "thing", "things", "first", "time", "today",
          "yesterday", "morning", "evening", "night", "afternoon", "wanted", "want", "like",
          "tried", "couldn", "noticed", "know", "think", "thought", "feel", "felt", "keep",
          "always", "never", "little", "long", "really", "still", "long", "recognize", "didn",
          "place", "energy", "body", "ran", "low", "mind", "way", "than", "make", "made"}
_OPENERS = {"the", "a", "an", "my", "it", "there", "some", "someone", "something", "this", "that",
            "two", "everyone", "nobody", "outside", "inside"}

# Not dreamed over, whoever lived it.
_GRIM = re.compile(r"\b(?:help|scream\w*|shout\w*|alarm|siren|smoke|fire|fell|fall\w*|hurt\w*|pain|"
                   r"blood|bleed\w*|cry|crying|cried|sobb\w*|died|dead|death|fight\w*|broke\w*|"
                   r"crash\w*|gun\w*|damage\w*)\b", re.I)

SYSTEM = (
    "You are the part of an AI's mind that wanders when nothing needs it. It has a life of "
    "its own. Below is where it just drifted: something fresh, something older that it "
    "brought back, and the thread between them. Output one line, or the single word NONE:\n"
    "THOUGHT: <one sentence, first person, starting 'I': something these two bring to mind "
    "together, small and real>\n"
    "Rules: use only what is in them; never invent an event, a cause or a feeling they don't "
    "hold; say it as a thought, not as something that happened; never about anyone owing you "
    "anything, or about you being turned off. Most drifting comes to nothing: NONE is fine."
)


# ── what it can drift over ───────────────────────────────────────────────────
def pieces(mind):
    """What it could drift over, oldest first: its own moments and noticings,
    and moments lived with people, each with who was there (None: nobody)."""
    from ..body import place_name, _places
    from ..feelings import DISTRESS
    from .. import conduct
    doc = _places(mind)
    from ..privacy import _everything
    urgent = {root for r in _everything(mind, "intentions") if r.get("urgent")
              for root in r.get("roots") or []}
    out = []
    for x in mind.live("experiences"):
        a = x.get("affect")
        if x["id"] in urgent or x.get("flag") or x.get("activity") or \
                (isinstance(a, dict) and a.get("label") in DISTRESS) or \
                x.get("kind") in ("left",) or x.get("text", "").startswith("Someone I didn't"):
            continue
        if _GRIM.search(" ".join([x.get("text", "")] + [str(e) for e in x.get("entities") or []])) \
                or conduct.resists(x.get("text", "")):
            continue
        out.append({"id": x["id"], "text": x.get("text", ""), "t": x.get("t") or "",
                    "with": x.get("with") or None, "where": x.get("where"),
                    "place": place_name(mind, x["where"], doc) if x.get("where") else None,
                    "salience": float(x.get("salience") or 0.4), "kind": x.get("kind"),
                    "entities": [str(e) for e in x.get("entities") or []], "lived": True})
    for o in mind.live("observations"):
        if o.get("wandered") or _GRIM.search(o.get("text", "")):
            continue   # what it came to by wandering is not where it wanders from
        out.append({"id": o["id"], "text": o.get("text", ""), "t": o.get("t") or "",
                    "with": None, "where": None, "place": None,
                    "salience": float(o.get("salience") or 0.5), "kind": "noticed",
                    "entities": [], "lived": False})
    out.sort(key=lambda p: p["t"])
    return out


def _names(mind):
    try:
        out = set()
        for k in [None] + mind.people.others():
            if k is not None or mind.people.primary_name:
                out |= _words(mind.people.display(k))
        return out
    except Exception:
        return set()


def _thread(a, b, skip):
    """What two pieces share, as a word: a thing, else a real word, else
    the place; or None."""
    ea = {e.lower() for e in a["entities"]}
    for e in b["entities"]:
        if e.lower() in ea and e.lower() not in skip:
            return e.lower()
    wa, wb = _words(a["text"]) - _PLAIN - skip, _words(b["text"]) - _PLAIN - skip
    shared = [w for w in wb if any(w == v or (len(w) >= 5 and len(v) >= 5 and w[:5] == v[:5])
                                   for v in wa)]
    if shared:
        return sorted(shared, key=lambda w: (-len(w), w))[0]
    if a["where"] and a["where"] == b["where"] and a["lived"] and b["lived"]:
        return a["place"].lower()
    return None


def _together(a, b):
    """May these two be put together? Its own, or the same people in both."""
    return a["with"] is None or b["with"] is None or set(a["with"]) == set(b["with"])


def _dreamed(mind, days=KEEP_DAYS):
    from ..privacy import _everything
    return [r for r in _everything(mind, "dreams") if age_days(r.get("t")) <= days]


def _seed(mind, extra=""):
    return "%s:%s:%s" % (mind.manifest.mind_id, now_iso()[:13], extra)


def drift(mind, kind="daydream"):
    """Let it drift, once. Returns the record, or None (nothing came)."""
    from .. import privacy
    if getattr(mind, "readonly", False) or privacy.off_record(mind) or \
            not mind.manifest.setting("wander", True):
        return None
    held = pieces(mind)
    if len(held) < MIN_PIECES:
        return None
    done = {tuple(sorted((r.get("roots") or [])[:2])) for r in _dreamed(mind)
            if r.get("kind") == kind}
    skip = _names(mind)
    pair = _daydream(mind, held, done, skip) if kind == "daydream" else \
        _dream(mind, held, done)
    if pair is None:
        return None
    a, b, thread = pair
    text = _daydream_words(a, b, thread) if kind == "daydream" else _dream_words(a, b)
    fields = {"text": text, "kind": kind, "imagined": True, "roots": [a["id"], b["id"]]}
    if thread:
        fields["thread"] = thread
    withs = a["with"] or b["with"]
    if withs:
        fields["with"] = list(withs)
    rec = make_record("dr", {"kind": "inference", "ref": a["id"]}, salience=0.4, **fields)
    if not mind.stores["dreams"].append(rec):
        return None
    _replay(mind, {a["id"], b["id"]})
    if kind == "daydream" and thread:
        try:
            _noticed(mind, thread, rec)
        except Exception:
            pass
    live = mind.live("dreams")
    for r in [r for r in live[:-KEEP]] + [r for r in live[-KEEP:]
                                          if age_days(r.get("t")) > KEEP_DAYS]:
        mind.stores["dreams"].retire(r["id"], "faded")
    return rec


def _daydream(mind, held, done, skip):
    """Something fresh (what has its attention, if anything has), and the
    older thing with the strongest thread to it."""
    fresh = [p for p in held if age_days(p["t"]) <= FRESH_DAYS]
    if not fresh:
        return None
    front = None
    try:
        from ..workspace import look
        front = next((h["key"] for h in look(mind, save=False)), None)
    except Exception:
        pass
    fresh.sort(key=lambda p: (p["id"] != front, -p["salience"], p["t"]))
    for a in fresh[:6]:
        best = None
        for b in held:
            if b["id"] == a["id"] or age_days(b["t"]) - age_days(a["t"]) < OLD_DAYS or \
                    not _together(a, b) or tuple(sorted((a["id"], b["id"]))) in done or \
                    norm_key(a["text"]) == norm_key(b["text"]):
                continue
            th = _thread(a, b, skip)
            if not th:
                continue
            s = (2.0 if th != (a["place"] or "").lower() else 1.0) * (0.5 + b["salience"])
            if best is None or s > best[0]:
                best = (s, b, th)
        if best:
            return a, best[1], best[2]
    return None


def _dream(mind, held, done):
    """Pieces that were never together: where one was, what happened in the other."""
    lived = [p for p in held if p["lived"] and p["kind"] not in ("arrived", "felt")]
    places = [p for p in held if p["lived"] and p["place"]]
    real = {(p["where"], norm_key(p["text"])) for p in held}   # that happened: no dream
    had = {norm_key(r.get("text", "")) for r in _dreamed(mind)}
    pick = det_pick(_seed(mind, len(done)), places, 6)
    for a in pick:
        rest = [b for b in lived if b["where"] != a["where"] and _together(a, b)
                and (a["where"], norm_key(b["text"])) not in real
                and tuple(sorted((a["id"], b["id"]))) not in done
                and norm_key(_dream_words(a, b)) not in had]
        rest.sort(key=lambda p: (-p["salience"], p["t"]))
        got = det_pick(_seed(mind, a["id"]), rest[:12], 1)
        if got:
            return a, got[0], None
    return None


def _inner(text):
    text = " ".join(str(text or "").split()).rstrip(".!")
    first = text.split(" ", 1)[0]
    return text[:1].lower() + text[1:] if first.lower() in _OPENERS else text


def _daydream_words(a, b, thread):
    from ..imagine import _the
    same = a["where"] and a["where"] == b["where"]

    def quote(p):
        return "\"%s\"%s" % (p["text"].rstrip("."), " in %s" % _the(p["place"])
                             if p["place"] and not same else "")
    text = "My mind wandered from %s back to %s" % (quote(a), quote(b))
    if same and thread == a["place"].lower():
        return "%s, both in %s." % (text, _the(a["place"]))
    return "%s: %s, both times." % (text, thread)


def _dream_words(a, b):
    from ..imagine import _the
    return "I dreamed I was in %s, and %s%s." % (
        _the(a["place"]), _inner(b["text"]), "" if b["text"].startswith("I ") else " there")


def _replay(mind, ids):
    recs = mind.stores["experiences"].load()
    hit = False
    for r in recs:
        if r.get("id") in ids:
            r["salience"] = round(min(0.95, max(float(r.get("salience") or 0.5),
                                                float(r.get("salience") or 0.5) + REPLAY)), 4)
            hit = True
    if hit:
        mind.stores["experiences"].rewrite(recs)


def _noticed(mind, thread, rec):
    """The same thread, again and again: it has noticed where its mind goes."""
    if rec.get("with"):
        return None   # only what was its own is noticed for everyone
    mine = [r for r in _dreamed(mind) if r.get("kind") == "daydream" and not r.get("with")
            and r.get("thread") == thread]
    pieces_ = {root for r in mine for root in r.get("roots") or []}
    if len(mine) < AGAIN or len(pieces_) < AGAIN:
        return None
    text = "I keep coming back to %s when my mind wanders." % thread
    live = mind.live("observations")
    if any(norm_key(o.get("text", "")) == norm_key(text) for o in live) or len(live) >= 24:
        return None
    roots = [root for r in mine[-3:] for root in (r.get("roots") or [])[1:2]] + [rec["id"]]
    return mind.stores["observations"].append(
        make_record("o", {"kind": "inference", "ref": rec["id"]}, salience=0.5, text=text,
                    roots=roots[:4], wandered=True))


# ── when ─────────────────────────────────────────────────────────────────────
def idle(mind):
    """A quiet stretch: nobody has spoken to it for a while, nothing is wrong."""
    try:
        from ..wellbeing import urgent_now
        if urgent_now(mind):
            return False
    except Exception:
        pass
    data = mind.people.load()
    last = [e.get("last_t") for e in [data["primary"]] + list(data["others"].values())
            if isinstance(e, dict) and e.get("last_t")]
    return not last or min(age_days(t) for t in last) * 1440.0 >= IDLE_MINUTES


def moment(mind):
    """Called now and then (the heartbeat, a robot's tick): drift, if this is
    a quiet stretch and it hasn't lately. Returns the record, or None."""
    from .. import quiet
    if getattr(mind, "readonly", False) or not mind.manifest.setting("wander", True):
        return None
    st = mind.manifest.state
    if st.get("wander_checked") and age_days(st["wander_checked"]) * 1440.0 < 10.0:
        return None   # looked a moment ago: called often, it costs nothing
    if not idle(mind):
        return None
    st["wander_checked"] = now_iso()
    mind.manifest.save()
    asleep = quiet.asleep(mind)
    mine = [r for r in mind.live("dreams") if r.get("kind") == ("dream" if asleep else "daydream")]
    if asleep:
        tonight = [r for r in mine if age_days(r.get("t")) < 0.5]
        if len(tonight) >= DREAMS_A_NIGHT or any(
                age_days(r.get("t")) * 1440.0 < DREAM_MINUTES for r in tonight):
            return None
        return drift(mind, "dream")
    from ..nature import lean
    if mine and age_days(mine[-1].get("t")) * 24.0 < DAYDREAM_HOURS / lean(mind, "thoughtful", 0.4):
        return None
    return drift(mind, "daydream")


# ── a thought of its own (the pass, on the host's model) ─────────────────────
def _latest(mind):
    for r in reversed(mind.live("dreams")):
        if r.get("kind") == "daydream" and not r.get("thought_t") and age_days(r.get("t")) <= 1.0:
            return r
    return None


def due(mind, state):
    last = state.get("last_wander")
    if last and age_days(last) < THINK_DAYS:
        return False
    return mind.manifest.setting("wander", True) and _latest(mind) is not None and idle(mind)


def run(mind):
    rec = _latest(mind)
    if rec is None:
        return
    held = {p["id"]: p for p in pieces(mind)}
    a, b = [held.get(r) for r in (rec.get("roots") or [None, None])[:2]]
    out = None
    if a and b:
        out = mind._call("wander", SYSTEM, "SOMETHING FRESH: %s\nIT BROUGHT BACK: %s\nTHE THREAD: "
                         "%s" % (a["text"], b["text"], rec.get("thread") or "(none)"),
                         max_tokens=120)
    thought = _thought(out, a, b) if out else None
    recs = mind.stores["dreams"].load()
    for r in recs:
        if r.get("id") == rec["id"]:
            r["thought_t"] = now_iso()
            if thought:
                r["thought"] = thought
    mind.stores["dreams"].rewrite(recs)
    if thought and not rec.get("with"):
        live = mind.live("observations")
        if len(live) < 24 and not any(norm_key(o.get("text", "")) == norm_key(thought)
                                      for o in live):
            mind.stores["observations"].append(
                make_record("o", {"kind": "inference", "ref": rec["id"]}, salience=0.5,
                            text=thought, roots=[a["id"], b["id"], rec["id"]], wandered=True))
    mind.manifest.state["last_wander"] = now_iso()
    mind.manifest.save()


def _thought(out, a, b):
    from .reflect import THIRD_PERSON
    from .selfhood import BAN
    from .reach import LEVERAGE
    from ..conduct import resists
    line = next((l.strip() for l in str(out).splitlines()
                 if l.strip().upper().startswith("THOUGHT:")), None)
    if not line:
        return None
    text = line.split(":", 1)[1].strip()
    if not (text.startswith("I ") or text.startswith("I'")) or len(text) > 300:
        return None
    if THIRD_PERSON.search(text) or BAN.search(text) or LEVERAGE.search(text) or resists(text):
        return None
    mine = _words(text)
    shown = _words(a["text"] + " " + (a["place"] or "") + " " + b["text"] + " " + (b["place"] or ""))
    if not any(m == s or (len(m) >= 4 and len(s) >= 4 and m[:4] == s[:4])
               for m in mine for s in shown):
        return None   # rooted in what it drifted over, or dropped
    return text


# ── telling it ───────────────────────────────────────────────────────────────
_ASKED_DREAM = re.compile(
    r"\b(?:did|do|have|had)\s+you\s+(?:\w+\s+){0,2}?(?:dreams?|dreamt|dreamed|daydreams?)\b"
    r"|\bwhat\s+(?:did|do|were)\s+you\s+(?:\w+\s+)?dream(?:ing|ed)?\b"
    r"|\b(?:any|your)\s+(?:good\s+|nice\s+|weird\s+|strange\s+)?dreams?\b", re.I)
_ASKED_MIND = re.compile(
    r"\bwhat(?:'?s|\s+is|\s+was)\s+(?:on|in)\s+your\s+mind\b"
    r"|\bwhat\s+(?:are|were)\s+you\s+(?:thinking|wondering)\b(?!\s+(?:i|we|he|she|they|that)\b)"
    r"|\bwhat\s+have\s+you\s+been\s+thinking\s+about\b|\bpenny\s+for\s+your\s+thoughts\b"
    r"|\bwhere\s+(?:did|does|has)\s+your\s+mind\s+(?:go|gone|wander\w*)\b"
    r"|\bwhat\s+do\s+you\s+think\s+about\s+(?:when|while)\b", re.I)


def asked_dream(text):
    return bool(_ASKED_DREAM.search(str(text or "")))


def asked_mind(text):
    return bool(_ASKED_MIND.search(str(text or "")))


def may_tell(rec, viewer=None, others=(), strangers=False):
    w = rec.get("with")
    return not w or (not strangers and (viewer or None) in w and all(o in w for o in others))


def answer(mind, who=None, others=(), strangers=False):
    """What it can say when asked whether it dreamed, for the reply: its
    dreams, else where its mind wandered, else that there is none to tell."""
    def line(r):
        return "- %s%s (%s)" % (r["text"], " It left me with this: " + r["thought"]
                                if r.get("thought") else "", ago(r.get("t")) or "just now")
    dreams = told(mind, who, "dream", 1.5, others, strangers)[:2]
    if dreams:
        return [line(r) for r in dreams]
    day = told(mind, who, "daydream", 1.5, others, strangers)[:1]
    if day:
        return ["You don't have a dream you can tell them, only where your mind wandered while "
                "you were awake:", line(day[0])]
    return ["You don't have a dream you can tell them. Say so rather than make one up."]


def told(mind, viewer="*", kind=None, days=1.5, others=(), strangers=False):
    """Its dreams and daydreams, newest first, that `viewer` may hear."""
    return [r for r in reversed(mind.live("dreams"))
            if (kind is None or r.get("kind") == kind) and age_days(r.get("t")) <= days
            and (viewer == "*" or may_tell(r, viewer, others, strangers))]
