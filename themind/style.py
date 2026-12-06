"""How to say it, not only what (v1.23).

Alongside the words, a hint for the voice and the face that says them:
`{"volume": "soft"|"normal", "pace": "slow"|"normal", "tone": "calm"|
"gentle"|"warm"|"bright", "why"}`. Softer and slower for someone upset, a
hush at night, calm and clear when something is wrong, brighter for
someone just home. Derived at read time from what the mind already holds;
mechanical, and nothing is stored.
"""
from .envelope import age_days

DEFAULT = {"volume": "normal", "pace": "normal", "tone": "warm", "why": None}


def style(mind, who=None, company=None):
    """How to say the next thing to `who`, with `company` listening."""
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
    if s["pace"] == "slow":
        how.append("slowly")
    how.append({"calm": "calmly", "gentle": "gently", "warm": "warmly", "bright": "brightly"}
               .get(s["tone"], s["tone"]))
    return "%s (%s)" % (" and ".join([", ".join(how[:-1]), how[-1]] if len(how) > 1 else how),
                        s["why"])
