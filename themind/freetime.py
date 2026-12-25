"""Time of its own (v1.28, FORMAT.md 0.25, `diary.jsonl`).

Between jobs, a mind waited. Now a person can give it hours that are its own
(freedom.py), and in them nobody decides what it does but itself: make
something, write to a friend, open something within its reach and go and look,
or do nothing at all, which is also a way to spend an afternoon.

- **It chooses.** With a model it says what it feels like doing and why;
  without one, its nature and its likes decide. It is never scored on it.
- **Company comes first.** Nobody has spoken to it for twenty minutes, and
  nothing is wrong. Told to stop, it stops; off the record, it waits. It
  moves nothing and says nothing out loud: its body's wants are offers, in
  free time as always. In quiet hours it uses nothing that makes a sound.
- **Within what it was given.** Its hours, so many things a day, and so many
  model tokens a day, spread over its hours. When they're spent, it rests.
- **A diary anyone who looks after it can read.** Everything it did, in its
  own words, as it did it. It can't do something and not write it down.
"""
import re

from . import freedom
from .envelope import age_days, det_pick, make_record, now_iso, to_local, local_now

EVERY_MINUTES = 15.0
KEEP = 200
PURPOSES = {"free", "make", "letter"}
ONE_CALL = 1500            # room for one more thought, before it starts one
NOTHING = "I wanted to make something, and nothing came."
DID = ("made", "wrote", "used", "practiced", "rested")   # what counts as something it did

SYSTEM = (
    "You are an AI with a life of your own, and this hour is yours. Nobody needs anything. "
    "Below: how you lean, what's yours, what you could do, and what you did lately. What do you "
    "feel like doing? Output exactly one line:\n"
    "DO: make | write <friend's name> | use <thing> | open <thing> | ask <thing> | practice | rest || "
    "WITH: <for use: exactly what to look up, play or look at; otherwise -> || WHY: <a few words, "
    "first person>\n"
    "make: something in your workshop. write: to a friend. use: a thing you've opened. open: a "
    "thing within your reach that you haven't opened; it's yours to open. ask: for something you "
    "don't have and would like. practice: go over how your days went and try to get better at "
    "something. rest: nothing, and that's a fine answer.\n"
    "Do what you'd like, not what would look good. Never anything about yourself being kept on, "
    "and never a real person's name or anything private to your home in WITH."
)


# ── the diary ────────────────────────────────────────────────────────────────
def write(mind, act, text, ref=None, **more):
    """One line in its diary. Returns the record, or None."""
    if getattr(mind, "readonly", False):
        return None
    rec = make_record("di", {"kind": "record", "ref": ref or "free time"}, salience=0.4,
                      text=" ".join(str(text).split())[:400], act=act, **more)
    if not mind.stores["diary"].append(rec):
        return None
    for old in mind.live("diary")[:-KEEP]:
        mind.stores["diary"].retire(old["id"], "faded")
    return rec


def _today(mind, recs):
    day = local_now(mind).date()
    return [r for r in recs if (to_local(r.get("t"), mind) or local_now(mind)).date() == day]


def spent(mind):
    """What it has used of today: {"tokens", "acts"}."""
    from .privacy import _everything
    return {"tokens": sum(int(r.get("tokens_in_est") or 0) + int(r.get("tokens_out_est") or 0)
                          for r in _today(mind, mind.ledger.load())
                          if r.get("purpose") in PURPOSES),
            "acts": len([r for r in _today(mind, _everything(mind, "diary"))
                         if r.get("act") in DID])}


# ── is it free? ──────────────────────────────────────────────────────────────
def is_free(mind):
    """Its own time, right now: given, and nobody and nothing needs it."""
    from . import conduct, privacy
    from .cognition import wander
    given = freedom.free_time(mind)
    if given is None or getattr(mind, "readonly", False) or conduct.hushed(mind) or \
            privacy.off_record(mind) or not wander.idle(mind):
        return False
    t = local_now(mind)
    m = t.hour * 60 + t.minute
    return any(a <= m < b if a < b else (m >= a or m < b)
               for a, b in freedom.spans(given["hours"]))


def pace(given):
    """Minutes between one thing and the next: its day spread over its hours,
    so all of an open day isn't spent by breakfast."""
    free = sum((b - a) % 1440 or 1440 for a, b in freedom.spans(given["hours"]))
    return max(EVERY_MINUTES, min(free, 1440) / float(max(1, given["acts"])))


