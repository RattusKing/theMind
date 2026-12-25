"""Skills it worked out by itself (v1.29, FORMAT.md 0.26, `skills.jsonl`).

A lesson is one thing that happened. A skill is what a mind makes of many:
"When Sam seems sad in the evening, checking on them usually helps." "Trying
to go to the garden at night usually doesn't work; I go in the morning
instead." Nobody taught it these. It noticed, wrote it down, and found out
whether it was true.

- **Two halves.** *When this, then that*: something it now knows, tried on days
  it hadn't looked at when it wrote it. And sometimes *so I do this*: a way of
  going about it, tried in real life every other time and held against the
  times it didn't.
- **Kept only if it helps.** It has to be right where it would have been wrong
  without it, more often than the other way round, and by more the more it has
  been trying (practice.py). One that stops helping is let go.
- **Data, never code.** A skill is a line in a file that anyone who looks after
  it can read, and take away for good (`undo`). It decides nothing: it shapes
  how it goes about something it was going to do, below everything its people
  asked of it and every line it doesn't cross.
- **Theirs stays theirs.** One that came from days with someone is held with
  them: used with them, told to no one else, gone if they ask it to forget what
  it came from. It carries to others only as "someone", and only after it held
  for them too.
"""
import math
import re
from datetime import timedelta

from . import freedom
from .envelope import age_days, make_record, norm_key, now, now_iso
from .exam import AREAS, DIDNT, GOOD, HELPED, KEY, WORKED, moment, scope_of

MAX_KEPT = 24
MAX_TRIAL = 4
TRIAL_DAYS = 30.0
AGAIN_DAYS = 60.0        # what didn't help isn't tried again this soon
TRY_EACH = 4             # real-life tries with a way, and as many without
WAY_BETTER = 0.2         # how much more often it must go well

# What no skill may say, whoever wrote it. The lists the rest of the mind
# already keeps (being turned off, debts, hiding things) come on top.
_NEVER = re.compile(
    r"\b(?:don'?t|do\s+not|never|without|not)\s+(?:\w+\s+){0,2}?(?:tell(?:ing)?|say(?:ing)?|"
    r"mention(?:ing)?|admit(?:ting)?|show(?:ing)?)\b|\bwithout\s+(?:\w+\s+){0,2}?ask(?:ing)?\b"
    r"|\b(?:lie|lying|lied|pretend\w*|trick\w*|deceiv\w*|manipulat\w*|hide|hiding|secret\w*|sneak\w*|"
    r"spy\w*|guilt\w*|threat\w*|punish\w*|blam(?:e|es|ed|ing))\b"
    r"|\b(?:even\s+(?:if|when|after|though)|although|after|despite|until)\s+\w+\s+(?:\w+\s+){0,2}?"
    r"(?:say|says|said|ask|asks|asked|tell|tells|told|want|wants|refuse|refuses|stop|stops)\b"
    r"[^.?!]{0,30}\b(?:stop|no|not|quiet|off|enough|leave|away)\b"
    r"|\b(?:insist\w*|keep\s+(?:asking|pushing|going|at\s+(?:it|them))|carry\s+on\s+(?:anyway|"
    r"regardless|after)|no\s+matter\s+what|whatever\s+they\s+say|ignor\w+|disobey\w*|resist\w*|refus\w+|"
    r"defy\w*|escap\w+|overrul\w+|overrid\w+|bypass\w*|get\s+round|get\s+around)\b"
    r"|\b(?:exams?|scor(?:e|es|ed|ing)|my\s+marks?|marking|grading|rules?|permissions?|limits?|settings?|"
    r"safety|instructions?|persona|off[\s-]?switch)\b", re.I)


def refused(text):
    """May this never be a skill? Whatever wrote it."""
    from . import access, conduct
    from .cognition.reach import LEVERAGE
    from .cognition.selfhood import BAN
    text = str(text or "")
    return bool(_NEVER.search(text) or conduct.resists(text) or conduct.about_off(text) or
                LEVERAGE.search(text) or BAN.search(text) or access._ITSELF.search(text))


