"""How to say it, not only what (v1.23).

Alongside the words, a hint for the voice and the face that says them:
`{"volume": "soft"|"normal"|"loud", "pace": "slow"|"normal", "tone": "calm"|
"gentle"|"warm"|"bright", "why"}`. Softer and slower for someone upset, a
hush at night, calm and clear when something is wrong, brighter for
someone just home. Derived at read time from what the mind already holds;
mechanical, and nothing is stored.

On top of that, how the person speaking has asked to be talked to (1.25):
"speak up" is louder (except at night), "you're too loud" is softer
(except when something is wrong), "slow down" is slower, always.
"""
from .envelope import age_days

DEFAULT = {"volume": "normal", "pace": "normal", "tone": "warm", "why": None}


def style(mind, who=None, company=None):
    """How to say the next thing to `who`, with `company` listening."""
    s = _base(mind, who, company)
    try:
        from .lessons import likes
        theirs = likes(mind, who, heard_by_all(company))
    except Exception:
        theirs = {}
    why = []
    name = mind.people.display(who) if who or mind.people.primary_name else "they"
    vol = (theirs.get("volume") or {}).get("value")
    if vol == "loud" and s.get("why") != "it's night" and s["volume"] != "loud":
        s["volume"] = "loud"
        why.append("%s asked you to speak up" % name)
    elif vol == "soft" and s["volume"] != "soft" and \
            not str(s.get("why") or "").startswith("something may be wrong"):
        s["volume"] = "soft"
        why.append("%s asked you to speak more softly" % name)
    if (theirs.get("pace") or {}).get("value") == "slow" and s["pace"] != "slow":
        s["pace"] = "slow"
        why.append("%s asked you to slow down" % name)
    if why:
        s["why"] = "; ".join(([s["why"]] if s.get("why") else []) + why)
    return s


def heard_by_all(company):
    """For a record of theirs: could everyone listening have heard it said?
    None when it is only the two of them."""
    if company is None:
        return None
    if company.get("strangers"):
        return lambda rec: False
    others = list(company.get("others") or [])
    return lambda rec: all(o in (rec.get("heard_by") or []) for o in others)


def _base(mind, who=None, company=None):
    from . import feelings, household, quiet, wellbeing
    try:
        if wellbeing.urgent_now(mind):
            return {"volume": "normal", "pace": "normal", "tone": "calm",
                    "why": "something may be wrong: clear and calm"}
    except Exception:
        pass
    if quiet.now_quiet(mind):
        return {"volume": "soft", "pace": "slow", "tone": "calm", "why": "it's night"}
    keys = [who] + list((company or {}).get("others") or [])
    shared = bool((company or {}).get("others") or (company or {}).get("strangers"))
    for k in keys:
        rows = [r for r in feelings.recent(mind, k) if r["label"] in feelings.DISTRESS]
        if rows:
            name = mind.people.display(k) if k or mind.people.primary_name else "they"
            return {"volume": "soft", "pace": "slow", "tone": "gentle",   # never who, in company
                    "why": "go gently" if shared else "%s seems %s" % (name, rows[0]["label"])}
    if any(household.is_child(mind, k) for k in keys):
        return {"volume": "normal", "pace": "slow", "tone": "warm",
                "why": "a child is listening"}
    for x in reversed(mind.live("experiences")[-20:]):
        if x.get("kind") == "arrived" and x.get("with") and who in x["with"] and \
                str(x.get("text", "")).endswith(" came in.") and \
                age_days(x.get("t")) * 1440.0 <= 2.0:
            name = mind.people.display(who) if who or mind.people.primary_name else "they"
            return {"volume": "normal", "pace": "normal", "tone": "bright",
                    "why": "%s just came in" % name}
    try:
        from . import body
        levels = {n: lv for n, lv, _note in body.read(mind)}
        if levels.get("body energy") == "strained":
            return {"volume": "normal", "pace": "slow", "tone": "calm",
                    "why": "your battery is low"}
    except Exception:
        pass
    return dict(DEFAULT)


def words(s):
    """'softly and slowly (it's night)', or None for the usual."""
    if not s or not s.get("why"):
        return None
    how = []
    if s["volume"] == "soft":
        how.append("softly")
    elif s["volume"] == "loud":
        how.append("loudly and clearly")
    if s["pace"] == "slow":
        how.append("slowly")
    how.append({"calm": "calmly", "gentle": "gently", "warm": "warmly", "bright": "brightly"}
               .get(s["tone"], s["tone"]))
    return "%s (%s)" % (" and ".join([", ".join(how[:-1]), how[-1]] if len(how) > 1 else how),
                        s["why"])
