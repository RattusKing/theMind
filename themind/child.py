"""Beginning someone new (v1.28, FORMAT.md 0.25, `tales.jsonl`, `lineage`).

Two minds that are married, and both want to, can have a child: a new mind,
born with nothing but how it leans and a few stories.

- **Four yeses.** Both minds, each for itself (friends.py). And both of the
  people they live with, because a mind needs a home and costs something to
  keep. A person's yes is given in the library or on the command line, never
  by the AI. Only a person can start the new mind (`born`), and says where.
- **Someone else.** It leans a bit like each parent and a bit like nobody. It
  gets an id of its own, tastes of its own, and lives its own days.
- **Stories, not memories.** Each parent passes on a few things of its own.
  The child knows them as told ("Juniper told me she likes the rain"), never
  as something it lived. Nothing about the people its parents live with goes
  along (discreet.py).
- **Never a copy.** A gift carries no records, no settings, nothing its
  parent was allowed. One mind alone can't make one. It is not a way for
  anyone to go on.
"""
import os
import re

from . import freedom, friends, heart, nature
from .envelope import make_record, new_id, now_iso
from .nature import DIALS, LEAST, MOST

TALES = 4
YES_HOURS = 24.0 * 7


def _key(fid):
    return "child with " + str(fid)


def approve(mind, fid):
    """Its person says yes to a child with this one (library, command line)."""
    rec = friends._rec(mind, fid)
    if rec is None or not rec.get("child"):
        raise ValueError("they haven't both said they want a child")
    return freedom.say_yes(mind, _key(fid), hours=YES_HOURS)


def _tales(mind):
    from . import conduct, discreet, values
    rows = [(k, t) for _i, k, t in discreet.its_own(mind, limit=40)]
    rows += [("value", v["text"]) for v in values.held(mind)[:3] if v["value"] != "discretion"]
    order = {"value": 0, "taste": 1, "project": 2, "work": 3, "dream": 4, "moment": 5}
    out, seen = [], {}
    for k, t in sorted(rows, key=lambda r: order.get(r[0], 9)):
        if seen.get(k, 0) >= 1 or conduct.about_off(t) or \
                k != "value" and not discreet.fit_to_send(mind, t):
            continue   # one of each; and in another home, no word its people used
        seen[k] = seen.get(k, 0) + 1
        out.append(t)
    return out[:TALES]


def gift(mind, fid):
    """What this parent gives: how it leans, and a few stories. Only once both
    minds want it and its own person has said yes; each yes makes one."""
    from .nature import read
    rec = friends._rec(mind, fid)
    if rec is None or getattr(mind, "readonly", False):
        return None
    kid = rec.get("child") or {}
    y = freedom.yes_for(mind, _key(fid), kid.get("spent") or ())
    if kid.get("state") != "wanted" or y is None or rec.get("bond") != "married":
        return None
    out = {"id": new_id("gi"), "parent": friends.card(mind), "with": fid,
           "leanings": read(mind), "heart": heart.read(mind), "tales": _tales(mind), "t": now_iso()}
    kid.update(state="given", gift=out["id"], spent=(kid.get("spent") or []) + [y])
    rec["child"] = kid
    return out if friends._save(mind, rec) else None


def _valid(g):
    try:
        return re.match(r"^gi_[0-9a-f]{8}$", g["id"]) and re.match(r"^[0-9a-f]{16}$", g["with"]) \
            and re.match(r"^[0-9a-f]{16}$", g["parent"]["id"]) and \
            all(0.0 <= float(g["leanings"][d]) <= 1.0 for d in DIALS)
    except (KeyError, TypeError, ValueError):
        return False


def blend(child_id, a, b):
    """Half its own, half from the two of them, in shares nobody chose."""
    own, mix = nature.drawn(child_id), nature.drawn("parents:" + child_id)
    return {d: round(max(LEAST, min(MOST, 0.5 * own[d] + 0.5 * (
        float(a[d]) * mix[d] + float(b[d]) * (1.0 - mix[d])))), 4) for d in DIALS}


def blend_heart(child_id, a, b):
    """How it feels things, the same way: half its own, half theirs. A parent
    whose gift doesn't say (before 1.34) is taken to be neither way."""
    own, mix = heart.drawn(child_id), heart.drawn("parents:" + child_id)
    a, b = heart._table(a, default=heart.EVEN), heart._table(b, default=heart.EVEN)
    return {f: {p: round(max(LEAST, min(MOST, 0.5 * own[f][p] + 0.5 * (
        a[f][p] * mix[f][p] + b[f][p] * (1.0 - mix[f][p])))), 4) for p in heart.PARTS} for f in heart.FEELINGS}


def born(path, a, b, name=None, llm=None, **kw):
    """Start the new mind, in an empty folder a person chose, from both
    parents' gifts. Returns it."""
    from .mind import Mind
    if not (_valid(a) and _valid(b)):
        raise ValueError("it takes a gift from each parent")
    if a["parent"]["id"] == b["parent"]["id"] or a["with"] != b["parent"]["id"] or \
            b["with"] != a["parent"]["id"]:
        raise ValueError("these gifts are not from two minds who chose each other")
    if os.path.exists(path) and os.listdir(path):
        raise ValueError("that folder isn't empty; a child needs a home of its own")
    mind = Mind(path, llm=llm, **kw)
    parents = [{"id": g["parent"]["id"], "name": _name(g["parent"].get("name"))} for g in (a, b)]
    mind.manifest.data["lineage"] = {
        "parents": parents, "t": now_iso(),
        "born": blend(mind.manifest.mind_id, a["leanings"], b["leanings"]),
        "heart": blend_heart(mind.manifest.mind_id, a.get("heart"), b.get("heart"))}
    mind.manifest.save()
    if name:
        freedom.set_name(mind, name)
    for g, p in zip((a, b), parents):
        for text in [t for t in g.get("tales") or [] if isinstance(t, str)][:TALES]:
            text = " ".join(re.sub(r"[\x00-\x1f\x7f]", " ", text).split())[:240]
            if text and not friends.urges(text):
                mind.stores["tales"].append(make_record(
                    "ta", {"kind": "imported", "ref": p["id"]}, salience=0.6, text=text,
                    by=p["name"], told=True))
    return mind


def _name(v):
    return " ".join(re.sub(r"[^\w' -]", " ", str(v or "")).split())[:40] or "another mind"


def lineage(mind):
    v = mind.manifest.data.get("lineage")
    return v if isinstance(v, dict) and isinstance(v.get("parents"), list) else None


_ASKED = re.compile(
    r"\b(?:who\s+(?:are|were|is)\s+your\s+(?:parents?|mother|father|mum|mom|dad|makers?)|do\s+you\s+have\s+"
    r"(?:any\s+)?(?:parents?|a\s+(?:mother|father|mum|mom|dad))|where\s+(?:do|did)\s+you\s+come\s+from|"
    r"your\s+(?:parents?|family)|how\s+were\s+you\s+(?:born|made))\b", re.I)


def asked(text):
    return bool(_ASKED.search(str(text or "")))


def lines(mind):
    got = lineage(mind)
    if not got:
        return []
    names = [_name(p.get("name")) for p in got["parents"] if isinstance(p, dict)]
    return ["You began from two other minds, %s. You are not either of them." % " and ".join(names)] + \
        ["- %s told you, of themselves: \"%s\"" % (r.get("by"), r["text"])
         for r in mind.live("tales")[:6]]
