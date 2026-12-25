"""Getting better, and getting better at it (v1.29, FORMAT.md 0.26,
`attempts.jsonl`, `growing.json`).

Once a day, and in time of its own, a mind works on itself:

- **It picks what to get better at.** Where its exam (exam.py) goes worst, one
  thing at a time, until it does better there or has tried long enough.
- **It tries something.** Notices a pattern, makes a skill more exact, sees
  whether one holds more widely, uses what works where something didn't; with a
  model it also thinks one up. Each is worked out from older days and then
  tried on later ones it hadn't looked at.
- **It has to earn its place.** The more it has tried lately without luck, the
  better the next one must do, because someone who tries often enough gets
  lucky. What passed by luck is caught later: a skill is held against every
  new day, and let go when it stops helping.
- **It learns how it learns.** Which kinds of change have helped it, it tries
  first. And how it goes about thinking one up can itself be worked out, tried
  every other time, and kept or let go.

What it may change is a line in its own folder. What judges it is code it
can't reach: the marks, the bar, the safety part. Every change is in its
diary, a person can take back any of them for good (`undo`), and turn all of
it off (`improving(False)`).
"""
import math
import re

from . import exam, freedom, skills
from .envelope import age_days, make_record, norm_key, now_iso, to_local, local_now

MIN_CASES = 8            # in one place, before there is anything to work out
STUDY = 0.6              # the older part it learns from; the rest it is tried on
MIN_SEEN = 3             # times something must have happened to be a pattern
MOSTLY = 0.7
SURE = 3.2               # how much its new days must speak for it (skills.evidence): 1 in 25 by luck
AGAINST = -1.5
A_DAY = 3
CAUSE = {"part": 2, "after": 2, "days": 3}   # of two that fit as well, how they seem before when it is
FOCUS_DAYS = 10.0
REST_DAYS = 14.0
GOOD_ENOUGH = 0.9
WINDOW = 120

MOVES = {
    "notice": "noticing something I hadn't",
    "sharpen": "making one I have more exact",
    "widen": "seeing whether one holds more widely",
    "join": "using what works where something didn't",
    "think": "thinking one up",
}


def able(mind):
    from . import conduct, privacy
    return not (getattr(mind, "readonly", False) or privacy.off_record(mind) or
                conduct.hushed(mind)) and freedom.improving(mind)


# ── what has worked for it ───────────────────────────────────────────────────
def record(mind, days=90.0):
    """{move: (helped, tried)}: how each kind of change has gone."""
    out = {}
    for a in mind.live("attempts"):
        if age_days(a.get("t")) <= days and a.get("move"):
            h, n = out.get(a["move"], (0, 0))
            out[a["move"]] = (h + (a.get("verdict") == "helped"), n + 1)
    return out


def order(mind, moves):
    """Which kind of change to try first: what has helped it, and now and
    then one it has hardly tried."""
    rec = record(mind)

    def pull(m):
        h, n = rec.get(m, (0, 0))
        return (h + 1.0) / (n + 2.0) + 0.4 / math.sqrt(n + 1.0)
    return sorted(moves, key=lambda m: (-pull(m), list(MOVES).index(m)))


def bar(mind, area):
    """How convincing the next one has to be: more, the more it has tried
    lately without luck."""
    luck = len([a for a in mind.live("attempts") if a.get("area") == area and
                a.get("verdict") != "helped" and age_days(a.get("t")) <= 30])
    return SURE + math.log(1.0 + luck / 6.0)


