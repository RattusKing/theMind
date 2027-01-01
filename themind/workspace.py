"""The shared now: one live moment that every part of it reads
(v1.26, FORMAT.md 0.23, `now.json`).

Until now its parts worked beside each other: recall read the facts, mood
read the fears, wanting read the moments, each from its own store. A mind
that is awake has something they all share: what is in front of it right
now. This is that, as the global workspace theory describes it:

- **Things compete for it.** Something wrong, someone's face falling, a hand
  on its shoulder, a surprise, a reminder coming due, what its body feels, a
  fear gone loud, a want, a daydream. Each arrives with a strength and fades
  with its own half-life; what already holds the moment holds on a little.
- **It is small.** Three things at most. Something urgent, or a mind narrowed
  by fear, and there is room for one.
- **What wins reaches every part at once.** The reply's context, what it
  recalls (memories near what is on its mind come first), the thinking it
  does on its own (every pass is told what has its attention), what its mind
  wanders from, the face it shows, and the robot's state.
- **One thing leads to the next.** What holds the moment calls up the memory
  nearest to it, and that memory then competes for the moment too.

Only which things hold it is kept (`now.json`: ids, since when), never their
words: those are read from the records themselves, so something forgotten is
gone from its mind at once. And each thing keeps its own audience: what is on
its mind about Sam is told only to those who may hear it. Where it has to
be said to a part that reads for everyone, only its gist goes ("someone I'm
with seems upset").
"""
from .envelope import now_iso, age_days
from .privacy import audience

CAPACITY = 3
NARROWED = 1
FLOOR = 0.2            # fainter than this holds no one's attention
HOLD = 0.08            # what already holds the moment holds on a little
HOLD_MINUTES = 20.0
WINDOW_MINUTES = 60.0
CALLS_UP = 0.36        # how strongly a memory it called up competes
ONE_EACH = ("moment", "memory", "want", "someone", "talking", "surprise", "house", "thinking",
            "project")

# How long until something is half as strong in its mind, in minutes.
HALF = {"urgent": 60.0, "body": 30.0, "upset": 12.0, "touch": 4.0, "someone": 4.0,
        "talking": 2.0, "surprise": 25.0, "effect": 15.0, "due": 60.0, "house": 60.0,
        "fear": 1e9, "want": 1e9, "wandering": 25.0, "moment": 8.0, "memory": 10.0,
        "thinking": 45.0, "project": 15.0}
# What its nature tips, a little (nature.py). Never what is urgent, what its body
# feels, how someone is, or what it was asked to do: those weigh the same in every mind.
LEANS = {"surprise": "curious", "moment": "curious", "project": "curious", "someone": "sociable",
         "wandering": "thoughtful", "thinking": "thoughtful", "memory": "thoughtful"}
# What the reply already has a place of its own for.
ELSEWHERE = {"urgent", "upset", "body", "fear", "want", "talking", "due", "house", "thinking"}


def _item(key, kind, text, gist, strength, t=None, scope=None, of=()):
    """`of`: the moments this is about, which then don't compete beside it."""
    return {"key": key, "kind": kind, "text": " ".join(str(text or "").split()), "gist": gist,
            "raw": float(strength), "t": t, "with": scope, "of": tuple(of or ())}


def _own(rec):
    return [rec.get("who") or None]


# ── what is competing for it ─────────────────────────────────────────────────
def _moments(mind):
    from .feelings import DISTRESS
    from .tastes import liked
    fond = liked(mind)
    for x in reversed(mind.live("experiences")):
        t = x.get("last_t") or x.get("t")
        if age_days(x.get("t")) * 1440.0 > WINDOW_MINUTES:
            break
        w, a, kind = x.get("with") or None, x.get("affect"), x.get("kind")
        text = x.get("text", "")
        if isinstance(a, dict):
            if a.get("label") in DISTRESS:
                yield _item(x["id"], "upset", text, "someone I'm with seems upset", 0.75, t, w)
            continue
        if kind == "touched":
            yield _item(x["id"], "touch", text, "someone just touched me", 0.55, t, w)
        elif kind == "arrived" and text.endswith(" came in."):
            known = not text.startswith("Someone I didn't")
            yield _item(x["id"], "someone", text, "someone just came in" if known else
                        "someone I don't recognize just came in", 0.5 if known else 0.65, t, w)
        elif kind in ("left", "arrived"):
            continue
        else:
            catches = 0.08 if fond and (fond & {str(e).lower() for e in x.get("entities") or []}) \
                else 0.0   # something it likes catches its eye (1.27)
            yield _item(x["id"], "moment", text, "something that just happened",
                        0.55 * float(x.get("salience") or 0.4) + catches, t, w)


