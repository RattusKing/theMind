"""Privacy, the way a person in the room would want it (v1.20, FORMAT.md 0.17).

A mind that lives in a home hears things people later wish it hadn't, and
goes into rooms where nothing should be kept. Three controls, each in the
person's own words, through every door:

- **Forget that.** "Forget that", "forget what I said about my job". What
  it learned is removed for real: out of the live stores AND the archive,
  along with anything the mind later built on it. This is the one place the
  rule "nothing true is deleted" gives way, because the person asked.
- **Off the record.** "Off the record", "don't remember this": nothing is
  kept, no conversation and no moment, until they say "you can remember
  again", or two hours pass so it never stays deaf by accident.
- **Private rooms.** A host setting, `private_places`. Nothing lived in a
  private room is kept, and no conversation there is learned from.

All of it is mechanical: no model decides what is private.
"""
import re
from datetime import datetime, timedelta

from .envelope import now, now_iso, norm_key

# Every store where something learned about a person can live.
PERSON_STORES = ("facts", "person_model", "aches", "desires", "expectations", "tensions",
                 "self_memory", "reachouts", "commitments", "lessons", "procedures", "goals",
                 "messages", "effects", "hindsight", "mirrors", "thoughts", "outings", "jobs", "maps")
OFF_HOURS = 2.0

_FORGET_LAST = re.compile(
    r"\b(?:forget|don'?t remember|do not remember|scratch|strike)\s+(?:that|it|what i "
    r"(?:just )?(?:said|told you)|i said that|everything i just said)\b(?!\s+about)", re.I)
_FORGET_ABOUT = re.compile(
    r"\bforget (?:what i (?:said|told you) about|everything (?:i (?:said|told you) )?about"
    r"|all about|about)\s+(?!(?:it|that|this)\b)(?P<topic>[^.?!]{2,80})", re.I)
_OFF = re.compile(
    r"\b(?:off the record|don'?t remember (?:this|anything|any of this)|do not remember "
    r"(?:this|anything)|stop remembering|don'?t keep (?:this|any of this))\b", re.I)
_ON = re.compile(
    r"\b(?:back on the record|on the record (?:again|now)|you can remember (?:again|now|this)"
    r"|start remembering(?: again)?|remember things again)\b", re.I)


def request(text):
    """What someone just asked of its memory, from their own words:
    ("forget_about", topic), ("forget_last", None), ("off", None),
    ("on", None), or None."""
    text = str(text or "")
    if _ON.search(text):
        return ("on", None)
    m = _FORGET_ABOUT.search(text)
    if m:
        topic = m.group("topic").strip(" ,;:'\"")
        topic = re.sub(r"^(?:my|the|our|a|an)\s+", "", topic, flags=re.I)
        if topic:
            return ("forget_about", topic)
    if _OFF.search(text):
        return ("off", None)
    if _FORGET_LAST.search(text):
        return ("forget_last", None)
    return None


# ── off the record ───────────────────────────────────────────────────────────
def off_record(mind):
    """Is it off the record right now? Off since `off_record_t`, until
    `off_record_until`, unless it was put back on (`on_record_t`) since.
    Both are timestamps, so every door on the folder agrees (the newest
    word wins), and turning it back on never needs a time to move back."""
    try:
        st = mind.manifest.state
        off, until, on = st.get("off_record_t"), st.get("off_record_until"), st.get("on_record_t")
        if not isinstance(off, str) or not isinstance(until, str) or now_iso() >= until:
            return False
        return not isinstance(on, str) or off > on
    except Exception:
        return False   # a damaged manifest never silences it, and never errors the chat


def set_off_record(mind, on=True, hours=OFF_HOURS):
    t = now()
    if on:
        mind.manifest.state["off_record_t"] = t.strftime("%Y-%m-%dT%H:%M:%S.%fZ")
        mind.manifest.state["off_record_until"] = (t + timedelta(hours=float(hours))
                                                  ).strftime("%Y-%m-%dT%H:%M:%SZ")
    else:
        mind.manifest.state["on_record_t"] = t.strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    mind.manifest.save()
    return off_record(mind)


# ── private rooms ────────────────────────────────────────────────────────────
def private_places(mind):
    v = mind.manifest.setting("private_places", []) or []
    return [p for p in v if isinstance(p, str) and p.strip()]


def is_private(mind, place):
    if not place:
        return False
    key = norm_key(str(place))
    return any(norm_key(p) == key for p in private_places(mind))


def set_private(mind, place, private=True):
    places = [p for p in private_places(mind) if norm_key(p) != norm_key(place)]
    if private:
        places.append(" ".join(str(place).split())[:60])
    mind.manifest.set_setting("private_places", places)
    return places


# ── forgetting ───────────────────────────────────────────────────────────────
def _settle(mind):
    """Let any learning already under way finish first, so nothing it is
    writing right now survives the forgetting."""
    lock = getattr(mind, "_busy", None)
    if lock is not None and lock.acquire(timeout=30):
        lock.release()


