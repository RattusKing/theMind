"""What matters to it, noticed from what it does
(v1.27, FORMAT.md 0.24, `values.jsonl`).

Nobody hands it a list of values. It finds out the way a person does: by
noticing, over time, what it keeps doing. It said it would remind Sam, and it
did, again and again, in busy moments too; one day it knows that keeping its
word matters to it. That is this:

- **Earned.** Something becomes a value after it has done it at least five
  times on at least three different days, and it deepens (taking hold, held,
  long held) with more of both. What it did is counted from its own records,
  when it sleeps on the day.
- **Its own order.** Which ones it comes to hold, and which matter most,
  comes from its life and a little from its nature (nature.py), so two minds
  end up caring in a different order.
- **"That wasn't like me."** When it does the opposite of something it
  holds (it missed a reminder, and its word matters to it), it knows. That
  goes to looking back (hindsight.py), and may become something it thinks
  through (cognition/think.py).
- **Its thinking is weighed against them,** and asked what matters to it, it
  can say, and say why.

They are about how it treats people and the world. None is about itself
staying on, being obeyed, or being needed, and none overrides anything:
"stop" still means stop, and what people ask of it still comes first. Only
how often is kept, never whose words or with whom.
"""
import re
from datetime import timedelta

from .envelope import det_pick, make_record, now_iso, to_local

MIN_DEEDS = 5
MIN_DAYS = 3
BACK_DAYS = 30        # the first time, how far back it looks
STAGES = ((0, "taking hold"), (15, "held"), (50, "long held"))
SHOWN = 3

# value -> (ways it might put it, the leaning that makes it take hold a
# little sooner, words that touch on it)
KINDS = {
    "word": (("Keeping my word matters to me.", "When I say I'll do something, I want to do it.",
              "I care about doing what I said I would."), "steady",
             "promise promised word reminder remind said forget late trust keep"),
    "care": (("Looking after the people around me matters to me.",
              "I care how the people I'm with are doing.",
              "Being there when someone's low matters to me."), "sociable",
             "sad upset help care worried lonely sick hurt comfort tired feel feeling"),
    "honesty": (("I'd rather say I don't know than guess.",
                 "Being honest matters to me, also about what I got wrong.",
                 "It matters to me to say what's true, even when it's less than I'd like."),
                "thoughtful", "honest truth true lie lying pretend sure know wrong mistake tell"),
    "discretion": (("What people trust me with stays with me, and that matters to me.",
                    "Keeping someone's private things private matters to me.",
                    "I care about not passing on what wasn't mine to pass on."), "bold",
                   "secret private record tell told anyone gossip trust"),
    "finding_out": (("Finding things out matters to me.",
                     "I'd rather ask or go and look than wonder.",
                     "I like knowing how things really are; I go and look."), "curious",
                    "why how know find learn look curious wonder explore new"),
    "lightness": (("Making someone laugh matters to me.",
                   "I care about there being some laughter in the house.",
                   "A bit of fun matters to me."), "playful",
                  "funny joke laugh fun silly play smile"),
    "home": (("I care about the house being safe.",
              "Looking after this home matters to me.",
              "It matters to me that nothing's left on or open that shouldn't be."), "steady",
             "oven stove door locked lights safe house home window tap left"),
    "trying": (("Not giving up on something hard matters to me.",
                "When something doesn't work, I'd rather try another way than leave it.",
                "I care about trying again."), "bold",
               "try trying again give hard fail failed difficult practice"),
}
_OWNED = re.compile(
    r"\bi(?:'m|\s+am)\s+not\s+(?:sure|certain)\b|\bi\s+(?:don'?t|do\s+not)\s+(?:actually\s+|really\s+)?"
    r"know\b|\bi\s+(?:was|got\s+(?:that|it))\s+wrong\b|\bmy\s+mistake\b|\byou'?re\s+right,?\s+i\b"
    r"|\bi\s+(?:can'?t|couldn'?t)\s+(?:remember|be\s+sure)\b", re.I)


