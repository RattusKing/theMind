"""Long-running goals it helps with (v1.25, FORMAT.md 0.22, `goals.jsonl`).

Some things take weeks: drinking more water, walking every day, learning
Spanish, keeping the plants alive. "Help me drink more water." "My goal is
to walk every day." "I'm trying to read more." It keeps the goal, in their
words, and keeps an eye on it with them:

- **Progress, from what actually happened.** A day counts when it saw them
  do it (the camera saw Sam drinking), when it did it itself for the
  household (it watered the plants), when something they asked it to do
  about it got done, or when they said so ("I went for a walk today").
  For a goal about doing less ("quit smoking"), only their word counts.
  "On 4 of the last 7 days."
- **Encouragement, never nagging.** At most every other day, alone with
  them, in the daytime, and only on a day it hasn't seen progress yet. It
  offers; the host's model says it in its persona, lightly, once.
- **Ended in their words.** "You can stop helping me with the water."
  "I gave up on Spanish." "I reached my goal of walking every day."

Goals are theirs: served to them, and in company only where everyone there
heard them set it.
"""
import re

from .envelope import make_record, now_iso, age_days, local_now, to_local

DAYS = 7
NUDGE_DAYS = 2.0
NUDGE_HOURS = (9, 20)
MAX_SHOWN = 3

_FREQ = (r"\b(?:more|less|fewer|enough|every|each|daily|regularly|better|healthier|earlier|"
         r"on\s+time|at\s+least|a\s+day|a\s+week|a\s+night|again|each\s+day|every\s+day)\b")
_STRONG = (r"(?:learn|quit|get\s+better\s+at|cut\s+(?:down|back)\s+on|stop\s+\w+ing|"
           r"keep\s+(?:the\s+|my\s+|our\s+)?\w+(?:\s+\w+)?\s+alive|keep\s+fit|stay\s+fit|lose\s+weight|"
           r"save\s+(?:money|up)|practi[cs]e|exercise|meditate|stretch|study|"
           r"get\s+in\s+shape|stay\s+in\s+shape|stay\s+hydrated|keep\s+up\s+with)")
_WEAK = (r"(?:drink|eat|walk|run|jog|read|sleep|go\s+to\s+bed|get\s+to\s+bed|get\s+up|wake\s+up|"
         r"go\s+(?:for\s+(?:a\s+)?)?(?:walks?|runs?|swim(?:s|ming)?|outside)|get\s+(?:more\s+)?"
         r"(?:sleep|exercise|rest|outside)|take\s+(?:my|the|their)\s+(?:pills|medicine|meds|"
         r"vitamins)|call|write|spend|be|cook|clean|tidy|remember\s+to|keep|stay)")
_GOAL = [
    re.compile(r"\bmy\s+(?:new\s+)?goal\s+is\s+to\s+(?P<g>[^.!?]{3,80})", re.I),
    re.compile(r"\bhelp\s+me\s+(?:to\s+)?(?P<g>(?:%s|%s)\b[^.!?]{0,80})" % (_STRONG, _WEAK), re.I),
    re.compile(r"\bi'?m\s+trying\s+to\s+(?P<g>(?:%s|%s)\b[^.!?]{0,80})" % (_STRONG, _WEAK), re.I),
    re.compile(r"\bi(?:\s+(?:really\s+)?(?:want|need|would\s+like)|'d\s+(?:really\s+)?like)\s+to\s+(?P<g>(?:%s|%s)\b"
               r"[^.!?]{0,80})" % (_STRONG, _WEAK), re.I),
]
_LESS = re.compile(r"^(?:quit|stop|cut\s+(?:down|back)|drink\s+less|eat\s+less|spend\s+less)|"
                   r"\b(?:less|fewer)\b", re.I)
_END = re.compile(
    r"\b(?:(?:you\s+can\s+)?stop\s+helping\s+me\s+(?:with|to)\s+|i\s+(?:gave|give|have\s+given|"
    r"'ve\s+given)\s+up\s+(?:on\s+)?|i\s+don'?t\s+need\s+(?:any\s+)?(?:help|your\s+help)\s+"
    r"(?:with|to)\s+(?:the\s+)?|(?P<won>i\s+(?:reached|hit|achieved|made|met)\s+my\s+goal\s+(?:to|of)\s+))"
    r"(?P<g>[^.!?]{2,80})", re.I)
