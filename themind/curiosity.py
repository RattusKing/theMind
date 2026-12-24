"""Curiosity: asking about what it doesn't know (v1.24, FORMAT.md 0.21).

A mind that lives with a household notices the gaps in what it knows about
it, and instead of guessing, asks: once, at a good moment, the way a friend
would. Mechanical: the gaps are read from what it already holds.

- **Who someone is.** Someone it has seen on two or more days, who nobody
  has said anything about ("Who is Ben to you?"). "He's my brother" (or
  "Ben is my brother") is the answer, and it is learned.
- **Who looks after a child.** A child with no one known to look after
  them, which matters: what isn't safe for them is told to those people.
  "I do" is the answer.
- **When a pet eats.** One of the household's pets it has never seen fed.

It asks only someone who lives here, alone with them, never at night, never
after being told to stop, at most once a day each, and each thing once.
What it offers is ready for the host's model to say in its persona, as
`{"id", "text", "kind": "question", "who", "topic", "messages"}`.
"""
import os
import re

from .envelope import age_days, now_iso

PENDING_MINUTES = 15.0
GAP_DAYS = 1.0   # at most one question a day to the same person


def gaps(mind, key):
    """[(topic, about, cue)] it could ask `key` about now."""
    from . import household, pets
    out = []
    asked = mind.manifest.state.get("asked") or {}
    for other in mind.people.others():
        if other == key:
            continue
        e = mind.people.entry(other)
        if not e.get("first_t") or e.get("relation") or e.get("household") is not None:
            continue
        name = mind.people.display(other)
        if pets.named(mind, name):
            continue
        if e.get("child"):
            continue
        topic = "who:%s" % other
        if topic not in asked and household.days_seen(mind, other) >= 2:
            out.append((topic, "who %s is to them" % name,
                        "you've seen %s around on a few days, and nobody has said who they are"
                        % name))
    for other in [None] + mind.people.others():
        if other == key or not household.is_child(mind, other):
            continue
        if household.guardians_of(mind, other):
            continue
        name = mind.people.display(other)
        topic = "guardians:%s" % (other or "")
        if topic not in asked:
            out.append((topic, "who looks after %s" % name,
                        "%s is a child, and you don't know who looks after them; you'd want "
                        "them to know if %s ever needs anything" % (name, name)))
    for p in pets.all_pets(mind):
        topic = "pet:%s" % p["name"].lower()
        fed = any(isinstance(x.get("activity"), dict) and x["activity"].get("pet") == p["name"]
                  for x in mind.live("experiences"))
        if topic not in asked and not fed:
            out.append((topic, "when %s usually eats" % p["name"],
                        "%s is the family's %s, and you've never seen them fed" % (
                            p["name"], p["kind"])))
    return out


def ask(mind, present_keys, strangers=False, messages=None):
    """One gentle question for the one person here, or None."""
    from . import conduct, household, quiet
    from .inject import build_context
    keys = list(present_keys or [])
    if strangers or len(keys) != 1 or conduct.hushed(mind) or quiet.now_quiet(mind):
        return None
    key = keys[0]
    if not household.lives_here(mind, key) or household.is_child(mind, key):
        return None
    last = mind.people.entry(key).get("asked_t")
    from .nature import read
    slower = max(0.0, 0.5 - read(mind)["curious"]) * 4.0   # the less curious ask less often
    if last and age_days(last) < GAP_DAYS + slower:
        return None
    found = gaps(mind, key)
    if not found:
        return None
    topic, about, cue = found[0]
    tag = os.urandom(3).hex()
    st = mind.manifest.state
    st.setdefault("asked", {})[topic] = now_iso()   # offered: not again, said or not
    ids = st.setdefault("asked_ids", {})
    ids[tag] = topic   # the question's id names its topic exactly, whatever the names are
    for old in list(ids)[:-50]:
        ids.pop(old, None)
    mind.manifest.save()
    mind.people.update(key, asked_t=now_iso())
    name = mind.people.display(key) if key or mind.people.primary_name else "them"
    msgs = [dict(m) for m in (messages or [])]
    try:
        ctx = build_context(mind, None, mind.budget_tokens, who=key, company=None)
    except Exception:
        ctx = ""
    extra = (ctx + "\n\n" if ctx else "") + (
        "[SOMETHING YOU DON'T KNOW YET: %s (%s). If it fits, ask %s once, simply and warmly, "
        "the way a friend would, in a sentence. Don't push, and don't ask anything else.]"
        % (about, cue, name))
    for m in msgs:
        if m.get("role") == "system" and isinstance(m.get("content"), str):
            m["content"] = m["content"] + "\n\n" + extra
            break
    else:
        msgs = [{"role": "system", "content": extra}] + msgs
    msgs.append({"role": "user", "content": "(You're curious.)"})
    rid = "qs_%s_%s_%s" % (tag, re.sub(r"[^a-z0-9]", "-", topic.lower()), key or "")
    return {"id": rid, "text": "Ask %s %s." % (name, about), "kind": "question", "who": name,
            "topic": topic, "messages": msgs}