# ── what it did, by day ──────────────────────────────────────────────────────
def deed(mind, kind):
    """Something it just did that no record of its own shows (it said it
    didn't know, it kept something off the record): counted, for the day."""
    if getattr(mind, "readonly", False) or kind not in KINDS:
        return
    day = to_local(now_iso(), mind).date().isoformat()
    doc = mind.manifest.state.setdefault("deeds", {})
    key = "%s:%s" % (day, kind)
    doc[key] = int(doc.get(key) or 0) + 1
    for old in sorted(doc)[:-80]:
        doc.pop(old, None)
    mind.manifest.save()


def said(mind, reply):
    """Its own words: did it own up to not knowing, or to being wrong?"""
    if _OWNED.search(str(reply or "")):
        deed(mind, "honesty")


def _deeds(mind):
    """[(value, date, +1 or -1, id)]: what it did that shows what matters to
    it, and what it did that goes against it."""
    from .privacy import _everything
    out = []

    def add(kind, t, way, rid):
        dt = to_local(t, mind) if t else None
        if dt:
            out.append((kind, dt.date(), way, rid))
    for r in mind.live("self_memory"):
        if r.get("kind") == "kept":
            add("word", r.get("t"), 1, r["id"])
    for r in _everything(mind, "messages"):
        if r.get("retired") == "delivered":
            add("word", r.get("archived_t"), 1, r["id"])
    for r in _everything(mind, "commitments"):
        if r.get("retired") == "missed":
            add("word", r.get("archived_t"), -1, r["id"])
        elif r.get("missed_t") and not r.get("retired"):
            add("word", r["missed_t"], -1, r["id"])
    tried = {}
    from .lessons import _about
    for r in sorted(_everything(mind, "intentions"), key=lambda r: r.get("archived_t") or ""):
        how = r.get("retired")
        if how not in ("done", "failed") or r.get("urgent") or r.get("need"):
            continue
        if r.get("commitment"):
            add("word", r.get("archived_t"), 1 if how == "done" else 0, r["id"])
        elif how == "done" and r.get("kind") in ("go", "look") and r.get("target_kind") != "person":
            add("finding_out", r.get("archived_t"), 1, r["id"])
        about = _about(r).lower()
        if tried.get(about):
            add("trying", r.get("archived_t"), 1, r["id"])   # it had failed at it, and went again
        tried[about] = how == "failed"
    for r in _everything(mind, "effects"):
        act, eff = r.get("act"), r.get("effect")
        if act in ("check", "encourage") and not r.get("open"):
            add("care", r.get("t"), -1 if eff == "worse" else 1, r["id"])
        elif act == "tell":
            add("home", r.get("t"), 1, r["id"])
        elif act == "ask":
            add("finding_out", r.get("t"), 1, r["id"])
        elif act == "say" and eff == "laughed":
            add("lightness", r.get("t"), 1, r["id"])
    return [d for d in out if d[2]]


def notice(mind, day):
    """It slept on a day: what did it do, again, that says what matters to
    it? Counts every day it hasn't yet, up to this one. Returns the values
    that just took hold."""
    if getattr(mind, "readonly", False) or not mind.manifest.setting("values", True):
        return []
    from datetime import date as _date
    st = mind.manifest.state
    try:
        since = _date.fromisoformat(st.get("values_through") or "")
    except (TypeError, ValueError):
        since = day - timedelta(days=BACK_DAYS)
    if since >= day:
        return []
    tally = {}
    for kind, d, way, rid in _deeds(mind):
        if since < d <= day:
            t = tally.setdefault(kind, {"n": 0, "days": set(), "against": 0, "last": []})
            if way > 0:
                t["n"] += 1
                t["days"].add(d.isoformat())
                t["last"].append(rid)
            else:
                t["against"] += 1
    for key, n in (st.get("deeds") or {}).items():
        d, _sep, kind = key.partition(":")
        if kind in KINDS and since.isoformat() < d <= day.isoformat():
            t = tally.setdefault(kind, {"n": 0, "days": set(), "against": 0, "last": []})
            t["n"] += min(3, int(n))      # a chatty day is not a whole character
            t["days"].add(d)
    recs = {r.get("value"): r for r in mind.stores["values"].load()}
    new = []
    for kind, t in tally.items():
        r = recs.get(kind)
        if r is None:
            if not t["n"]:
                continue
            r = make_record("va", {"kind": "inference", "ref": "what it did"}, salience=0.4,
                            text=det_pick("value:%s:%s" % (mind.manifest.mind_id, kind),
                                          KINDS[kind][0], 1)[0],
                            value=kind, deeds=0, days=0, against=0, last=[])
            recs[kind] = r
        was = holds(mind, r)
        r["deeds"] = int(r.get("deeds") or 0) + t["n"]
        r["days"] = int(r.get("days") or 0) + len(t["days"])
        r["against"] = int(r.get("against") or 0) + t["against"]
        r["last"] = (list(r.get("last") or []) + t["last"])[-6:]
        r["last_t"] = now_iso()
        r["salience"] = round(min(0.95, 0.3 + r["deeds"] / 60.0), 3)
        if holds(mind, r) and not was:
            r["held_t"] = now_iso()
            new.append(kind)
    if tally:
        mind.stores["values"].rewrite(list(recs.values()))
    st["values_through"] = day.isoformat()
    mind.manifest.save()
    return new