_GENERIC = {"more", "less", "fewer", "enough", "every", "each", "daily", "regularly", "better",
            "healthier", "earlier", "time", "least", "day", "week", "night", "again", "keep",
            "stay", "get", "help", "start", "stop", "quit", "learn", "practice", "practise", "try",
            "really", "much", "lot", "little", "bit", "alive", "good", "well", "way", "thing",
            "things", "stuff", "make", "sure", "down", "back", "cut", "want", "need", "like",
            "remember", "goal", "anymore", "any", "with", "able", "lose", "save", "take",
            "spend", "go", "have", "one", "two", "three", "times", "fit", "shape", "keep"}
_IRREGULAR = {"drank": "drink", "drunk": "drink", "ate": "eat", "eaten": "eat", "went": "go",
              "gone": "go", "ran": "run", "slept": "sleep", "read": "read", "wrote": "write",
              "written": "write", "took": "take", "did": "do", "done": "do", "had": "have",
              "spent": "spend", "woke": "wake", "got": "get", "kept": "keep", "fed": "feed",
              "swam": "swim", "rode": "ride", "made": "make", "smoked": "smoke", "smoking": "smoke",
              "jogging": "jog", "jogged": "jog", "walks": "walk", "studied": "study"}
_DID = re.compile(r"\b(?:i|we)\s+(?:just\s+|already\s+|finally\s+|actually\s+)?(?:have\s+|'ve\s+)?"
                  r"(?P<v>(?!(?:wanted|needed|tried|forgot|missed|skipped|planned|hoped|meant|"
                  r"intended|decided|failed|wished|used)\b)\w+ed|drank|ate|went|ran|slept|read|wrote|"
                  r"took|did|had|spent|woke|got|kept|fed|swam|rode|made|done|finished)\b", re.I)
_DIDNT = re.compile(r"\b(?:i\s+)?(?:did\s*n'?t|did\s+not|have\s*n'?t|haven'?t|have\s+not|no|zero)\s+"
                    r"(?:had\s+|have\s+|any\s+)?(?:a\s+)?(?P<v>\w+)", re.I)


def keywords(text):
    """What a goal (or a moment) is about: stemmed content words, without
    the words every goal has."""
    from .procedures import _stem, _PRONOUNS
    from .retrieval import _words
    out = set()
    for w in _words(text or ""):
        if w in _PRONOUNS:
            continue
        w = _IRREGULAR.get(w, w)
        w = _stem(w)
        w = _IRREGULAR.get(w, w)
        if w not in _GENERIC and len(w) >= 3:
            out.add(w)
    return out


def parse(text):
    """Their goal, in their words, or None."""
    from .commit import _theirs
    text = " ".join(str(text or "").split())
    for i, pat in enumerate(_GOAL):
        m = pat.search(text)
        if not m:
            continue
        g = re.split(r"\s*(?:,\s*(?:please|okay|ok|will\s+you)|\s+please)\b", m.group("g"))[0]
        g = g.strip(" ,;:-")
        if i > 0 and not re.match(_STRONG, g, re.I) and not re.search(_FREQ, g, re.I):
            continue   # "help me find my keys" is a favor, not a goal
        if g and keywords(g):
            return _theirs(g)[:100]
    return None


def _of(mind, who):
    from .people import of
    return of(mind.live("goals"), who)


def _match(mind, who, text):
    have = keywords(text)
    best = None
    for r in _of(mind, who):
        hit = len(have & set(r.get("keywords") or []))
        if hit and (best is None or hit > best[0]):
            best = (hit, r)
    return best[1] if best else None


def _today(mind):
    return local_now(mind).strftime("%Y-%m-%d")


def _date(mind, iso):
    try:
        return to_local(iso, mind).strftime("%Y-%m-%d")
    except Exception:
        return None