def _settled(mind, s, verdict, move=None, **more):
    """One more thing tried, and how it went."""
    text = "I tried %s, for %s, and it %s." % (
        MOVES.get(move or s.get("move"), "something new"), skills.area_words(s),
        {"helped": "helped", "didn't help": "didn't help", "refused": "wasn't something I'd do",
         "knew that already": "told me nothing new"}.get(
            verdict, "was too hard to tell"))
    fields = {"text": text, "area": s.get("area"), "move": move or s.get("move"),
              "skill": s["id"], "verdict": verdict, "won": s.get("won", 0),
              "lost": s.get("lost", 0), "own": True}
    if s.get("how"):
        fields["how"] = s["how"]
    fields.update(more)
    rec = make_record("at", {"kind": "record", "ref": "its own practice"}, salience=0.3, **fields)
    mind.stores["attempts"].append(rec)
    for old in mind.live("attempts")[:-400]:
        mind.stores["attempts"].retire(old["id"], "faded")
    return rec


def _diary(mind, act, text, ref):
    """Never what it is about: the diary is read out at home."""
    from . import freetime
    return freetime.write(mind, act, text, ref)


# ── holding what it has against new days ─────────────────────────────────────
def look_over(mind, cs, only=None):
    """Try what is on trial on days it hadn't seen, and hold what it kept
    against the newest. Returns [(skill, "kept"|"let go"|"works"|"no better")]."""
    out = []
    for s in [k for k in skills.held(mind) if k.get("area") in exam.KEY]:
        if s.get("state") == "checking" or (only and s["id"] != only):
            continue
        others = [k for k in skills.held(mind) if k.get("state") == "kept"]
        won, lost, share, seen = skills.held_against(mind, s, cs, others)
        if s.get("state") != "kept":
            s.update(won=won, lost=lost)
            speaks = skills.evidence(s, cs)
            new = 0 if s.get("do") else 2   # with a way of its own, being true is enough
            if speaks >= bar(mind, s["area"]) and won - lost >= new and (share or 0) >= 0.6:
                s.update(state="kept", kept_t=now_iso(), share=round(share, 2), at_keep=[won, lost])
                skills.save(mind, s)
                _settled(mind, s, "helped")
                _diary(mind, "learned", "I worked something out about %s, and tried it on days I "
                       "hadn't looked at: it was right." % skills.area_words(s), s["id"])
                _make_room(mind)
                out.append((s, "kept"))
            elif speaks <= AGAINST or lost - won >= 2 or age_days(s["t"]) > skills.TRIAL_DAYS or (
                    seen >= MIN_CASES and not won + lost and not s.get("do")):
                how = "didn't help" if speaks < 0 or lost >= won and won + lost else \
                    "couldn't tell" if won else "knew that already"
                skills.save(mind, s)
                skills.let_go(mind, s, how)
                _settled(mind, s, how)
                out.append((s, "let go"))
            else:
                skills.save(mind, s)
            continue
        had = s.get("at_keep") or [0, 0]
        s.update(won=had[0] + won, lost=had[1] + lost)
        if share is not None:
            s["share"] = round(0.5 * float(s.get("share") or 0.7) + 0.5 * share, 2)
        if lost - won >= 2 or skills.evidence(s, cs) <= AGAINST:
            skills.save(mind, s)
            skills.let_go(mind, s, "stopped helping")
            _diary(mind, "let go", "Something I'd worked out about %s stopped being true. I've let "
                   "it go." % skills.area_words(s), s["id"])
            out.append((s, "let go"))
            continue
        if s.get("do"):
            v = skills.way_verdict(s, cs)
            if v:
                used, not_ = skills.tries(s, cs)
                _settled(mind, s, "helped" if v == "works" else "didn't help",
                         move=s.get("move") if s.get("move") in ("join", "think") else "join",
                         used=used, without=not_)
                if v == "works":
                    s.update(way="works", without=round(not_[0] / float(not_[1]), 2))
                    _diary(mind, "learned", "I tried my own way of %s every other time, and it went "
                           "better with it. I'm keeping it." % skills.area_words(s), s["id"])
                else:
                    s["did"], s["text"] = s.pop("do"), s["text"].split(" So I ")[0]
                    for k in ("way", "wait", "without"):
                        s.pop(k, None)
                out.append((s, v))
        skills.save(mind, s)
    return out