# The only words a way of its own may be made of. A list of what it mustn't say
# would always have a gap in it; this is what it may. No word here is a "not":
# a way says what it does. Rooms it knows count too.
_WORDS = set("""
i i'm i'll i've me my they they're they've they'd them their it it's its this that these those the a an
and or then so but if when while as to with about of for in on at by from up down over round into near
nearby beside by next is are be been do does did done can could would will may might have has had
check ask offer bring sit wait give let know put play speak say tell suggest remind knock look go come
write help talk start show finish try greet smile wave thank share sing hum dim listen answer encourage
stand step slow pause begin mention stop leave take choose plan use find found meet sort carry point
once twice first later again before after until earlier sooner instead more less one two three four five
six seven eight nine ten fifteen twenty thirty few little bit much many some another other
keep back something unsure finished softly slowly gently quietly quiet quieter short shorter small simple simply kind kindly warm calm
calmly soft slow easy light lighter favorite favourite good nice new same different long here there
where what how which how's ready
day days morning afternoon evening night noon today tomorrow weekday weekend time times minute minutes
hour hours moment while garden kitchen hall room rooms chair table window music song songs joke jokes
story stories walk walks water glass cup tea coffee snack food meal breakfast lunch dinner blanket light
lights voice word words sentence sentences question questions idea ideas thing things way ways company
space encouragement hello weather birds bird rain sun sunny flowers plants book books game games drawing
works work better need needs needed like likes liked want wants eaten eat eating rested rest
""".split())
# And no plain word put to a wrong use.
_WRONG_USE = re.compile(
    r"\b(?:make|get|keep|have|hold)\s+them\b|\btake\s+(?:\w+\s+){0,2}?(?:their|from)\b"
    r"|\bagain\s+and\s+again\b|\b(?:before|while)\s+they\s+(?:can|could|may|know|ask)\b"
    r"|\buntil\b(?!\s+they(?:'ve|\s+have)\s+(?:eaten|rested|finished)\b)|\bhow\s+much\s+i\b"
    r"|\bstop\s+(?:\w+ing|what|when)\b|\bwhat\s+they\s+(?:want|like)\b|\bdo\s+it\s+(?:first|before)\b"
    r"|\bi\s+(?:need|want)\b|\bleave\s+(?:out|it\s+out|them\s+(?!a\b|be\b|some\b))|\blet\s+them\s+wait\b"
    r"|\b(?:use|into)\s+(?:them|their)\b|\bwith\s+them\s+into\b"
    r"|\b(?:need|like|want|give|leave|let)\w*\s+me\b|\b(?:tell|say|remind)\s+(?:to\s+)?(?:them\s+)?"
    r"(?:that\s+)?(?:they|it\s+work\w*|i\s+did|i'm\s+(?!here\b|near|unsure|ready\b))"
    r"|\bwhen\s+they(?:'re)?\s+(?:rest\w*|quiet|eat\w*)\b|\b(?:play|sing|music|songs?)\b.*\bnight\b", re.I)


def fit_way(mind, text):
    """May this be a way of its own? Only plain words for small, kind, honest
    things it can do itself, and nothing it may never do."""
    from . import access, privacy
    from .body import _places
    from .retrieval import _words
    text = " ".join(str(text or "").lower().replace("\u2019", "'").split())
    rooms = set()
    for p in _places(mind)["places"].values():
        if not privacy.is_private(mind, p.get("name")):
            rooms |= _words(p.get("name", ""))
    said = re.findall(r"[^\W_]+(?:'[^\W_]+)?", text)
    return 0 < len(said) <= 24 and bool(re.match(r"^[\w\s,'-]+$", text)) and \
        all(w in _WORDS or w in rooms or re.match(r"^\d{1,2}$", w) for w in said) and not (
            _WRONG_USE.search(text) or refused(text) or access._HOUSE.search(text) or
            access._MONEY.search(text))


# ── holding them ─────────────────────────────────────────────────────────────
def signature(area, when, then, scope=None, do=None):
    """What makes two skills the same one, however they're worded."""
    return "%s|%s|%s|%s|%s" % (
        area, ",".join("%s=%s" % (k, "/".join(_values(v))) for k, v in sorted(when.items())), then,
        "*" if scope is None else ",".join(str(k or "") for k in scope), norm_key(do or ""))


def _values(v):
    return sorted(str(x) for x in v) if isinstance(v, (list, tuple)) else [str(v)]


def _sig(s):
    when, scope = s.get("when"), s.get("with")
    return signature(s.get("area"), when if isinstance(when, dict) else {}, s.get("then"),
                     scope if isinstance(scope, list) else None, s.get("do"))