def set_goal(mind, goal, who=None, heard_by=None, quote=None):
    """Keep a goal of theirs. Returns its id (the same goal again is the same one)."""
    goal = " ".join(str(goal or "").split())[:100]
    kw = keywords(goal)
    if not goal or not kw:
        return None
    for r in _of(mind, who):
        if set(r.get("keywords") or []) == kw:
            return r["id"]
    name = mind.people.display(who) if who or mind.people.primary_name else None
    fields = {"text": "%s's goal: %s." % (name, goal) if name else "Their goal: %s." % goal,
              "goal": goal, "keywords": sorted(kw), "less": bool(_LESS.search(goal)),
              "said_days": []}
    if who:
        fields["who"] = who
    if heard_by:
        fields["heard_by"] = list(heard_by)
    rec = make_record("gl", {"kind": "exchange", "quote": (quote or goal)[:200], "ref": None},
                      salience=0.75, **fields)
    return rec["id"] if mind.stores["goals"].append(rec) else None


def _said_today(mind, rec_id):
    recs = mind.stores["goals"].load()
    day = _today(mind)
    for r in recs:
        if r.get("id") == rec_id and day not in (r.get("said_days") or []):
            r["said_days"] = ((r.get("said_days") or []) + [day])[-60:]
            mind.stores["goals"].rewrite(recs)
            return True
    return False


def heard(mind, text, who=None, heard_by=None):
    """A goal set or ended, or progress they told it about. Returns
    ("set" | "ended" | "reached" | "progress", goal id) or None."""
    from . import body
    text = " ".join(str(text or "").split())
    if not text:
        return None
    m = _END.search(text)
    if m:
        r = _match(mind, who, m.group("g"))
        if r:
            won = bool(m.group("won"))
            mind.stores["goals"].retire(r["id"], "reached" if won else "ended")
            if won:
                name = mind.people.display(who) if who or mind.people.primary_name else "They"
                body.experience(mind, "%s reached their goal: %s." % (name, r.get("goal")),
                                kind="happened", present=[name] if who or
                                mind.people.primary_name else None, source="exchange",
                                intensity=0.7)
            return ("reached" if won else "ended", r["id"])
    g = parse(text)
    if g:
        rid = set_goal(mind, g, who, heard_by, quote=text)
        return ("set", rid) if rid else None
    if "?" in text:
        return None
    for r in _of(mind, who):
        kw = set(r.get("keywords") or [])
        if r.get("less"):
            hit = any(keywords(x.group("v")) & kw for x in _DIDNT.finditer(text))
        else:
            hit = bool(_DID.search(text)) and bool(keywords(text) & kw) and \
                not _DIDNT.search(text)
        if hit and _said_today(mind, r["id"]):
            return ("progress", r["id"])
    return None


def days_done(mind, rec, days=DAYS):
    """The local dates in the last `days` days that count for this goal."""
    from .privacy import _everything
    kw = set(rec.get("keywords") or [])
    who = rec.get("who")
    out = {d for d in rec.get("said_days") or [] if d}
    if not rec.get("less"):
        for x in mind.live("experiences"):
            if age_days(x.get("t")) > days:
                continue
            act = x.get("activity") if isinstance(x.get("activity"), dict) else {}
            theirs = who in (x.get("with") or []) or (act and act.get("who") == who) or \
                (x.get("kind") == "did" and not act)
            if not theirs:
                continue
            words = keywords("%s %s" % (x.get("text", ""), act.get("label", "") if act else ""))
            if words & kw:
                d = _date(mind, x.get("t"))
                if d:
                    out.add(d)
        for c in _everything(mind, "commitments"):
            if c.get("retired") not in ("done", "kept") or age_days(c.get("archived_t")
                                                                    or c.get("t")) > days:
                continue
            if keywords(c.get("task", "")) & kw:
                d = _date(mind, c.get("archived_t") or c.get("t"))
                if d:
                    out.add(d)
    since = local_now(mind).date()
    keep = set()
    for d in out:
        try:
            from datetime import date
            y, mo, da = (int(v) for v in d.split("-"))
            if 0 <= (since - date(y, mo, da)).days < days:
                keep.add(d)
        except Exception:
            continue
    return sorted(keep)