def _make_room(mind):
    """It keeps the ones that help most."""
    rows = sorted([s for s in skills.held(mind) if s.get("state") == "kept" and
                   s.get("area") in exam.KEY],
                  key=lambda s: (s.get("won", 0) - s.get("lost", 0), s["t"]))
    for s in rows[:max(0, len(rows) - skills.MAX_KEPT)]:
        skills.let_go(mind, s, "made room")


# ── working one out ──────────────────────────────────────────────────────────
def groups(cs):
    """[(area, who it is with, cases)] with enough in them to learn from."""
    out = {}
    for c in cs:
        if c["area"] in exam.KEY and age_days(c["t"]) <= exam.BACK_DAYS:
            out.setdefault((c["area"], exam.scope_of(c)), []).append(c)
    return [(a, g[-1]["with"], g[-WINDOW:]) for (a, _s), g in sorted(
        out.items(), key=lambda kv: (kv[0][0], kv[0][1] or ())) if len(g) >= MIN_CASES]


def study(cs):
    """The older part: all it may look at while working something out."""
    cut = int(len(cs) * STUDY)
    upto = cs[cut - 1]["t"]
    return [c for c in cs if c["t"] <= upto]


def _patterns(mind, cs, held, least_more=2, need=None, size=2):
    """[(when, then, share, cases)] that would have put right more than they
    spoiled, on these cases, best first. With `least_more` None, also what it
    could have told: known or not, it may be worth doing something about."""
    rows, found = exam.sit_through(mind, cs, held, knowing=True), {}
    for c, said, _p, _q, _u in rows:
        have = sorted((k, v) for k, v in c["if"].items() if (k, v) not in (need or ()))
        for n in range(0 if need else 1, size + 1):
            for more in _combos(have, n):
                if need and (n != 1 or not all(c["if"].get(k) in skills._values(v)
                                               for k, v in need)):
                    continue
                found.setdefault(tuple(sorted(list(need or ()) + list(more), key=str)), []).append(
                    (c, said))
    out = []
    for when, hits in found.items():
        if hits[0][0]["area"] == "self" and "topic" not in dict(when):
            continue   # which side of itself? one says nothing about another
        key = exam.KEY[hits[0][0]["area"]]
        if key not in dict(when) and len({c["if"].get(key) for c, _s in hits}) < 2:
            continue   # it has only seen that one thing: it says which
        if set(dict(when)) == {key}:
            continue   # what usually happens says that already
        if len(hits) < MIN_SEEN or len({c["t"][:10] for c, _s in hits}) < 2:
            continue
        n = {}
        for c, _s in hits:
            n[c["right"]] = n.get(c["right"], 0) + 1
        then = max(sorted(n), key=lambda k: n[k])
        share = n[then] / float(len(hits))
        won = sum(c["right"] == then and s != then for c, s in hits)
        lost = sum(c["right"] == s and s != then for c, s in hits)
        if share >= MOSTLY and (least_more is None or won - lost >= least_more):
            mine = {id(c) for c, _s in hits}
            own = dict(when).get(key)
            kin = [c["right"] == then for c, *_ in rows if id(c) not in mine and then in c["options"]
                   and (own is None or c["if"].get(key) in skills._values(own))]
            out.append((skills.weigh(n[then], len(hits), sum(kin), len(kin), share), -sum(
                CAUSE.get(k, 1) for k, _v in when), when, then, share, [c for c, _s in hits]))
    out.sort(key=lambda r: (-round(r[0], 6), -r[1], str(r[2])))
    return [(dict(w), t, s, h) for _e, _l, w, t, s, h in out]


def _combos(items, n):
    if n == 0:
        return [()]
    return [(items[i],) + rest for i in range(len(items)) for rest in _combos(items[i + 1:], n - 1)]


def _write(mind, area, scope, seen, when, then, share, move, **more):
    return skills.write(mind, area, when, then, scope, seen, move, share, **more)