def _candidates(mind):
    """Everything that might be on its mind, each guarded: one part failing
    never empties the moment."""
    def urgent():
        from .wellbeing import urgent_now
        for r in urgent_now(mind):
            yield _item(r["id"], "urgent", r.get("what"), "something may be wrong", 1.0, r.get("t"))

    def body():
        from .body import felt
        for name, level, note in felt(mind):
            yield _item("felt:" + name, "body", note, note, 0.8 if level == "strained" else 0.35)

    def surprises():
        from . import imagine
        for s in imagine.surprises(mind, hours=2.0):
            yield _item(s["id"], "surprise", s["text"], s["gist"], 0.15 + s["strength"], s["t"],
                        s.get("with"), s.get("from"))

    def effects():
        for r in mind.live("effects"):
            if r.get("effect") and age_days(r.get("followed_t")) * 1440.0 <= WINDOW_MINUTES:
                yield _item(r["id"], "effect", r["text"], "something came of what I did",
                            0.6 if r["effect"] == "worse" else 0.42, r.get("followed_t"), _own(r),
                            r.get("roots"))

    def due():
        for r in mind.live("commitments"):
            mins = -age_days(r.get("due")) * 1440.0 if (r.get("due") or "") <= now_iso() else \
                _minutes_to(r.get("due"))
            if mins is not None and -30.0 <= mins <= 10.0:
                scope = _own(r) + [k for k in r.get("heard_by") or [] if k not in _own(r)]
                yield _item(r["id"], "due", "I said I'd %s: %s" % (
                    "remind them" if r.get("kind") == "remind" else "do something",
                    r.get("task", "")), "something I said I'd do is due", 0.6, scope=scope)

    def house():
        from . import home, household
        got = home.notices(mind)
        if got:
            live = [k for k in [None] + mind.people.others()
                    if household.lives_here(mind, k) and not household.is_child(mind, k)]
            yield _item("house:" + got[0]["key"], "house", got[0]["text"],
                        "something about the house", 0.6 if got[0].get("level") == "safety"
                        else 0.4, scope=live)

    def fears():
        from .heart import fear, read
        way = read(mind)
        for r in mind.live("apprehensions"):
            s = fear(mind, r, way)   # as hard as this mind feels it (1.34)
            if s >= 0.6:
                yield _item(r["id"], "fear", r.get("text"), "something I'm afraid of", 0.6 * s,
                            scope=audience(mind, r))

    def wants():
        for r in mind.live("own_desires"):
            yield _item(r["id"], "want", r.get("text"), "something I want",
                        0.4 * float(r.get("salience") or 0), scope=audience(mind, r))

    def wandering():
        for r in mind.live("dreams"):
            if age_days(r.get("t")) * 1440.0 <= WINDOW_MINUTES:
                yield _item(r["id"], "wandering", r.get("thought") or r["text"],
                            "somewhere my mind wandered", 0.34, r.get("t"), r.get("with"))

    def thinking():
        for r in mind.live("thoughts"):   # the question it is holding, and its last step (1.27)
            if r.get("state") == "open" and r.get("steps"):
                yield _item(r["id"], "thinking", "I'm thinking over \"%s\". %s" % (
                    r["question"].rstrip("."), r["steps"][-1]["text"]),
                    "something I'm thinking over", 0.44 if r.get("why") == "asked" else 0.36,
                    r.get("last_t"), r.get("with"))

    def project():
        from .privacy import audience as may
        for r in mind.live("projects"):
            if r.get("new") and age_days(r.get("new_t")) * 1440.0 <= WINDOW_MINUTES:
                yield _item(r["id"], "project", r["new"], "something of my own", 0.42,
                            r["new_t"], may(mind, r), [r["got"][-1].get("ref")])

    def talking():
        data = mind.people.load()
        for key, e in [(None, data["primary"])] + list(data["others"].items()):
            if isinstance(e, dict) and e.get("last_t") and age_days(e["last_t"]) * 1440.0 <= 5.0:
                name = mind.people.display(key)
                yield _item("talking:%s" % (key or ""), "talking", "I'm talking with %s." % name,
                            "I'm talking with someone", 0.6, e["last_t"], [key])

    for source in (urgent, body, lambda: _moments(mind), surprises, effects, due, house, fears,
                   wants, wandering, thinking, project, talking):
        try:
            for item in source():
                if item["text"]:
                    yield item
        except Exception:
            continue