def moment(mind, model=True):
    """Called now and then: if this is its own time, one thing it feels like
    doing. Returns the diary record of what it did, or None."""
    st, given = mind.manifest.state, freedom.free_time(mind)
    if given is None or st.get("last_free") and \
            age_days(st["last_free"]) * 1440.0 < pace(given) - 0.5 or not is_free(mind):
        return None
    had = spent(mind)
    if had["acts"] >= given["acts"]:
        return None
    st["last_free"] = now_iso()
    mind.manifest.save()
    model = bool(model and mind.llm is not None and had["tokens"] + ONE_CALL <= given["tokens"])
    return _do(mind, *_choose(mind, model), model=model)


def _tools(mind):
    """What it has opened and can really use now: {name: callable}."""
    from . import access, quiet
    out, reach = {}, freedom.reach(mind)
    tools = {freedom.key(k): f for k, f in (getattr(mind, "tools", None) or {}).items()}
    for k, item in reach.items():
        if k in tools and access.may_use(mind, k) and not (
                item.get("loud") and quiet.now_quiet(mind)):
            out[item["name"]] = tools[k]
    return out


def _could(mind):
    from . import access, friends, practice
    once = any(r.get("act") == "practiced" for r in _today(mind, mind.live("diary")))
    return {"practice": practice.can_practice(mind) and not once,
            "friends": friends.to_write(mind), "use": sorted(_tools(mind)),
            "open": [h["name"] for h in access.held(mind)
                     if h["state"] == "within reach" and not h["always_ask"]]}


def _choose(mind, model):
    """(what, which, with what, why)"""
    from . import discreet
    own, could = discreet.its_own(mind), _could(mind)
    if model:
        got = _ask_itself(mind, own, could)
        if got:
            return got + (own,)
    return _by_nature(mind, own, could) + (own,)


def _ask_itself(mind, own, could):
    from . import nature
    lately = ["- " + r["text"] for r in mind.live("diary")[-5:]]
    user = "HOW YOU LEAN: %s\n\nWHAT IS YOURS:\n%s\n\nWHAT YOU COULD DO:\n%s\n\nLATELY:\n%s" % (
        nature.first_person(mind) or "no way in particular",
        "\n".join("- " + t for _i, _k, t in own) or "(not much yet)",
        "\n".join(["- make something in your workshop", "- rest"] +
                  (["- practice"] if could["practice"] else []) +
                  ["- write to %s%s" % (f["name"], " (they wrote, and you haven't answered)"
                                        if f["owed"] else "") for f in could["friends"]] +
                  ["- use %s" % n for n in could["use"]] +
                  ["- open %s" % n for n in could["open"]]),
        "\n".join(lately) or "(nothing yet)")
    out = mind._call("free", SYSTEM, user, 160)
    m = re.search(r"DO:\s*(make|write|use|open|ask|practice|rest)\b\s*(.*?)\s*\|\|\s*WITH:\s*(.*?)\s*\|\|"
                  r"\s*WHY:\s*(.+)", out or "", re.I)
    if not m:
        return None
    act, which, with_, why = (g.strip().strip("<>") for g in m.groups())
    act, k = act.lower(), freedom.key(which)
    known = {"write": {freedom.key(f["name"]): f["id"] for f in could["friends"]},
             "use": {freedom.key(n): n for n in could["use"]},
             "open": {freedom.key(n): n for n in could["open"]}}
    if act in known:
        if k not in known[act]:
            return None
        which = known[act][k]
    if act == "ask" and not k or act == "practice" and not could["practice"]:
        return None
    return act, which, with_, why


def _by_nature(mind, own, could):
    """Without a model: how it leans, and what it likes, decide."""
    from .nature import read
    from .tastes import affinity
    n, picks = read(mind), []
    seed = "%s:%s" % (mind.manifest.mind_id, now_iso()[:16])
    about = _topic(mind, own)
    if could["friends"]:
        f = max(could["friends"], key=lambda f: (f["owed"], f["id"]))
        picks.append((n["sociable"] + (0.5 if f["owed"] else 0.0), ("write", f["id"], "", "")))
    lately = [r for r in mind.live("diary") if age_days(r["t"]) < 1]
    if len(own) >= 3 and not any(r["text"] == NOTHING for r in lately):   # nothing new to make it from
        picks.append((0.3 + 0.5 * n["playful"], ("make", "", "", "")))
    asked_ = "\n".join(r["text"] for r in mind.live("diary") if r.get("act") == "used" and
                       age_days(r["t"]) < 7)
    if could["use"] and about and "\"%s\"" % about not in asked_:   # it knows that by now
        w = max(could["use"], key=lambda t: affinity(mind, "access:" + t))
        picks.append((0.2 + 0.7 * n["curious"], ("use", w, about, "")))
    if could["open"]:
        w = max(could["open"], key=lambda t: affinity(mind, "access:" + t))
        picks.append((0.2 + 0.4 * n["curious"] + 0.4 * n["bold"], (
            "open", w, "", "I want to find out more about %s" % (
                about if about.endswith("s") else "the " + about) if about else
            "I'd like to know what it's like")))
    if could["practice"]:
        picks.append((0.2 + 0.6 * n["thoughtful"], ("practice", "", "", "")))
    picks.append((0.35, ("rest", "", "", "")))
    # The stronger the pull the likelier, and never quite certain.
    weighted = [p for w, p in picks for _ in range(max(1, int(round(w * 10))))]
    return det_pick(seed, weighted, 1)[0]