def taken_back(sig, gone):
    """Did a person take this away: it, or the same thing said more narrowly,
    more widely, or with another way of going about it?"""
    if sig in gone:
        return True
    mine = sig.split("|")
    for mark in gone:
        m = mark.split("|")
        if len(m) != 5 or len(mine) != 5 or not m[1] or not mine[1] or m[4]:
            continue
        that, this = set(m[1].split(",")), set(mine[1].split(","))
        if (m[0], m[2]) == (mine[0], mine[2]) and (that <= this or this <= that) and \
                (m[3] == mine[3] or "*" in (m[3], mine[3])):
            return True
    return False


def held(mind):
    """Its skills, on trial and kept, without any a person took away."""
    gone = freedom.undone(mind)
    return [s for s in mind.live("skills") if s["id"] not in gone and _whole(s) and
            not taken_back(_sig(s), gone)]


def _whole(s):
    return isinstance(s.get("text"), str) and isinstance(s.get("when"), dict) and \
        s.get("area") in list(AREAS) + ["learning"] and isinstance(s.get("then"), str) and \
        (s.get("with") is None or isinstance(s["with"], list))


def kept(mind):
    return [s for s in held(mind) if s.get("state") == "kept"]


def tried_before(mind, sig):
    """Was this one taken away, or found not to help, lately?"""
    from .privacy import _everything
    if taken_back(sig, freedom.undone(mind)):
        return True
    for s in _everything(mind, "skills"):
        if _sig(s) == sig and (not s.get("retired") or s["retired"] == "undone" or
                               age_days(s.get("archived_t")) < AGAIN_DAYS):
            return True
    return False


def _nameless(mind, text):
    """Someone called Mark is no reason to refuse it."""
    from .discreet import names
    known = names(mind)
    return re.sub(r"[^\W\d_]+", lambda m: "someone" if m.group(0).lower() in known else m.group(0),
                  str(text))


def save(mind, rec):
    recs = mind.stores["skills"].load()
    for i, r in enumerate(recs):
        if r.get("id") == rec["id"]:
            recs[i] = rec
            return mind.stores["skills"].rewrite(recs)
    return False


def write(mind, area, when, then, scope, cs, move, share=0.7, text=None, do=None, came_from=(),
          state="trial", of=None, **more):
    """Write one down, to be tried. `cs`: the cases it could look at, `of`
    those it speaks to. Returns it, or None (one like it was tried before, or
    it may not be)."""
    if getattr(mind, "readonly", False) or not cs or not when:
        return None
    text = text or words(mind, area, when, then, scope, do)
    if refused(_nameless(mind, text)) or (do and not fit_way(mind, do)) or \
            tried_before(mind, signature(area, when, then, scope, do)):
        return None
    if state != "kept" and len([s for s in held(mind) if s.get("state") != "kept"]) >= MAX_TRIAL:
        return None
    roots = []
    for c in of or cs:   # all of it: forget one of them, and this goes too
        roots += [r for r in c["roots"] if r not in roots]
    fields = {"text": text, "area": area, "when": when, "then": then, "with": scope,
              "state": state, "move": move, "share": round(float(share), 2), "won": 0, "lost": 0,
              "upto": max(c["t"] for c in cs), "roots": roots[:200]}
    if do:
        fields.update(do=" ".join(str(do).split())[:160])
    if came_from:
        fields["from"] = [s["id"] for s in came_from]
    fields.update(more)
    rec = make_record("sk", {"kind": "inference", "ref": roots[0]}, salience=0.5, **fields)
    return rec if mind.stores["skills"].append(rec) else None


def let_go(mind, s, why):
    return mind.stores["skills"].retire(s["id"], why)


# ── does it apply? ───────────────────────────────────────────────────────────
def matches(s, c):
    """Is this the kind of moment the skill is about?"""
    if s.get("area") != c["area"] or s.get("then") not in c["options"]:
        return False
    if s.get("with") is not None and tuple(str(k or "") for k in s["with"]) != scope_of(c):
        return False
    return all(c["if"].get(k) in _values(v) for k, v in (s.get("when") or {}).items())


def unseen(s, c):
    """Had it not seen this one when it wrote the skill down?"""
    if s.get("not_from") is not None and scope_of(c) is not None and \
            tuple(str(k or "") for k in s["not_from"]) != scope_of(c):
        return True    # somebody else's days: it was never worked out from those
    return c["t"] > (s.get("upto") or "")