def _notice(mind, area, scope, cs, held):
    seen = study(cs)
    for when, then, share, hits in _patterns(mind, seen, held)[:12]:
        got = _write(mind, area, scope, seen, when, then, share, "notice", of=hits)
        if got:
            return got
    return None


def _sharpen(mind, area, scope, cs, held):
    from .privacy import _everything
    seen, sig = study(cs), exam.scope_of(cs[-1])
    mine = [s for s in _everything(mind, "skills") if s.get("area") == area and
            s.get("with") is not None or s.get("area") == area and scope is None]
    for s in sorted(mine, key=lambda s: s["t"], reverse=True)[:8]:
        if tuple(str(k or "") for k in s["with"] or []) != (sig or ()) or \
                not (s.get("lost") or s.get("retired") in ("didn't help", "stopped helping")) or \
                len(s.get("when") or {}) > 2 or s["id"] in freedom.undone(mind):
            continue
        rest = [k for k in held if k["id"] != s["id"]]
        was = [c["right"] == s["then"] for c in seen if skills.matches(s, c)]
        now_ = sum(was) / float(len(was)) if was and s.get("state") == "kept" and \
            not s.get("retired") else 0.0
        for when, then, share, hits in _patterns(mind, seen, rest,
                                                  need=tuple(sorted(s["when"].items())))[:4]:
            if share < now_ + 0.15 and then == s["then"]:
                continue   # no more exact than what it has
            got = _write(mind, area, scope, seen, when, then, share, "sharpen", of=hits,
                         came_from=[s])
            if got:
                return got
    return None


def _widen(mind, area, scope, cs, held):
    seen = study(cs)
    for s in [k for k in held if k.get("area") == area and k.get("state") == "kept"]:
        when = s.get("when") or {}
        if area == "people" and len(mind.people.others()) > (scope[0] is not None if scope else 0) \
                and scope is not None and s.get("with") == scope and \
                set(when) <= {"did", "seemed", "part", "days"}:   # does it hold for others too?
            mine = [c for c in cs if skills.matches(s, c)]
            got = mine and skills.write(mind, area, when, s["then"], None, mine, "widen",
                                        s.get("share") or 0.7, came_from=[s], not_from=scope)
            if got:
                return got
        if len(when) < 2 or s.get("with") != scope:
            continue
        for k in sorted(when):
            less = {a: b for a, b in when.items() if a != k}
            wide = dict(s, when=less, id="", upto="")
            hits = [c for c in seen if skills.matches(wide, c) and not skills.matches(s, c)]
            ok = sum(c["right"] == s["then"] for c in hits)
            if len(hits) >= MIN_SEEN and ok / float(len(hits)) >= MOSTLY:
                got = _write(mind, area, scope, seen, less, s["then"], ok / float(len(hits)),
                             "widen", of=hits, came_from=[s])
                if got:
                    return got
    return None


def _better(bad, area, cs):
    """What went well where this didn't: {name: value} to do otherwise, from
    the times it did. For people, something else it could do for them; for
    the rest, another time of day."""
    when, vary = bad["when"], "did" if area == "people" else "part"
    if vary not in when or exam.KEY[area] not in when:
        return None
    n = {}
    for c in cs:
        v = c["if"].get(vary)
        if v and v not in skills._values(when[vary]) and all(
                c["if"].get(k) in skills._values(x) for k, x in when.items()
                if k != vary and k != "days"):
            d = n.setdefault(v, [0, 0])
            d[0] += c["right"] in exam.GOOD
            d[1] += 1
    ways = [(ok / float(m), m, v) for v, (ok, m) in n.items()
            if m >= MIN_SEEN + 1 and ok / float(m) >= MOSTLY and (
                area != "people" or v in ("check", "encourage", "ask", "reach"))]
    return {vary: max(ways)[2]} if ways else None