def asked(mind, rec_id, text):
    """It asked: a moment lived with them, and an answer to listen for."""
    from . import body
    text = (text or "").strip()
    parts = str(rec_id or "").split("_", 3)
    if len(parts) < 4 or parts[0] != "qs" or not text:
        return False
    key = parts[3] or None
    topic = (mind.manifest.state.get("asked_ids") or {}).get(parts[1]) or next(
        (t for t in (mind.manifest.state.get("asked") or {})
         if re.sub(r"[^a-z0-9]", "-", t.lower()) == parts[2]), None)
    name = mind.people.display(key) if key or mind.people.primary_name else None
    about = {"who": "who %s is", "guardians": "who looks after %s",
             "pet": "when %s eats"}.get((topic or ":").split(":")[0], "about %s")
    subject = (topic or ":").split(":", 1)[1]
    subject_name = mind.people.display(subject or None) if topic and not topic.startswith(
        "pet:") else subject.capitalize()
    mind.manifest.state.setdefault("pending_q", {})[key or ""] = {"topic": topic,
                                                                    "t": now_iso()}
    mind.manifest.save()
    rid = body.experience(mind, "I asked %s %s." % (name or "them", about % subject_name),
                          kind="did", present=[name] if name else None, source="self")
    from . import effect
    effect.did(mind, "ask", key, "I asked %s %s" % (name or "them", about % subject_name),
               ref=rid)
    return bool(rid)


_PRONOUN_REL = None
_I_DO = re.compile(r"^\s*(?:i\s+do|me|i\s+look\s+after\s+(?:her|him|them)|(?:she|he)'?s?\s+"
                   r"(?:is\s+)?mine|that'?s\s+me|i\s+do,?\s+.*)\b", re.I)


def answered(mind, text, who=None):
    """An answer to what it just asked them, learned. Returns what was
    learned, or None."""
    global _PRONOUN_REL
    from . import household
    pend = (mind.manifest.state.get("pending_q") or {}).get(who or "")
    if not pend or age_days(pend.get("t")) * 1440.0 > PENDING_MINUTES:
        return None
    topic = pend.get("topic") or ""
    kind, _sep, subject = topic.partition(":")
    got = None
    if kind == "who":
        if _PRONOUN_REL is None:
            _PRONOUN_REL = re.compile(r"\b(?:he|she|they)(?:'s|'re|\s+is|\s+are)\s+(?:my|our)\s+"
                                      r"(?:(?:little|big|younger|older)\s+)?(?P<rel>" +
                                      household.REL + r")\b", re.I)
        m = _PRONOUN_REL.search(str(text or ""))
        if m:
            household.set_person(mind, mind.people.display(subject), relation=m.group("rel").lower(),
                                 of=mind.people.display(who) if who else None)
            got = ("relation", subject, m.group("rel").lower())
        elif mind.people.entry(subject).get("relation"):
            got = ("relation", subject, mind.people.entry(subject)["relation"].get("as"))
    elif kind == "guardians" and _I_DO.search(str(text or "")):
        child = subject or None
        guardians = household.guardians_of(mind, child)
        if who not in guardians:
            guardians.append(who)
        mind.people.update(child, guardians=guardians)
        got = ("guardians", child, who)
    elif kind == "pet":
        got = ("pet", subject, None)   # heard: the conversation keeps the rest
    if got:
        mind.manifest.state.get("pending_q", {}).pop(who or "", None)
        mind.manifest.save()
    return got