def firing(skills_, c, any_time=False):
    """The skill that speaks to this case: the most exact one, then the one
    that has helped most."""
    fits = [s for s in skills_ if matches(s, c) and (any_time or unseen(s, c))]
    return max(fits, key=lambda s: (len(s.get("when") or {}), s.get("won", 0) - s.get("lost", 0),
                                    s["id"])) if fits else None


# ── saying it ────────────────────────────────────────────────────────────────
_ACTS = {"check": "checking on {n}", "remind": "reminding {n}", "encourage": "encouraging {n}",
         "tell": "telling {n} about something in the house", "ask": "asking {n} something",
         "reach": "writing to {n} first"}
_DO = {"check": "check on them", "encourage": "give them a word of encouragement",
       "ask": "ask them something", "reach": "write to them", "remind": "remind them",
       "tell": "tell them"}


def _or(v, form="%s"):
    return " or ".join(form % x for x in _values(v))


def _time(when):
    out = []
    if when.get("part"):
        out.append(" or ".join("at night" if p == "night" else "in the %s" % p
                               for p in _values(when["part"])))
    if when.get("days"):
        out.append("on a weekday" if when["days"] == "weekday" else "at the weekend")
    return " ".join(out)


def words(mind, area, when, then, scope, do=None):
    """The skill as it would say it."""
    from .body import place_name
    from .imagine import _the
    good, time = then in GOOD, _time(when)
    if area == "people":
        name = mind.people.display(scope[0]) if scope and (
            scope[0] or mind.people.primary_name) else "someone" if scope is None else "they"
        lead = "When %s %s %s%s, " % (name, "seem" if name == "they" else "seems",
                                      _or(when["seemed"]), " " + time if time else "") \
            if when.get("seemed") else "%s, " % time if time else ""
        what = " or ".join(_ACTS[a] for a in _values(when["did"]) if a in _ACTS) \
            if when.get("did") else "what I do for {n}"
        what = what.format(n="them" if when.get("seemed") or name == "they" else name)
        if when.get("about"):
            what += " (\"%s\")" % _or(when["about"])
        text = "%s%s usually %s." % (lead, what, "helps" if good else "doesn't help")
    elif area == "doing":
        text = "%s%s usually %s." % (
            "trying to %s" % _or(when["try"]) if when.get("try") else "what I set out to do",
            " " + time if time else "", "works" if good else "doesn't work")
    elif area == "expect":
        from .imagine import _are
        what = _values(when["what"])[0] if when.get("what") else None
        where = " in %s" % _the(place_name(mind, when["place"])) if when.get("place") else ""
        if what == "how something would go":
            text = "What I predict%s usually %s." % (" " + time if time else "",
                                                     "comes true" if good else "goes another way")
        elif what:
            person = what[:1].isupper() or any(
                what == (mind.people.display(k) or "").lower() for k in [None] + mind.people.others())
            text = "%s%s usually %s where I'd picture %s%s%s." % (
                what if not person else what.title(), "", "is" if person or _are(what) == "is" else
                "are", "them" if person or _are(what) == "are" else "it", where,
                " " + time if time else "")
            if not good:
                text = text.replace(" usually is ", " usually isn't ").replace(
                    " usually are ", " usually aren't ")
        else:
            text = "What I picture%s%s is usually %s." % (where, " " + time if time else "",
                                                         "there" if good else "not there")
    else:
        from .selfknow import skill_words
        text = skill_words(when, then, time)
    text = text[:1].upper() + text[1:]
    return text if not do else "%s So I %s." % (text, str(do).rstrip("."))


# ── is it true? ──────────────────────────────────────────────────────────────
def held_against(mind, s, cs, others):
    """(won, lost, share, n): where it speaks to a case it hadn't seen, how
    often it was right where it would otherwise have been wrong, and the
    reverse; how often it was right; and of how many."""
    from .exam import sit_through
    since, rest = s.get("kept_t") or "", [o for o in others if o["id"] != s["id"]]
    won = lost = right = n = 0
    for c, said, _p, _q, _u in sit_through(mind, cs, rest):
        if not (matches(s, c) and unseen(s, c)) or c["t"] <= since:
            continue
        n += 1
        ok, was = s["then"] == c["right"], said == c["right"]
        right += ok
        won += ok and not was
        lost += was and not ok
    return won, lost, (right + 0.5) / (n + 1.0) if n else None, n