def _minutes_to(iso):
    from .envelope import parse_iso, now
    dt = parse_iso(iso or "")
    return (dt - now()).total_seconds() / 60.0 if dt else None


def _doc(mind):
    doc = mind.now_doc.load(default={}) or {}
    return doc if isinstance(doc, dict) else {}


def _called_up(mind, doc):
    """The memory that what held the moment brought back, competing now."""
    b = doc.get("brought")
    if not isinstance(b, dict) or not b.get("id") or age_days(b.get("t")) * 1440.0 > 30.0:
        return None
    x = next((x for x in mind.live("experiences") if x["id"] == b["id"]), None)
    if x is None:
        return None
    from .body import describe
    return _item(x["id"], "memory", "This brought back: " + describe(mind, x),
                 "something it reminds me of", CALLS_UP, b["t"], x.get("with") or None)


# ── what holds it ────────────────────────────────────────────────────────────
def capacity(mind, items):
    """How much fits: three things, or one when something is urgent or fear
    has narrowed it."""
    from .affect import hot
    return NARROWED if any(i["kind"] == "urgent" for i in items) or hot(mind) else CAPACITY


def look(mind, save=True):
    """What is on its mind right now, strongest first: [{"key", "kind",
    "text", "gist", "strength", "since", "with"}]. Remembered (which, not
    what) so what holds the moment holds on a little."""
    doc = _doc(mind)
    held = {h["key"]: h for h in doc.get("holds") or [] if isinstance(h, dict) and h.get("key")}
    from . import nature
    leans = nature.read(mind)
    items = list(_candidates(mind))
    memory = _called_up(mind, doc)
    if memory:
        items.append(memory)
    for i in items:
        fade = 0.5 ** (age_days(i["t"]) * 1440.0 / HALF[i["kind"]]) if i["t"] else 1.0
        s = i["raw"] * fade * nature.lean(mind, LEANS[i["kind"]], nature=leans) \
            if i["kind"] in LEANS else i["raw"] * fade
        h = held.get(i["key"])
        if h and age_days(h.get("since")) * 1440.0 <= HOLD_MINUTES:
            s += HOLD
        i["strength"] = round(min(1.0, s), 3)
    items = sorted((i for i in items if i["strength"] >= FLOOR),
                   key=lambda i: -i["strength"])   # as strong: in the order they came up
    room, out, kinds = capacity(mind, items), [], set()
    seen = {x for i in items for x in i["of"]}   # said by what it led to, not twice
    for i in items:
        if len(out) >= room:
            break
        if (i["kind"] in ONE_EACH and i["kind"] in kinds) or \
                (i["key"] in seen and i["kind"] != "upset"):
            continue
        kinds.add(i["kind"])
        seen.add(i["key"])
        i["since"] = (held.get(i["key"]) or {}).get("since") or now_iso()
        out.append(i)
    if save and not getattr(mind, "readonly", False):
        _keep(mind, doc, out, held)
    return out


def _keep(mind, doc, out, held):
    keys = [i["key"] for i in out]
    if keys == [h.get("key") for h in doc.get("holds") or [] if isinstance(h, dict)]:
        return   # the same things on its mind: nothing to write
    top = out[0] if out else None
    old = (doc.get("holds") or [{}])[0]
    new = {"t": now_iso(), "holds": [{"key": i["key"], "kind": i["kind"], "since": i["since"]}
                                     for i in out], "brought": doc.get("brought")}
    if top and top["key"] != (old or {}).get("key") and top["kind"] in (
            "surprise", "moment", "touch", "someone", "effect", "wandering", "thinking"):
        x = _reminded(mind, top)
        if x:
            new["brought"] = {"id": x["id"], "by": top["key"], "t": now_iso()}
    mind.now_doc.save(new)