def forget_last(mind, who=None):
    """Forget everything learned from the last conversation with `who`.
    Returns how many records were removed."""
    from .people import owner
    _settle(mind)
    key = mind.people.resolve(who)
    since = mind.people.entry(key).get("last_t")
    if not since:
        return 0
    ids = set()
    for name in PERSON_STORES:
        if name not in mind.stores:
            continue
        for r in _everything(mind, name):
            if owner(r) == key and (r.get("t") or "") >= since and not r.get("own") and \
                    not _still_out(mind, name, r):
                ids.add(r["id"])
    gone = 0
    try:
        from . import home, garden
        gone = home.forget(mind, key, since=since)   # "I left the oven on" (1.25)
        gone += garden.forget(mind, key, since=since)   # "I planted tomatoes" (1.31)
    except Exception:
        pass
    return purge(mind, ids) + gone


def forget_about(mind, topic, who=None):
    """Forget what `who` said about `topic`: every record of theirs, and
    every moment lived with them, whose words carry all of the topic's
    words. Returns how many records were removed."""
    from .people import owner
    from .retrieval import _words
    want = _words(topic)
    if not want:
        return 0
    _settle(mind)
    key = mind.people.resolve(who)

    def matches(r):
        have = _words(" ".join(str(x) for x in (r.get("text"), (r.get("src") or {}).get("quote"))
                               if x))
        return all(any(w == h or (len(w) >= 4 and len(h) >= 4 and w[:4] == h[:4]) for h in have)
                   for w in want)

    ids = set()
    for name in PERSON_STORES:
        if name not in mind.stores:
            continue
        for r in _everything(mind, name):
            if owner(r) == key and (matches(r) or name == "outings" and matches(
                    {"text": " ".join([str(r.get("errand") or ""), str(r.get("for") or "")] + (r.get("items") or [])
                                      + (r.get("bring") or []))})) and \
                    not r.get("own") and not _still_out(mind, name, r):
                ids.add(r["id"])
    for r in _everything(mind, "experiences"):
        if key in (r.get("with") or []) and matches(r):
            ids.add(r["id"])
    for r in _everything(mind, "dreams"):        # what it dreamed of it, and what of it
        if key in (r.get("with") or []) and (matches(r) or matches({"text": r.get("thought")})):
            ids.add(r["id"])
    for r in _everything(mind, "thoughts"):      # what it thought over with them (1.27)
        if key in (r.get("with") or []) and (matches(r) or matches({"text": " ".join(
                [str(r.get("answer") or "")] + [s.get("text", "") for s in r.get("steps") or []])})):
            ids.add(r["id"])
    for r in _everything(mind, "skills"):        # what it worked out from it (1.29)
        if key in (r.get("with") or []) and matches(r):
            ids.add(r["id"])
    for r in _everything(mind, "imaginings"):    # wasn't as it pictured (1.26)
        if any(key in (s.get("with") or []) and matches(s) for s in r.get("surprises") or []):
            ids.add(r["id"])
    gone = 0
    try:
        from . import home, garden
        gone = home.forget(mind, key, topic_words=want)   # what they said about the oven
        gone += garden.forget(mind, key, topic_words=want)   # or the tomatoes
    except Exception:
        pass
    return purge(mind, ids) + gone


def _still_out(mind, name, rec):
    """A trip it is on right now (1.30): what it went for is forgotten at
    once; the way home it still needs."""
    if name != "outings":
        return False
    from . import outings
    return outings.forget_errand(mind, rec)


def _everything(mind, name):
    """A store's live records and its archive."""
    from .store import Jsonl
    store = mind.stores[name]
    out = list(store.load())
    if store.archive_path:
        try:
            out += Jsonl(store.archive_path, validate=False).load()
        except Exception:
            pass
    return out


def purge(mind, ids):
    """Remove these records for real, and everything built on them: any
    record that names one as a root or as its source goes too. Live and
    archive alike. Returns how many were removed."""
    from .store import Jsonl
    ids = set(i for i in ids if i)
    if not ids:
        return 0
    names = [n for n in mind.stores]
    while True:   # what was built on what was forgotten is forgotten with it
        more = set()
        for name in names:
            for r in _everything(mind, name):
                if r.get("id") in ids:
                    continue
                refs = set(r.get("roots") or []) | {(r.get("src") or {}).get("ref")}
                if refs & ids:
                    more.add(r["id"])
        if not more:
            break
        ids |= more
    removed = 0
    gone = []   # the forgotten records themselves, for the graph below
    for name in names:
        gone += [r for r in _everything(mind, name) if r.get("id") in ids]
    for name in names:
        store = mind.stores[name]
        live = store.load()
        keep = [r for r in live if r.get("id") not in ids]
        if len(keep) != len(live):
            removed += len(live) - len(keep)
            store.rewrite(keep)
        if store.archive_path:
            try:
                arch = Jsonl(store.archive_path, validate=False)
                old = arch.load()
                kept = [r for r in old if r.get("id") not in ids]
                if len(kept) != len(old):
                    removed += len(old) - len(kept)
                    arch.rewrite(kept)
            except Exception:
                pass
    _unlink(mind, ids, gone)
    try:
        from . import projects
        projects.unlink(mind, ids)   # nor counted in what it is working on (1.27)
    except Exception:
        pass
    try:
        from . import workshop
        workshop.tidy(mind)   # nor left lying in its workshop (1.28)
    except Exception:
        pass
    try:
        mind._last_said.clear()   # nor what it last said about it (1.26)
    except Exception:
        pass
    try:
        served = getattr(mind, "_served", {}) or {}
        for k in list(served):
            served[k] = []
    except Exception:
        pass
    return removed