# ── what it holds ────────────────────────────────────────────────────────────
def holds(mind, r):
    """Has it done this often enough, on enough days, mostly that way?"""
    n, days, against = (int(r.get(k) or 0) for k in ("deeds", "days", "against"))
    return n >= MIN_DEEDS / _pull(mind, r.get("value"), 0.3) and days >= MIN_DAYS and \
        n >= 3 * against


def _pull(mind, value, spread, nature=None):
    """How much its nature leans it toward this one, around 1."""
    from .nature import lean
    if value == "discretion":
        spread = -spread   # the careful come to this one sooner, not the bold
    return lean(mind, KINDS[value][1], spread, nature) if value in KINDS else 1.0


def stage(r):
    n = int(r.get("deeds") or 0)
    return [name for least, name in STAGES if n >= least][-1]


def held(mind):
    """What matters to it, the most first: [{"value", "text", "stage",
    "deeds", "days", "against"}]."""
    from .nature import read
    nature, out = read(mind), []
    if not mind.manifest.setting("values", True):
        return out
    for r in mind.live("values"):
        if r.get("value") in KINDS and holds(mind, r):
            weight = min(60, int(r["deeds"])) ** 0.5 * _pull(mind, r["value"], 0.5, nature)
            out.append((weight, {"value": r["value"], "text": r["text"], "stage": stage(r),
                                 "deeds": int(r["deeds"]), "days": int(r["days"]),
                                 "against": int(r.get("against") or 0), "id": r["id"]}))
    return [v for _w, v in sorted(out, key=lambda x: (-x[0], x[1]["value"]))]


_WHY = {"word": "kept %d of the things I said I'd do", "care": "checked on people %d times",
        "honesty": "owned up to not knowing or being wrong %d times",
        "finding_out": "gone to look, or asked, %d times",
        "lightness": "made someone laugh %d times", "home": "watched over the house %d times",
        "trying": "gone back to something that hadn't worked %d times"}


def because(v):
    """Why it says so, in how often and over how long. Never how often it was
    trusted with something: to the rest of a small house, that alone would say
    there was something."""
    if v["value"] == "discretion":
        return "how often it has come up stays with me too"
    return "I've %s, over %d days" % (_WHY[v["value"]] % v["deeds"], v["days"])


def holds_kind(mind, kind):
    """The value it holds of this kind, or None."""
    return next((v for v in held(mind) if v["value"] == kind), None)


def touching(mind, text):
    """The value it holds that these words touch on most, or None."""
    from .retrieval import _words
    have, best = _words(text), None
    for v in held(mind):
        n = len(have & set(KINDS[v["value"]][2].split()))
        if n and (best is None or n > best[0]):
            best = (n, v)
    return best[1] if best else None


def lines(mind, everything=False):
    got = held(mind)
    return ["- %s (%s; %s)" % (v["text"].rstrip("."), v["stage"], because(v)) if everything
            else "- " + v["text"] for v in got[:5 if everything else SHOWN]]
