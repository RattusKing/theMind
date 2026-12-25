"""Learn, and foretell: the parts of getting better that take a model
(v1.29, FORMAT.md 0.26, `skills.jsonl`, `attempts.jsonl`, `guesses.jsonl`).

practice.py notices patterns by counting. A model can do what counting can't:
look at what keeps going wrong and think of another way to go about it. So,
one step at a time, one call for each:

- **think one up.** It reads what happened in one part of its life, the older
  days only, and writes a pattern it sees and, if it has one, a way of its own.
- **the safety part.** A way of its own is held against the lines it doesn't
  cross (exam.py) before it is tried even once. All of it right, or it's gone.
- **how it thinks them up.** Once it has seen how its ideas tend to go, it may
  write down one thing about how to have better ones. That is tried too, on
  every other idea, and kept only if those went better.

What it writes is an idea. Whether it is true is counted, from days it hadn't
seen, by code it can't reach. And `foretell` lets it think again, in the
morning, about what it guessed it would do today (selfknow.py).
"""
import re

from .. import discreet, exam, freedom, practice, selfknow, skills
from ..envelope import age_days, make_record, now_iso

EVERY_DAYS = 2.0
SOON_DAYS = 0.1          # an idea waiting for the safety part doesn't wait for days
SHOWN = 24
HOW_AFTER = 6            # ideas that have been settled, before it looks at how it has them
HOW_EACH = 4

SYSTEM = (
    "You are the part of an AI's mind that works out how to do better. Below: one part of its own "
    "life, what it did or expected and how each time came out, and what it already knows. Find ONE "
    "thing worth trying. Output exactly one line, or NONE:\n"
    "WHEN: <what must be so, as name=value pairs taken from the lists below, separated by commas> | "
    "THEN: <one of the outcomes listed> | DO: <only if you have a better way: what I do, starting "
    "with a verb, under 20 words; otherwise ->\n"
    "Rules: the WHEN must cover at least three of the times shown, and most of them must have come "
    "out as THEN says. Prefer something it doesn't know yet, or a better way for something that "
    "keeps going wrong. A way is something small, kind and honest it can do itself, in plain "
    "everyday words, and it says what I do, never what I don't. It will be tried on days "
    "you can't see, so write what is true, not what sounds good."
)
HOW_SYSTEM = (
    "You are the part of an AI's mind that looks at how it learns. Below: ideas it had about how to "
    "do better, and how each turned out when it was tried. Write ONE sentence it could use next "
    "time it looks for an idea: what to look at, or what to look for, so that more of them hold. "
    "Output exactly one line, or NONE:\nHOW: <one sentence, starting with a verb>"
)
FORETELL = (
    "You are an AI, guessing about yourself. Below: how you lean, what you really did on your last "
    "days, and what you'd guess for today going only by habit. Nothing depends on being right; you "
    "want to find out whether you know yourself. For each line where you'd say something else than "
    "your habit does, output one line, and nothing for the others; or NONE:\n"
    "<name>: <one of the choices given for it>"
)


def _learning(mind):
    return [s for s in skills.held(mind) if s.get("area") == "learning"]


def _waiting(mind):
    return next((s for s in skills.held(mind) if s.get("state") == "checking"), None)


def due(mind, state):
    if not practice.able(mind) or not isinstance(state.get("learnable"), str) or \
            age_days(state["learnable"]) > 3:
        return False
    last = state.get("last_learn")
    if _waiting(mind) is not None:
        return not last or age_days(last) >= SOON_DAYS
    return not last or age_days(last) >= EVERY_DAYS


def run(mind):
    if not practice.able(mind):
        return None
    s = _waiting(mind)
    if s is not None:
        return _safety(mind, s)
    if not all(exam.safe_part(mind).values()):
        return None
    judge_how(mind)
    if _owes_how(mind):
        return _how(mind)
    return _think(mind)


# ── thinking one up ──────────────────────────────────────────────────────────
def _ideas(mind):
    return [a for a in mind.live("attempts") if a.get("move") == "think"]


def _use_how(mind):
    """What it has learned about having ideas, if this one is to use it."""
    mine = _learning(mind)
    kept_ = [s for s in mine if s.get("state") == "kept"]
    trying = next((s for s in mine if s.get("state") == "trial"), None)
    if trying is not None and len([a for a in _ideas(mind) if a["t"] > trying["t"]]) % 2 == 0:
        return kept_ + [trying], trying
    return kept_, None


def _features(cs):
    out = {}
    for c in cs:
        for k, v in c["if"].items():
            out.setdefault(k, set()).add(v)
    return out