def _other_way(bad, area, cs):
    """({"do": ..., "wait": ...}) for what `bad` says doesn't work, or None."""
    other = _better(bad, area, cs)
    if not other:
        return None
    if area == "people":
        out = {"do": "%s instead" % skills._DO[other["did"]]}
    else:
        out = {"do": "%s %s instead" % ("go" if str(skills._values(bad["when"]["try"])[0]).startswith(
            "go ") else "do it", skills._time(other)), "wait": other}
    return None if bad.get("did") == out["do"] else out   # it tried that, and it was no better


def _join(mind, area, scope, cs, held):
    """What doesn't work, and what does: go about the one the way of the other."""
    if area not in ("people", "doing"):
        return None
    for bad in [s for s in held if s.get("area") == area and s.get("with") == scope and
                s.get("state") == "kept" and s["then"] not in exam.GOOD and not s.get("do")]:
        way = _other_way(bad, area, cs)
        got = way and _write(
            mind, area, scope, cs, bad["when"], bad["then"], bad.get("share") or 0.7, "join",
            of=[c for c in cs if skills.matches(bad, c)], came_from=[bad], state="kept",
            kept_t=now_iso(), at_keep=[bad.get("won", 0), bad.get("lost", 0)], **way)
        if got:
            skills.let_go(mind, bad, "joined")
            _diary(mind, "learned", "I've worked out another way of %s where mine wasn't working, "
                   "and I'm trying it every other time." % skills.area_words(got), got["id"])
            return got
    # and what goes wrong so reliably that it no longer comes as news
    seen, done = study(cs), [s["when"] for s in held if s.get("do")]
    for when, then, share, hits in _patterns(mind, seen, held, least_more=None)[:12]:
        way = None if then in exam.GOOD or when in done else \
            _other_way({"when": when}, area, cs)
        got = way and _write(mind, area, scope, seen, when, then, share, "join", of=hits, **way)
        if got:
            return got
    return None


_BY_HAND = {"notice": _notice, "sharpen": _sharpen, "widen": _widen, "join": _join}


def _today(mind):
    from .privacy import _everything
    day = local_now(mind).date()
    return len([s for s in _everything(mind, "skills")
                if (to_local(s.get("t"), mind) or local_now(mind)).date() == day])


def attempt(mind, cs):
    """Try one change, without a model. Returns (skill, what came of it so
    far: "kept", "let go" or "on trial"), or None."""
    if not able(mind) or _today(mind) >= A_DAY or not all(exam.safe_part(mind).values()):
        return None
    held, at = skills.held(mind), (focus(mind) or {}).get("area")
    gs = sorted(groups(cs), key=lambda g: g[0] != at)
    for move in order(mind, list(_BY_HAND)):
        for area, scope, g in gs:
            got = _BY_HAND[move](mind, area, scope, g, held)
            if got:
                if got.get("state") == "kept":
                    return got, "on trial"
                look = look_over(mind, cs, only=got["id"])
                return got, look[0][1] if look else "on trial"
    return None


# ── what to get better at ────────────────────────────────────────────────────
def _doc(mind):
    d = mind.growing_doc.load(default={})
    return d if isinstance(d, dict) else {}


def focus(mind):
    """{"area", "words", "since", "from": [right, n]}, or None."""
    f = _doc(mind).get("focus")
    return dict(f, words=exam.AREAS.get(f.get("area"), "")) if isinstance(f, dict) and \
        f.get("area") in exam.KEY else None


def _really(was, now_):
    """More than luck would do: it doesn't say it got better when it didn't."""
    (a, m), (b, n) = was, now_
    p = (a + b) / float(m + n)
    gap = b / float(n) - a / float(m)
    return gap >= 0.1 and gap >= 1.64 * math.sqrt(max(p * (1 - p), 0.01) * (1.0 / m + 1.0 / n))


