"""Who knows what (v1.25, FORMAT.md 0.22, `messages.jsonl`).

A household runs on passing things on. "Tell Alice I'll be late." "Let
Dad know the plumber's coming." "Remind Ben to feed Rex." It keeps the
message, from whom and to whom, and passes it on the next time that person
is there:

- **Only to them, and only where it can be said.** The person it's for is
  in the room, with nobody else there but people who heard it asked (or
  the one who asked), and nobody it doesn't recognize. Never at night.
  It offers; the host's model says it in its persona, as from them.
- **Kept until passed on.** Once said (`reached`), it was passed on, and
  it remembers doing it. Unsaid after three days, it lets it go.
- **A message for a child** comes only from someone who lives here.

And the other half: **what someone may not know yet.** Someone who lives
here comes back, and in the last twelve hours, while they weren't there,
someone went out or came in, or something urgent happened. When they're
alone with it, the reply knows that, to say if it comes up ("Where's
Sam?" "She went out about an hour ago.").
"""
import re
from datetime import timedelta

from .envelope import make_record, now, age_days

KEEP_DAYS = 3.0
NEWS_HOURS = 12.0

_MSG = re.compile(
    r"\b(?P<verb>tell|let|remind|ask)\s+(?P<to>[A-Za-z][\w'-]{1,30})\s+"
    r"(?P<rest>.+?)\s*[.!?]*\s*$", re.I)
_NOT_TO = {"me", "us", "him", "her", "them", "everyone", "everybody", "you", "yourself", "it",
           "people", "someone", "somebody", "anyone", "nobody", "the", "a", "my", "our", "go",
           "that", "this", "what", "who", "how", "why", "when", "where", "if", "whether"}
_ASK_WORDS = r"(?:to|if|whether|when|what|where|why|how|about|for)\b"


def parse(text):
    """(verb, recipient name, message) in what someone said, or None."""
    for sentence in re.split(r"(?<=[.!])\s+", " ".join(str(text or "").split())):
        m = _MSG.search(sentence)
        if not m:
            continue
        verb, to, rest = m.group("verb").lower(), m.group("to"), m.group("rest").strip()
        if to.lower() in _NOT_TO:
            continue
        before = sentence[:m.start()].lower()
        if before.strip() and not re.search(r"(?:^|\b)(?:can|could|will|would)\s+you\s+(?:please\s+)?$|"
                                            r"(?:^|\b)please\s+$|(?:^|[,;]\s*)(?:and\s+)?$|"
                                            r"\b(?:oh|hey|also|and|so|ok|okay),?\s+$", before):
            continue   # "did you tell Alice ...", "I'll tell Alice ..." are not asks
        if verb == "let":
            k = re.match(r"know\s+(?:that\s+)?(?P<m>.+)$", rest, re.I)
            if not k:
                continue
            rest = k.group("m")
        elif verb == "tell":
            rest = re.sub(r"^that\s+", "", rest, flags=re.I)
        elif verb == "remind":
            if not re.match(r"(?:to|about|that)\b", rest, re.I):
                continue
        elif verb == "ask":
            if not re.match(_ASK_WORDS, rest, re.I):
                continue
        rest = re.sub(r"\s*,?\s*please$", "", rest, flags=re.I).strip(" ,")
        if len(rest) < 2:
            continue
        return verb, to, rest[:240]
    return None


def _recipient(mind, name):
    """The known person called `name`: (key, display), or None."""
    from .people import norm_who
    want = norm_who(name)
    if want is None:
        return None
    prim = mind.people.primary_name
    if prim and norm_who(prim) == want:
        return (None, prim)
    for k in mind.people.others():
        if norm_who(mind.people.display(k)) == want or k == want:
            return (k, mind.people.display(k))
    return None