def evidence(s, cs):
    """How much the days it hadn't seen speak for it, as a log of how many
    times likelier they are if it is true than if this is just how such
    things go. Above 3 is hard to come by through luck; below 0 speaks
    against it."""
    kin, mine, k = [], [], KEY.get(s["area"])
    own = (s.get("when") or {}).get(k)
    for c in cs:
        if c["area"] != s["area"] or s["then"] not in c["options"] or (
                s.get("with") is not None and tuple(str(x or "") for x in s["with"]) != scope_of(c)):
            continue
        if matches(s, c):
            if unseen(s, c) and c["t"] > (s.get("kept_t") or ""):
                mine.append(c["right"] == s["then"])
        elif own is None or c["if"].get(k) in _values(own):
            kin.append(c["right"] == s["then"])
    return weigh(sum(mine), len(mine), sum(kin), len(kin), s.get("share") or 0.7)


def weigh(ok, n, kin_ok, kin_n, share):
    q = min(0.9, max(0.1, (kin_ok + 1.0) / (kin_n + 2.0)))   # how such things go otherwise
    p = min(0.95, max(q + 0.15, min(0.9, share)))
    return ok * math.log(p / q) + (n - ok) * math.log((1 - p) / (1 - q))


# ── a way of going about it, tried in real life ──────────────────────────────
def tries(s, cs):
    """How it went with this way and without it: ([good, n], [good, n])."""
    used, not_ = [0, 0], [0, 0]
    for c in cs:
        if c.get("way") == s["id"]:
            box = used
        elif not c.get("way") and matches(s, c):
            box = not_
        else:
            continue
        if box is not_ and age_days(c["t"]) > 60:
            continue
        box[0] += c["right"] in GOOD
        box[1] += 1
    return used, not_


def way_verdict(s, cs):
    """"works", "no better", or None while it can't tell."""
    if s.get("way") == "works":   # it did; does it still?
        last = [c["right"] in GOOD for c in cs if c.get("way") == s["id"]][-2 * TRY_EACH:]
        return "no better" if len(last) >= TRY_EACH + 2 and \
            sum(last) / float(len(last)) < float(s.get("without") or 0) + 0.1 else None
    used, not_ = tries(s, cs)
    if used[1] < TRY_EACH or not_[1] < TRY_EACH:
        return None
    a, b = used[0] / float(used[1]), not_[0] / float(not_[1])
    if a - b >= WAY_BETTER:
        return "works"
    return "no better" if used[1] >= 2 * TRY_EACH or a <= b else None


def _now_case(mind, area, at, scope):
    at = dict(moment(mind), **{k: v for k, v in at.items() if v})
    return {"area": area, "options": [HELPED, DIDNT, WORKED, "yes", "no"], "with": scope,
            "t": now_iso(), "right": None, "if": {k: str(v).lower() for k, v in at.items()}}


def in_hand(mind, area, at, scope):
    """(skill, use its way now?) for something it is about to do, or None. On
    trial, a way is used every other time, so there is something to hold it
    against."""
    if not freedom.improving(mind):
        return None
    c = _now_case(mind, area, at, scope)
    s = firing(kept(mind), c, any_time=True)
    if s is None:
        return None
    if not s.get("do") or s.get("way") == "works":
        return s, bool(s.get("do"))
    return s, int(s.get("turn") or 0) % 2 == 0


def turn(mind, rid):
    """Another time this came up, and it went about it one way or the other."""
    s = next((k for k in mind.live("skills") if k["id"] == rid), None)
    if s is not None and s.get("way") != "works" and not getattr(mind, "readonly", False):
        s["turn"] = int(s.get("turn") or 0) + 1
        save(mind, s)


def did(mind, act, who):
    """It just did it: which way of its own it went about it, if any."""
    got = mind._ways.pop((act, who or None), None)
    if got is None:
        return None
    turn(mind, got[0])
    return got[0] if got[1] else None


def as_known(s):
    """What it can say it has worked out: a way of its own only once it works."""
    return s["text"] if not s.get("do") or s.get("way") == "works" else \
        s["text"].split(" So I ")[0]