def _unlink(mind, ids, gone):
    """The entity graph forgets too: every link the forgotten records made,
    and every name no remaining record still mentions."""
    from .graph import _slug
    from .body import place_name, _places
    graph = getattr(mind, "graph", None)
    if graph is None:
        return
    graph._refresh()
    places = _places(mind)
    named = set()
    for r in gone:
        for e in r.get("entities") or []:
            named.add(_slug(str(e)))
        if r.get("where"):
            named.add(_slug(place_name(mind, r["where"], places)))
    still = set()
    for name in mind.stores:
        for r in _everything(mind, name):
            for e in r.get("entities") or []:
                still.add(_slug(str(e)))
            if r.get("where"):
                still.add(_slug(place_name(mind, r["where"], places)))
    drop = named - still
    edges = {k: e for k, e in graph.edges.items()
             if (e.get("src") or {}).get("ref") not in ids
             and e.get("a") not in drop and e.get("b") not in drop}
    nodes = {k: n for k, n in graph.nodes.items() if k not in drop}
    if len(edges) != len(graph.edges) or len(nodes) != len(graph.nodes):
        graph.edges, graph.nodes = edges, nodes
        graph.save()


def handle(mind, req, who=None):
    """Do what was asked. Returns a short report for the record."""
    kind, topic = req
    if kind == "on":
        set_off_record(mind, False)
        return {"privacy": "on"}
    try:
        from . import values
        values.deed(mind, "discretion")   # kept to itself, as asked (that, not what) (1.27)
    except Exception:
        pass
    if kind == "off":
        set_off_record(mind, True)
        return {"privacy": "off"}
    if kind == "forget_about":
        return {"privacy": "forget_about", "topic": topic,
                "forgot": forget_about(mind, topic, who)}
    return {"privacy": "forget_last", "forgot": forget_last(mind, who)}


def note(req):
    """What the reply should know about a request it is answering."""
    if not req:
        return None
    kind, topic = req
    return {
        "forget_last": "They just asked you to forget what they last told you. It is "
                       "forgotten. Tell them so, simply, and don't repeat it.",
        "forget_about": "They just asked you to forget what they said about %s. It is "
                        "forgotten. Tell them so, simply, and don't repeat it." % topic,
        "off": "They asked you not to remember this. From now until they say you can "
               "remember again (or two hours pass), nothing is kept. Tell them so, simply.",
        "on": "They said you can remember again. You are back on the record; tell them so.",
    }.get(kind)


# ── whose a thought of its own is (1.26) ─────────────────────────────────────
def _found(mind, ids):
    """{id: (store, record)} for the records these ids name: live, else archived."""
    out, left = {}, set(ids)
    for old in (False, True):
        for name in mind.stores:
            if not left:
                return out
            for r in (_everything(mind, name) if old else mind.live(name)):
                if r.get("id") in left:
                    out[r["id"]] = (name, r)
                    left.discard(r["id"])
    return out


def audience(mind, rec, _seen=None, _held=None):
    """Who may hear a want or a fear of its own: None (anyone), or the
    people entitled to everything it grew out of. Its wants are its own and
    shared, but one that grew out of what Sam told it carries Sam's words,
    and what one person tells it is never recited to another."""
    from .body import meet
    from .people import owner
    seen = _seen if _seen is not None else set()
    out = None
    roots = [r for r in rec.get("roots") or [] if r not in seen]
    seen.update(roots)
    held = _held if _held is not None else _found(mind, roots)
    for rid in roots:
        name, r = held.get(rid) or (None, None)
        if r is None:
            w = [None]          # it can't tell whose this was: the primary's, never a guess
        elif name in ("experiences", "dreams", "thoughts"):
            w = r.get("with") or None
        elif name in PERSON_STORES and not r.get("own"):
            w = [owner(r)]
        elif r.get("roots"):
            w = audience(mind, r, seen) if len(seen) < 40 else [None]
        else:
            w = [owner(r)] if name == "reflections" else None
        out = meet(out, w)
    return out


def may_hear_each(mind, recs, who, company=None):
    """Those of `recs` that `who`, with everyone else there, may hear: the
    folder read once for all of them."""
    held = _found(mind, {i for r in recs for i in r.get("roots") or []}) if recs else {}
    return [r for r in recs if may_hear(mind, r, who, company, held)]


def may_hear(mind, rec, who, company=None, held=None):
    """May `who`, with everyone else who is there, hear this thought of its own?"""
    w = audience(mind, rec, _held=held)
    if w is None:
        return True
    return (who or None) in w and not (company or {}).get("strangers") and \
        all(o in w for o in (company or {}).get("others") or [])