def heard(mind, text, who=None, heard_by=None):
    """Someone asked it to pass something on. Returns the message's id."""
    from . import household
    got = parse(text)
    if not got:
        return None
    verb, to_name, msg = got
    to = _recipient(mind, to_name)
    if to is None:
        return None
    to_key, to_disp = to
    if to_key == who:
        return None
    if household.is_child(mind, to_key) and not household.lives_here(mind, who):
        return None   # a message for a child comes only from the household
    sender = mind.people.display(who) if who or mind.people.primary_name else "Someone"
    say = {"tell": "tell %s", "let": "let %s know", "remind": "remind %s", "ask": "ask %s"}[verb]
    fields = {"text": "%s asked me to %s: \"%s\"" % (sender, say % to_disp, msg),
              "verb": verb, "to": to_key or "", "msg": msg,
              "expires": (now() + timedelta(days=KEEP_DAYS)).strftime("%Y-%m-%dT%H:%M:%SZ")}
    if who:
        fields["who"] = who
    if heard_by:
        fields["heard_by"] = list(heard_by)
    for r in mind.live("messages"):
        if r.get("to") == fields["to"] and r.get("who") == fields.get("who") and \
                r.get("msg", "").lower() == msg.lower():
            return r["id"]
    rec = make_record("ms", {"kind": "exchange", "quote": str(text)[:300], "ref": None},
                      salience=0.7, **fields)
    return rec["id"] if mind.stores["messages"].append(rec) else None


def _pending(mind):
    stamp = now().strftime("%Y-%m-%dT%H:%M:%SZ")
    out = []
    for r in mind.live("messages"):
        if (r.get("expires") or "") <= stamp:
            if not mind.readonly:   # a mind opened only to look never writes
                mind.stores["messages"].retire(r["id"], "expired")
            continue
        out.append(r)
    return out


def _sayable(r, present_keys, strangers):
    """Can it be said to its recipient in this room?"""
    if strangers:
        return False
    to = r.get("to") or None
    if to not in present_keys:
        return False
    ok = {to, r.get("who") or None} | set(r.get("heard_by") or [])
    return all(k in ok for k in present_keys)


def for_(mind, key, present_keys=None, strangers=False):
    """Messages waiting for `key` that can be said now."""
    present = list(present_keys) if present_keys is not None else [key]
    if key not in present:
        present.append(key)
    return [r for r in _pending(mind) if (r.get("to") or None) == key
            and _sayable(r, present, strangers)]


def offer(mind, present_keys, strangers=False, messages=None):
    """A message to pass on to someone here: {"id", "text", "kind":
    "message", "who", "from", "messages"}, or None."""
    from . import conduct, quiet
    from .inject import build_context
    keys = list(present_keys or [])
    if not keys or strangers or conduct.hushed(mind) or quiet.now_quiet(mind):
        return None
    for key in keys:
        waiting = for_(mind, key, keys, strangers)
        if not waiting:
            continue
        r = waiting[0]
        name = mind.people.display(key) if key or mind.people.primary_name else "them"
        frm = mind.people.display(r.get("who")) if r.get("who") or mind.people.primary_name \
            else "someone"
        others = [k for k in keys if k != key]
        msgs = [dict(m) for m in (messages or [])]
        try:
            company = {"others": others, "strangers": False} if others else None
            ctx = build_context(mind, None, mind.budget_tokens, who=key, company=company)
        except Exception:
            ctx = ""
        ask = {"tell": "tell %s", "let": "let %s know", "remind": "remind %s",
               "ask": "ask %s"}.get(r.get("verb"), "tell %s") % name
        extra = (ctx + "\n\n" if ctx else "") + (
            "[A MESSAGE TO PASS ON: %s asked you to %s: \"%s\". Pass it on to %s now, in your "
            "own words, as from %s, keeping their meaning exactly.]" % (frm, ask, r.get("msg"),
                                                                        name, frm))
        for m in msgs:
            if m.get("role") == "system" and isinstance(m.get("content"), str):
                m["content"] = m["content"] + "\n\n" + extra
                break
        else:
            msgs = [{"role": "system", "content": extra}] + msgs
        msgs.append({"role": "user", "content": "(You have a message for %s.)" % name})
        return {"id": "ms_%s" % r["id"], "text": "Tell %s, from %s: %s" % (name, frm, r.get("msg")),
                "kind": "message", "who": name, "from": frm, "messages": msgs}
    return None