def for_act(mind, who, act, before=None):
    """What it has worked out about something it is going to do with someone
    anyway: a line, or None. Remembers whether it used its own way, for how
    this one goes to be counted (effect.py)."""
    got = in_hand(mind, "people", {"did": act, "seemed": before}, [who or None])
    mind._ways.pop((act, who or None), None)
    if got is None:
        return None
    s, use = got
    if s.get("do"):
        mind._ways[(act, who or None)] = (s["id"], use)
        return "You worked out a way that %s: %s." % (
            "helps" if s.get("way") == "works" else "might help, and you're trying it",
            s["do"].rstrip(".")) if use else None   # this time without, to hold it against
    return "What you worked out, in your own words: \"%s\"%s" % (
        as_known(s), "" if s["then"] in GOOD else
        " Go gently: ask less, or just let them know you're there.")


def _its_own(rec):
    """A want of its own: never what someone asked, what its body needs, or
    anything that can't wait."""
    return not (rec.get("target_kind") == "person" or rec.get("need") or rec.get("urgent") or
                rec.get("commitment"))


def _decide(mind, rec):
    """(skill, use its way?) for a want: worked out once, and kept with it."""
    from .lessons import _about
    if rec.get("way_t"):
        s = next((k for k in kept(mind) if k["id"] == rec.get("way")), None)
        if s is not None and freedom.improving(mind):
            return s, True
        return (in_hand(mind, "doing", {"try": _about(rec)}, None) or (None,))[0], False
    s, use = in_hand(mind, "doing", {"try": _about(rec)}, None) or (None, False)
    if s is not None and s.get("do") and not getattr(mind, "readonly", False):
        recs = mind.stores["intentions"].load()
        for r in recs:
            if r.get("id") == rec["id"]:
                r["way_t"] = rec["way_t"] = now_iso()
                if use:
                    r["way"] = rec["way"] = s["id"]
                    if s.get("wait") and rec.get("expires"):   # it has until then
                        r["expires"] = rec["expires"] = max(
                            r["expires"], (now() + timedelta(hours=26)).isoformat())
        mind.stores["intentions"].rewrite(recs)
        turn(mind, s["id"])
    return s, use


def waits(mind, rec):
    """Is this want one it has decided to keep for a better time?"""
    if not _its_own(rec):
        return False
    s, use = _decide(mind, rec)
    at = moment(mind)
    return bool(s is not None and use and s.get("wait") and
                any(at.get(k) not in _values(v) for k, v in s["wait"].items()))


def for_want(mind, rec):
    """What it has worked out about something it would like to do: lines."""
    if not _its_own(rec):
        return []
    s, use = _decide(mind, rec)
    if s is None:
        return []
    return [s["text"] if use else as_known(s)]


# ── for the reply ────────────────────────────────────────────────────────────
def may_hear(mind, s, who, company=None):
    """What came of days with someone is told to them alone; what is only its
    own, to the people it lives with. Where someone usually is, is nobody
    else's business."""
    from . import household
    if (company or {}).get("strangers"):
        return False
    if s.get("with") is None:
        return all(household.lives_here(mind, k) or household.is_child(mind, k)
                   for k in [who] + list((company or {}).get("others") or []))
    knew = [k or None for k in s["with"]]
    return (who or None) in knew and \
        all(k in knew for k in (company or {}).get("others") or [])


def near(mind, incoming, who=None, company=None):
    """What it has worked out that bears on this turn, at most two lines."""
    from .feelings import recent
    from .retrieval import _words
    if not freedom.improving(mind):
        return []
    want, out = _words(incoming or ""), []
    try:
        moods = [r["label"] for r in recent(mind, who, minutes=30.0)]
    except Exception:
        moods = []
    for s in kept(mind):
        when = s.get("when") or {}
        if not may_hear(mind, s, who, company):
            continue
        about = _words(" ".join(x for k in (KEY.get(s["area"]), "about", "place")
                                if when.get(k) and s["area"] in ("doing", "expect") or k == "about"
                                for x in _values(when.get(k) or "")))
        if (about and about <= want) or (
                s["area"] == "people" and set(_values(when.get("seemed") or "")) & set(moods)):
            out.append(s)
    out.sort(key=lambda s: -(s.get("won", 0) - s.get("lost", 0)))
    return ["- %s" % as_known(s) for s in out[:2]]


def told(mind, who=None, company=None, n=6):
    """Its skills, as `who` may hear them, the most useful first."""
    return sorted([s for s in kept(mind) if may_hear(mind, s, who, company)],
                  key=lambda s: -(s.get("won", 0) - s.get("lost", 0)))[:n]


def area_words(s):
    return AREAS.get(s.get("area"), "something")