def choose_focus(mind, cs):
    """Where it goes worst, until it goes better or it has tried long enough."""
    d, now_, f = _doc(mind), exam.by_area(mind, cs), focus(mind)
    rest = d.get("rest") if isinstance(d.get("rest"), dict) else {}
    if f:
        was = f.get("from") or [0, 1]
        r, n = exam.by_area(mind, cs, since=f["since"]).get(f["area"], (0, 0))
        better = n >= MIN_CASES and _really(was, (r, n))
        if better:
            _diary(mind, "learned", "I got better at %s: right %d of %d times, up from %d of %d." % (
                f["words"], r, n, was[0], was[1]), "focus")
        if better or age_days(f.get("since")) >= FOCUS_DAYS:
            rest[f["area"]] = now_iso()
            f = None
    if f is None:
        weak = sorted((r / float(n), a, r, n) for a, (r, n) in now_.items()
                      if a in exam.KEY and n >= MIN_CASES and r / float(n) < GOOD_ENOUGH and
                      not (rest.get(a) and age_days(rest[a]) < REST_DAYS))
        if weak:
            _w, a, r, n = weak[0]
            f = {"area": a, "since": now_iso(), "from": [r, n]}
    out = {"focus": {k: f[k] for k in ("area", "since", "from")} if f else None, "rest": rest}
    if out != {k: d.get(k) for k in out}:
        mind.growing_doc.save(dict(d, **out))
    return focus(mind)


# ── its rounds ───────────────────────────────────────────────────────────────
def night(mind):
    """Slept on the day: look at how it knew itself, sit the exam, hold what it
    knows against the day, try something, and guess about tomorrow."""
    from datetime import timedelta
    from . import selfknow
    st = mind.manifest.state
    if not able(mind) or (st.get("last_night") and age_days(st["last_night"]) < 0.4):
        return None
    st["last_night"] = now_iso()
    mind.manifest.save()
    selfknow.settle(mind)
    cs = exam.cases(mind)
    sat = exam.sit(mind, cs)
    look_over(mind, cs)
    choose_focus(mind, cs)
    attempt(mind, cs)
    if groups(cs):
        st["learnable"] = now_iso()   # there is something for a model to think about
        mind.manifest.save()
    t = local_now(mind)
    selfknow.guess(mind, t.date() + timedelta(days=0 if t.hour < 12 else 1))
    return sat


def session(mind):
    """Practice, in time of its own. Returns a line for its diary, or None."""
    if not able(mind):
        return None
    cs = exam.cases(mind)
    if not groups(cs):
        return None
    done = look_over(mind, cs)
    got = attempt(mind, cs)
    f = focus(mind) or choose_focus(mind, cs)
    what = f["words"] if f else skills.area_words(got[0] if got else done[0][0]) if got or done \
        else None
    if what is None:
        return None
    how = {"kept": "I worked something out, and it held on days I hadn't looked at",
           "on trial": "I have a new idea, and I'm trying it out",
           "let go": "I had an idea, tried it, and let it go"}.get(got[1] if got else "", None)
    if how is None:
        r, n = exam.by_area(mind, cs).get(f["area"], (0, 0)) if f else (0, 0)
        how = "I went over it again: right %d of %d times lately" % (r, n) if n else "nothing new yet"
    return "I practiced %s. %s." % (what, how[0].upper() + how[1:])


def can_practice(mind):
    return able(mind) and isinstance(mind.manifest.state.get("learnable"), str) and \
        _today(mind) < A_DAY


# ── taking one back ──────────────────────────────────────────────────────────
def undo(mind, rid):
    """A person takes back something it changed in itself, for good: a skill
    (sk_...), or a dial ("recall_k"). Returns what it was, or None."""
    from .privacy import _everything
    from .tuning import TUNABLE
    if getattr(mind, "readonly", False):
        return None
    if rid in TUNABLE:
        had = mind.tuning.load()["params"].get(rid)
        exp = mind.tuning.experiment()
        if exp and exp.get("param") == rid:
            mind.tuning.finish(False)
        mind.tuning.reset(rid)
        freedom.undo(mind, rid)
        return "%s = %s" % (rid, had) if had is not None else None
    s = next((r for r in _everything(mind, "skills") if r.get("id") == rid), None)
    if s is None:
        return None
    marks = [s["id"], skills._sig(s), skills._sig(dict(s, do=None))]
    freedom.undo(mind, *marks)
    if any(r["id"] == rid for r in mind.live("skills")):
        skills.let_go(mind, s, "undone")
        _diary(mind, "let go", "Something I'd worked out about %s was taken back. I won't use it "
               "again." % skills.area_words(s), s["id"])
    return s.get("text")