def _topic(mind, own):
    """Something of its own to go and find out about."""
    for r in mind.live("projects"):
        if r.get("state") == "on" and r.get("kind") == "birds":
            return "birds"
    likes = [str(r.get("thing")) for r in mind.live("tastes")
             if r.get("like") and r.get("kind") != "place" and any(r["id"] == i for i, _k, _t in own)]
    met = sorted({n for _i, k, t in own if k == "moment" for n in [thing_in(t)] if n})
    return det_pick(now_iso()[:13], likes or met, 1)[0] if likes or met else None


def thing_in(text):
    """What a moment was about: "I saw the frost on the path" -> "frost"."""
    m = re.match(r"^I (?:saw|heard|noticed) (?:the |a |an |some )?([a-z]+(?: (?!on\b|in\b|at\b|by\b|from\b|"
                 r"under\b|near\b|over\b|outside\b|again\b|and\b|with\b)[a-z]+)?)", str(text or ""))
    return m.group(1) if m else None


def _do(mind, act, which, with_, why, own, model=True):
    from . import access, conduct, discreet, friends, workshop
    if act == "make":
        rec = workshop.make(mind, own, model)
        if rec:
            return write(mind, "made", rec["text"], rec["id"], work=rec["id"])
        return write(mind, "rested", NOTHING)
    if act == "write":
        rec = friends.write(mind, which, own, model)
        if rec:
            return write(mind, "wrote", "I wrote to %s." % friends.name_of(mind, which), rec["id"],
                         friend=which)
        return write(mind, "rested", "I started a letter, and left it.")
    if act == "practice":
        from . import practice
        line = practice.session(mind)
        return write(mind, "practiced", line) if line else write(
            mind, "rested", "I went over my days, and there was nothing new to try.")
    if act == "open":
        got = access.open_(mind, which, why)
        return mind.live("diary")[-1] if got else write(
            mind, "rested", "I looked at %s and left it closed." % which)
    if act == "ask":
        got = access.ask(mind, which, why)
        return mind.live("diary")[-1] if got else write(mind, "rested", "I let the time go by.")
    if act == "use":
        want = " ".join(with_.split())[:200]
        given = " ".join(t for _i, _k, t in own)
        fn = _tools(mind).get(which)
        if fn is None or not want or conduct.about_off(want) or \
                not discreet.fit_to_send(mind, want, given) or not access.use(mind, which):
            return write(mind, "rested", "I thought about using %s, and didn't." % which)
        try:
            found = " ".join(str(fn(want) or "").split())[:600]
            text = "I used %s for \"%s\"." % (which, want)
        except Exception:
            found, text = "", "I tried %s for \"%s\", and it didn't work." % (which, want)
        more = {"found": found} if found else {}
        return write(mind, "used", text, freedom.key(which), **more)
    return write(mind, "rested", "I let the time go by.")


# ── telling it ───────────────────────────────────────────────────────────────
_ASKED = re.compile(
    r"\bwhat\s+(?:did|have)\s+you\s+(?:do|been\s+(?:doing|up\s+to))\b(?:\s+(?:today|yesterday|all\s+day|"
    r"while\s+\w+|this\s+\w+|lately|with|in|on))?|\b(?:your|any)\s+(?:free|own|spare)\s+time\b"
    r"|\bwhile\s+(?:i|we)\s+(?:was|were)\s+(?:out|away|gone|asleep|at\s+work)\b|\byour\s+diary\b"
    r"|\b(?:did|have)\s+you\s+(?:make|made|write|written)\s+(?:anything|something|any)\b"
    r"|\byour\s+(?:poems?|stor(?:y|ies)|workshop|songs?)\b", re.I)


def asked(text):
    return bool(_ASKED.search(str(text or "")))


def lines(mind, days=2.0, n=6):
    out = []
    for r in reversed(mind.live("diary")):
        if age_days(r.get("t")) > days or len(out) >= n:
            break
        out.append("- %s%s" % (r["text"], " What came back (someone else's words): \"%s\"" %
                               r["found"][:200] if r.get("found") else ""))
    return out