def delivered(mind, rec_id, text=None):
    """It was passed on: kept as something it did for them."""
    from . import body
    mid = str(rec_id or "")
    if mid.startswith("ms_ms_"):
        mid = mid[3:]
    r = next((x for x in mind.live("messages") if x.get("id") == mid), None)
    if not r:
        return False
    mind.stores["messages"].retire(r["id"], "delivered")
    to = r.get("to") or None
    name = mind.people.display(to) if to or mind.people.primary_name else None
    frm = mind.people.display(r.get("who")) if r.get("who") or mind.people.primary_name \
        else "someone"
    body.experience(mind, "I passed on %s's message to %s." % (frm, name or "them"),
                    kind="did", present=[name] if name else None, source="self")
    return True


def in_reply(mind, key, reply):
    """A reply to `key`, told to pass a message on, that said it: passed on.
    Only a message the reply was given (the last context for them) counts,
    and only when the reply carries most of its words. Returns the ids
    delivered."""
    from .retrieval import _words
    served = set((getattr(mind, "_msg_served", None) or {}).pop(key, None) or [])
    said = _words(reply or "")
    out = []
    if not said:
        return out
    for r in [x for x in _pending(mind) if (x.get("to") or None) == key and x["id"] in served]:
        want = _words(r.get("msg", ""))
        if want and len(want & said) >= max(1, -(-len(want) * 3 // 5)):
            if delivered(mind, r["id"]):
                out.append(r["id"])
    return out


def lines(mind, who=None, company=None):
    """'- From Sam: "I'll be late."' for messages waiting for the speaker
    that can be said here."""
    keys = [who] + list((company or {}).get("others") or [])
    out = []
    waiting = for_(mind, who, keys, bool((company or {}).get("strangers")))
    try:
        mind._msg_served[who] = [r["id"] for r in waiting]   # what the reply was given
    except Exception:
        pass
    for r in waiting:
        frm = mind.people.display(r.get("who")) if r.get("who") or mind.people.primary_name \
            else "someone"
        out.append("- From %s (%s): \"%s\"" % (frm, {"tell": "to tell you", "let": "to let you know",
                                                     "remind": "to remind you", "ask": "to ask you"}
                                              .get(r.get("verb"), "to tell you"), r.get("msg")))
    return out


def waiting_from(mind, who=None):
    """Messages `who` asked it to pass on that are still waiting."""
    from .people import of
    out = []
    for r in of(_pending(mind), who):
        to = r.get("to") or None
        out.append("- To %s: \"%s\" (not passed on yet)" % (
            mind.people.display(to) if to or mind.people.primary_name else "them", r.get("msg")))
    return out


_CAME = re.compile(r"^(?P<n>.+?) (?P<what>came in|left)\.$")


def unknown_to(mind, key, hours=NEWS_HOURS):
    """What happened while `key` wasn't there, in the last `hours`: comings
    and goings, and anything urgent. Newest per person."""
    from .envelope import ago
    seen = {}
    urgent = []
    for x in mind.live("experiences"):
        if age_days(x.get("t")) * 24.0 > hours:
            continue
        if key in (x.get("with") or []) and x.get("kind") not in ("arrived", "left"):
            continue
        m = _CAME.match(x.get("text", ""))
        if x.get("kind") in ("arrived", "left") and m:
            subj = m.group("n")
            if subj.lower() == (mind.people.display(key) or "").lower():
                continue
            if key in (x.get("with") or []) and len(x.get("with") or []) > 1:
                continue   # they were there for it
            seen[subj] = (x.get("t"), "%s %s" % (subj, m.group("what")))
        elif x.get("kind") == "happened" and float(x.get("salience") or 0) >= 0.7 and \
                key not in (x.get("with") or []):
            urgent.append((x.get("t"), str(x.get("text", "")).rstrip(".")))
    rows = sorted(list(seen.values()) + urgent, reverse=True)[:5]
    return ["- %s (%s)." % (what, ago(t) or "earlier") for t, what in rows]