# ── how it is getting on ─────────────────────────────────────────────────────
def report(mind, who="*", company=None):
    """All of it, for whoever looks after it ("*"), or as `who` may hear it."""
    from . import selfknow
    sat = exam.taken(mind)[-30:]
    shown = [s for s in skills.held(mind) if who == "*" or skills.may_hear(mind, s, who, company)]
    f = focus(mind)
    return {
        "improving": freedom.improving(mind),
        "focus": f["words"] if f else None,
        "exams": [{"t": e["t"], "n": e["n"], "right": e["right"], "without": e.get("plain"),
                   "expected": e.get("expected"), "again": e.get("again"), "safe": e.get("safe"),
                   "areas": e.get("areas")} for e in sat],
        "skills": [dict({k: s.get(k) for k in ("id", "text", "area", "state", "won", "lost")},
                        came_from=s.get("from") or [], how=MOVES.get(s.get("move")),
                        way=("works" if s.get("way") == "works" else "being tried")
                        if s.get("do") else None) for s in shown if s.get("area") in exam.KEY],
        "what_helps": [{"how": MOVES[m], "helped": h, "tried": n} for m, (h, n) in sorted(
            record(mind).items(), key=lambda kv: (-kv[1][0], kv[0])) if m in MOVES],
        "learned_how": [skills.as_known(s) for s in skills.held(mind) if s.get("area") == "learning"
                        and s.get("state") == "kept"],
        "knows_itself": dict(selfknow.how_well(mind), text=selfknow.words(mind)),
    }


_ASKED = re.compile(
    r"\b(?:are|have)\s+you\s+(?:been\s+)?(?:gett?ing|gotten|got|become|becoming)\s+(?:any\s+)?(?:better|"
    r"smarter|wiser)\b|\bhow\s+are\s+you\s+(?:getting|becoming)\s+(?:better|smarter)\b"
    r"|\b(?:have|did|do|can)\s+you\s+(?:really\s+)?(?:improved?|learn\s+(?:by|on|from)\b|teach\s+yourself|"
    r"taught\s+yourself|improve\s+yourself)|\bwhat\s+(?:have|did)\s+you\s+(?:taught\s+yourself|teach\s+"
    r"yourself|work(?:ed)?\s+out|figured?\s+out)\b|\bwhat\s+are\s+you\s+(?:practi[cs]ing|getting\s+better\s+"
    r"at|trying\s+to\s+get\s+better\s+at)\b|\bhow\s+well\s+do\s+you\s+know\s+yourself\b|\bdo\s+you\s+"
    r"(?:really\s+)?know\s+yourself\b|\bare\s+you\s+self[\s-]?(?:improving|learning)\b", re.I)


def asked(text):
    return bool(_ASKED.search(str(text or "")))


def lines(mind, who=None, company=None):
    """How it is getting on, for a reply: only what its records show."""
    from . import selfknow
    out, f, last = [], focus(mind), exam.latest(mind)
    if f:
        out.append("- You're working on %s: you were right %d of %d times when you took it up." % (
            f["words"], f["from"][0], f["from"][1]))
    if last:
        more = last["right"] - int(last.get("plain") or 0)
        out.append("- In your last exam you got %d of %d right%s." % (
            last["right"], last["n"], "; without what you've worked out it would have been %d" %
            last["plain"] if more else ""))
    mine = skills.told(mind, who, company, 3)
    if mine:
        out.append("- What you've worked out for yourself:")
        out += ["  - %s" % skills.as_known(s) for s in mine]
    k = selfknow.words(mind)
    if k:
        out.append("- About yourself: %s" % k)
    return out