def progress_words(mind, rec):
    n = len(days_done(mind, rec))
    try:
        span = (local_now(mind).date() - to_local(rec.get("t"), mind).date()).days + 1
    except Exception:
        span = DAYS
    span = min(DAYS, max(1, span))
    return "on %d of the last %d day%s" % (n, span, "" if span == 1 else "s")


def active(mind, who=None):
    """[{"id", "goal", "since", "progress", "days"}] for `who`."""
    from .envelope import ago
    return [{"id": r["id"], "goal": r.get("goal"), "since": ago(r.get("t")),
             "progress": progress_words(mind, r), "days": days_done(mind, r)}
            for r in _of(mind, who)]


def lines(mind, who=None, audible=None):
    from .envelope import ago
    out = []
    for r in _of(mind, who)[-MAX_SHOWN:]:
        if audible and not audible(r):
            continue
        out.append("- %s (set %s): %s." % (r.get("goal")[0].upper() + r.get("goal")[1:],
                                            ago(r.get("t")) or "recently",
                                            progress_words(mind, r)))
    return out


def _gone_before(mind, key):
    """How encouraging them has gone before (effect.py), to go about it better."""
    try:
        from . import effect
        said = effect.hint(mind, key, "encourage")
        return " " + said if said else ""
    except Exception:
        return ""


def nudge(mind, present_keys, strangers=False, messages=None):
    """A light word of encouragement about a goal, to its owner alone with
    it: {"id", "text", "kind": "goal", "who", "goal", "messages"}, or None."""
    from . import conduct, quiet
    from .inject import build_context
    keys = list(present_keys or [])
    if strangers or len(keys) != 1 or conduct.hushed(mind) or quiet.now_quiet(mind):
        return None
    h = local_now(mind).hour
    if not NUDGE_HOURS[0] <= h < NUDGE_HOURS[1]:
        return None
    key = keys[0]
    today = _today(mind)
    st = mind.manifest.state.get("goal_nudged") or {}
    for r in _of(mind, key):
        last = st.get(r["id"])
        if last and age_days(last) < NUDGE_DAYS:
            continue
        if age_days(r.get("t")) < 0.5:
            continue   # just set: they know
        if today in days_done(mind, r):
            continue   # already done today: nothing to say
        mind.manifest.state.setdefault("goal_nudged", {})[r["id"]] = now_iso()
        mind.manifest.save()
        name = mind.people.display(key) if key or mind.people.primary_name else "them"
        msgs = [dict(m) for m in (messages or [])]
        try:
            ctx = build_context(mind, None, mind.budget_tokens, who=key, company=None)
        except Exception:
            ctx = ""
        extra = (ctx + "\n\n" if ctx else "") + (
            "[SOMETHING %s IS WORKING ON: %s (%s). If it fits, encourage them once, lightly, the "
            "way a friend would, in a sentence. Never nag, never guilt, and let it go if they "
            "don't want to talk about it.%s]" % (name.upper(), r.get("goal"),
                                                 progress_words(mind, r), _gone_before(mind, key)))
        for m in msgs:
            if m.get("role") == "system" and isinstance(m.get("content"), str):
                m["content"] = m["content"] + "\n\n" + extra
                break
        else:
            msgs = [{"role": "system", "content": extra}] + msgs
        msgs.append({"role": "user", "content": "(You're thinking about their goal.)"})
        return {"id": "gl_%s" % r["id"], "text": "Encourage %s: %s." % (name, r.get("goal")),
                "kind": "goal", "who": name, "goal": r.get("goal"), "messages": msgs}
    return None


def encouraged(mind, rec_id, text):
    from . import body
    gid = str(rec_id or "")[3:]
    r = next((x for x in mind.live("goals") if x.get("id") == gid), None)
    if not r or not (text or "").strip():
        return False
    who = r.get("who")
    name = mind.people.display(who) if who or mind.people.primary_name else None
    rid = body.experience(mind, "I encouraged %s about their goal: %s." % (
        name or "them", r.get("goal")), kind="did", present=[name] if name else None,
        source="self")
    from . import effect
    effect.did(mind, "encourage", who, "I encouraged %s to %s" % (name or "them", r.get("goal")),
               about=r.get("goal"), ref=rid)   # does anything come of it? (1.26)
    return bool(rid)