def _reminded(mind, item):
    """The older moment nearest to what is on its mind, from among those its
    audience was there for."""
    from .cognition.wander import _PLAIN, _names
    from .retrieval import _words
    want = _words(item["text"]) - _PLAIN - _names(mind) - {"pictured", "room", "usually"}
    if not want:
        return None
    best = None
    for x in mind.live("experiences"):
        if age_days(x.get("t")) < 1.0 or x.get("kind") in ("arrived", "left"):
            continue
        w = x.get("with") or None
        if w is not None and (item["with"] is None or not set(item["with"]) <= set(w)):
            continue
        have = _words(x.get("text", "")) | {str(e).lower() for e in x.get("entities") or []}
        n = sum(1 for a in want if any(a == b or (len(a) >= 5 and len(b) >= 5 and a[:5] == b[:5])
                                       for b in have))
        if n and (best is None or n * (0.4 + float(x.get("salience") or 0.4)) > best[0]):
            best = (n * (0.4 + float(x.get("salience") or 0.4)), x)
    return best[1] if best else None


# ── who hears of it ──────────────────────────────────────────────────────────
def may_hear(item, who, company=None):
    w = item["with"]
    if w is None:
        return item["kind"] not in ("fear", "want") or company is None
    if (who or None) not in w or (company or {}).get("strangers"):
        return False
    return all(o in w for o in (company or {}).get("others") or [])


def lines(mind, who=None, company=None, held=None, everything=False):
    """What is on its mind, for the reply: what this person may hear of, and
    only what isn't already said elsewhere in it (unless they ask)."""
    voice = bool(mind.manifest.setting("voice_inner_life", True))
    out = []
    for i in held if held is not None else look(mind):
        if not may_hear(i, who, company) or (i["kind"] == "fear" and not voice):
            continue
        if not everything and i["kind"] in ELSEWHERE:
            continue
        text = i["text"]
        if i["kind"] == "wandering" and not text.startswith(("My mind", "I dreamed")):
            text += " (a thought that came while your mind wandered)"
        elif i["kind"] == "wandering":
            text += " (imagined, not something that happened)"
        out.append("- " + text)
    return out


def gists(mind, but=()):
    """What has its attention, for the thinking it does on its own. Those
    parts read across everyone, so anything that is someone's goes in as its
    gist and not its words."""
    return [i["text"] if i["with"] is None else
            i["gist"][0].upper() + i["gist"][1:] + "." for i in look(mind) if i["kind"] not in but]


def bias(mind, query, who=None, company=None, held=None):
    """Recall leans toward what is on its mind: the query keeps the person's
    words and gains a few of its own."""
    from .cognition.wander import _PLAIN
    from .retrieval import _words
    for i in held if held is not None else look(mind):
        if i["kind"] in ("surprise", "effect", "due", "house", "upset", "wandering",
                         "thinking") and \
                i["strength"] >= 0.4 and may_hear(i, who, company):
            words = sorted(_words(i["text"]) - _PLAIN - _words(query) -
                           {"pictured", "usually", "minutes", "later", "earlier", "hour", "hours",
                            "seem", "seemed", "seems", "said", "remind"},
                           key=lambda w: (-len(w), w))[:3]
            return ((query or "") + " " + " ".join(words)).strip()
    return query


def surprised(mind, minutes=1.5):
    """Did something just turn out not to be as it pictured?"""
    from . import imagine
    return any(age_days(s.get("t")) * 1440.0 <= minutes for s in imagine.surprises(mind, hours=0.1))


# ── reaching every part ──────────────────────────────────────────────────────
# The thinking that is its own and ranges widely. Passes that check one thing
# against its evidence (extraction, consolidation, a contested memory) are told
# nothing: what is on its mind is no evidence of anything.
HEARS = {"reflect", "desire", "inner_state", "intend", "interest", "growth", "apprehend",
         "story", "reach", "think"}
LEANT = HEARS - {"apprehend", "story"} | {"wander", "self"}   # and these, how it leans (1.27)
STANDING = {"fear", "want"}   # always there, and those parts already read them


def tell(mind, purpose, user):
    """The prompt of a thinking pass, with what has its attention right now,
    and how this mind leans: the same material, thought about by someone else."""
    if purpose in LEANT:
        try:
            from . import nature
            way = nature.first_person(mind)
            if way:
                user += "\n\nHOW YOU LEAN (your temperament; let it colour what you make of " \
                    "this, never the facts): " + way
        except Exception:
            pass
    if purpose not in HEARS:
        return user
    try:
        held, but = look(mind), ("thinking",) if purpose == "think" else ()
        if not any(i["kind"] not in STANDING and i["kind"] not in but for i in held):
            return user
        return user + "\n\nWHAT HAS YOUR ATTENTION RIGHT NOW (let it weigh in what you " \
            "think about; it is no root of its own):\n" + \
            "\n".join("- " + g for g in gists(mind, but))
    except Exception:
        return user