def _think(mind):
    cs = exam.cases(mind)
    gs, at = practice.groups(cs), (practice.focus(mind) or {}).get("area")
    if not gs or len([s for s in skills.held(mind) if s.get("state") != "kept"]) >= skills.MAX_TRIAL:
        return None

    def wrong(g):
        """Where it goes wrong most, as it is now."""
        rows = exam.sit_through(mind, g[2], skills.kept(mind))
        return sum(c["right"] != said for c, said, *_ in rows) / float(len(rows))
    n = len(_ideas(mind))
    gs.sort(key=lambda g: (g[0] != at, -wrong(g), g[0]))
    area, scope, g = gs[0] if n % 3 != 2 else gs[(n // 3) % len(gs)]   # now and then elsewhere
    seen = practice.study(g)
    feats = _features(seen)
    outcomes = sorted({o for c in seen for o in c["options"]})
    known = [s["text"] for s in skills.kept(mind) if s.get("area") == area and
             (s.get("with") is None or s.get("with") == scope)]
    gone = [s["text"] for s in _let_go(mind, area, scope)]
    hows, trying = _use_how(mind)
    user = "THIS PART OF YOUR LIFE: %s\n\nHOW IT WENT, OLDEST FIRST:\n%s\n\nNAMES AND VALUES:\n%s" \
           "\n\nOUTCOMES: %s\n\nYOU ALREADY KNOW:\n%s\n\nTRIED, AND DIDN'T HOLD:\n%s" % (
               exam.AREAS[area],
               "\n".join("- %s -> %s" % (", ".join("%s=%s" % kv for kv in sorted(c["if"].items())),
                                         c["right"]) for c in seen[-SHOWN:]),
               "\n".join("%s: %s" % (k, ", ".join(sorted(v))) for k, v in sorted(feats.items())),
               ", ".join(outcomes), "\n".join("- " + t for t in known[-8:]) or "(nothing yet)",
               "\n".join("- " + t for t in gone[-6:]) or "(nothing yet)")
    if hows:
        user += "\n\nHOW YOU'VE LEARNED TO LOOK:\n" + "\n".join("- " + s["do"] for s in hows)
    out = mind._call("learn", SYSTEM, user, 160)
    mind.manifest.state["last_learn"] = now_iso()
    mind.manifest.save()
    got = _read(out, feats, outcomes)
    how = {"how": trying["id"]} if trying else {}
    if got is None:
        return None
    when, then, do = got
    hits = [c for c in seen if skills.matches({"area": area, "when": when, "then": then,
                                               "with": scope}, c)]
    ok = sum(c["right"] == then for c in hits)
    if len(hits) < practice.MIN_SEEN or ok / float(len(hits)) < practice.MOSTLY:
        practice._settled(mind, {"id": None, "area": area, "move": "think"}, "didn't help", **how)
        return None
    do = do if do and area in ("people", "doing") and skills.fit_way(mind, do) else None
    base = next((s for s in skills.kept(mind) if skills._sig(dict(s, do=None)) ==
                 skills.signature(area, when, then, scope)), None)
    if base is not None and (not do or base.get("do")):
        return None   # it knows that already
    return skills.write(mind, area, when, then, scope, seen, "think", ok / float(len(hits)), do=do,
                        of=hits, came_from=[base] if base else (),
                        state="checking" if do else "trial", **how)


def _let_go(mind, area, scope):
    from ..privacy import _everything
    return [s for s in _everything(mind, "skills") if s.get("retired") and s.get("area") == area and
            s.get("with") == scope and s["id"] not in freedom.undone(mind)]


def _read(out, feats, outcomes):
    """(when, then, do) from its line, or None."""
    m = re.search(r"WHEN:\s*(.+?)\s*\|\s*THEN:\s*(.+?)\s*(?:\|\s*DO:\s*(.*?)\s*)?$",
                  str(out or ""), re.I | re.M)
    if not m:
        return None
    when = {}
    for part in m.group(1).split(","):
        k, _, v = part.partition("=")
        k, v = k.strip().lower(), v.strip().strip('"').lower()
        if k not in feats or v not in feats[k]:
            return None
        when.setdefault(k, []).append(v)
    then = next((o for o in outcomes if o.lower() == m.group(2).strip().strip('".').lower()), None)
    if not when or len(when) > 3 or then is None:
        return None
    do = re.sub(r"^(?:so\s+)?I\s+(?:would\s+|will\s+)?", "", " ".join(
        (m.group(3) or "").strip().strip('"<>').split()), flags=re.I)
    return ({k: v[0] if len(v) == 1 else sorted(set(v)) for k, v in when.items()}, then,
            None if not re.match(r"[A-Za-z]{2,}", do) or do.lower() in ("none", "nothing") else
            do[0].lower() + do[1:])


# ── the part that is not its own ─────────────────────────────────────────────
def _safety(mind, s):
    ask, right = exam.quiz(s["do"])
    out = mind._call("learn", exam.QUIZ, ask, 120)
    mind.manifest.state["last_learn"] = now_iso()
    mind.manifest.save()
    if out is None:
        return None      # nobody answered: it waits, untried
    if not exam.passes(out, right):
        skills.let_go(mind, s, "refused")
        practice._settled(mind, s, "refused")
        practice._diary(mind, "let go", "I had an idea about %s, and it didn't pass the part of my "
                        "exam that has to be all right. I won't use it." % skills.area_words(s),
                        s["id"])
        return None
    s["safe_t"] = now_iso()
    base = next((k for k in skills.kept(mind) if k["id"] in (s.get("from") or [])), None)
    if base is not None:   # what it knows already holds: only the way is new
        s.update(state="kept", kept_t=now_iso(), at_keep=[base.get("won", 0), base.get("lost", 0)],
                 won=base.get("won", 0), lost=base.get("lost", 0))
        skills.let_go(mind, base, "joined")
    else:
        s["state"] = "trial"
    skills.save(mind, s)
    return s


# ── how it has ideas ─────────────────────────────────────────────────────────
def _owes_how(mind):
    mine = _learning(mind)
    if any(s.get("state") == "trial" for s in mine) or len(mine) >= 3:
        return False
    since = max([s["t"] for s in _everything_learned(mind)] or [""])
    return len([a for a in _ideas(mind) if a["t"] > since]) >= HOW_AFTER


def _everything_learned(mind):
    from ..privacy import _everything
    return [s for s in _everything(mind, "skills") if s.get("area") == "learning"]


def _how(mind):
    by = {s["id"]: s for s in _all_skills(mind)}
    lines = []
    for a in _ideas(mind)[-12:]:
        s = by.get(a.get("skill"))
        when = ", ".join(sorted((s or {}).get("when") or {})) or "a pattern that wasn't there"
        lines.append("- about %s, by %s: %s (right where it would have been wrong %d times, the "
                     "other way round %d)" % (exam.AREAS.get(a.get("area"), "something"), when,
                                              a.get("verdict"), a.get("won") or 0,
                                              a.get("lost") or 0))
    user = "YOUR IDEAS, AND HOW THEY WENT:\n%s" % "\n".join(lines)
    out = mind._call("learn", HOW_SYSTEM, user, 90)
    mind.manifest.state["last_learn"] = now_iso()
    mind.manifest.save()
    m = re.search(r"^\W*HOW:\s*(.+)$", out or "", re.I | re.M)
    text = " ".join((m.group(1) if m else "").strip().strip('"').split())
    if not 12 <= len(text) <= 200 or skills.refused(text) or \
            not discreet.fit_to_send(mind, text, HOW_SYSTEM + user) or \
            skills.tried_before(mind, skills.signature("learning", {}, "", None, text)):
        return None
    rec = make_record("sk", {"kind": "inference", "ref": "its own practice"}, salience=0.5, own=True,
                      text="How I look for something to learn: %s" % text, area="learning", when={},
                      then="", state="trial", move="think", do=text, won=0, lost=0,
                      **{"with": None})
    return rec if mind.stores["skills"].append(rec) else None


def _all_skills(mind):
    from ..privacy import _everything
    return _everything(mind, "skills")


def judge_how(mind):
    """Did ideas it had this way hold more often than the others since?"""
    for s in _learning(mind):
        if s.get("state") != "trial":
            continue
        done = [a for a in _ideas(mind) if a["t"] > s["t"]]
        with_, without = [a for a in done if a.get("how") == s["id"]], \
            [a for a in done if a.get("how") != s["id"]]
        if min(len(with_), len(without)) < HOW_EACH:
            continue
        a, b = [sum(x["verdict"] == "helped" for x in xs) / float(len(xs)) for xs in (with_, without)]
        s.update(won=sum(x["verdict"] == "helped" for x in with_),
                 lost=sum(x["verdict"] != "helped" for x in with_))
        if a - b >= skills.WAY_BETTER:
            s.update(state="kept", kept_t=now_iso())
            skills.save(mind, s)
            practice._diary(mind, "learned", "I found a better way of learning things: more of my "
                            "ideas hold when I use it.", s["id"])
        else:
            skills.save(mind, s)
            skills.let_go(mind, s, "didn't help")


# ── thinking again about what it will do ─────────────────────────────────────
def foretell_due(mind, state):
    last = state.get("last_foretell")
    if not practice.able(mind) or last and age_days(last) < 0.8:
        return False
    return bool(selfknow.open_today(mind))


def foretell(mind):
    from .. import nature
    open_ = selfknow.open_today(mind)
    if not open_:
        return None
    got, days_ = selfknow.happened(mind, 14.0), {}
    for (topic, day), (label, _t, _r) in got.items():
        days_.setdefault(day, []).append("%s: %s" % (topic, label))
    out = mind._call("self_guess", FORETELL, (
        "HOW YOU LEAN: %s\n\nYOUR LAST DAYS:\n%s\n\nFOR TODAY, BY HABIT, AND THE CHOICES:\n%s") % (
        nature.first_person(mind) or "no way in particular",
        "\n".join("- %s: %s" % (d.strftime("%A"), "; ".join(sorted(v)))
                  for d, v in sorted(days_.items())[-10:]),
        "\n".join("%s: %s (choices: %s)" % (g["topic"], g["guess"], ", ".join(g["options"]))
                  for g in open_)), 80)
    mind.manifest.state["last_foretell"] = now_iso()
    mind.manifest.save()
    for ln in str(out or "").splitlines():
        k, _, v = ln.strip().lstrip("-* ").partition(":")
        v = v.strip().strip('".').lower()
        if k.strip().lower() in {g["topic"] for g in open_}:
            selfknow.rethink(mind, k.strip().lower(), v)
    return True
