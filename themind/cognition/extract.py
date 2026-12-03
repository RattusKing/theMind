"""Per-turn extraction — facts, threads, wants, and what the mind's own voice said.

The guards, all structural (FORMAT.md, `facts.jsonl`):
- WRITE-TIME grounding: a fact's provenance quote must appear verbatim in the
  PERSON's side of the exchange, or it is dropped. Stops invention entering.
- SAID lines must share real words with the assistant's actual reply, so the
  mind can't invent commitments for itself either.
- CHALLENGE-TIME (challenge.py, invoked after storing): a stored fact touched
  by this turn's new facts is re-derived from its own provenance quote rather
  than trusted. Stops trusting an error already stored.
"""
import re

from ..envelope import make_record, norm_key
from ..retrieval import _words
from ..people import owner
from . import apprehend, challenge, desire, expect, interest

REINFORCE = 0.05  # a re-mention strengthens what it repeats (the spacing effect)

_QUOTE_STRIP = re.compile(r"[^0-9a-z\s]")
_CURLY = {"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-"}


def _norm_quote(text):
    """Casefold, straighten curly quotes, drop punctuation, collapse whitespace.
    The grounding rule stays exactly as strict — their words, contiguous, or
    nothing — it just stops failing on an apostrophe or a doubled space."""
    text = (text or "").lower()
    for k, v in _CURLY.items():
        text = text.replace(k, v)
    text = text.replace("'", "")   # maya's -> mayas: an apostrophe never splits a word
    return " ".join(_QUOTE_STRIP.sub(" ", text).split())


def _grounded(quote, user_text):
    q = _norm_quote(quote)
    return bool(q) and q in _norm_quote(user_text)


def _carried(text, user_text):
    """Does a claim about their inner world rest on something they said? A
    verbatim quote is not enough on its own: "still here?" is a real quote,
    and "worry that the companion might have departed" is not in it. The
    claim must share a word (or its stem) with their message. A feeling they
    never put into words is the mind's reading of them, and that belongs in
    the felt sense, not in what they feel."""
    said = _words(user_text)
    return any(a == b or (len(a) >= 4 and len(b) >= 4 and a[:4] == b[:4])
               for a in _words(text) for b in said)

SYSTEM = (
    "You are the memory-extraction faculty of an AI companion's mind. From this exchange, "
    "extract only what is really there. Output one item per line, or the single word NONE.\n"
    "FACT: <one sentence about the person, third person> | QUOTE: <short verbatim quote from "
    "THEIR message> | ENTITIES: <comma-separated names/things> | KIND: profile|event|preference|relationship\n"
    "THEY: <one sentence about their INNER world — something they believe (may be false), "
    "feel (may pass), or don't know — never a fact about the world> | QUOTE: <verbatim from "
    "THEIR message> | ENTITIES: <comma-separated> | KIND: believes|feels|unaware\n"
    "ACHE: <something left emotionally unresolved or hanging> | QUOTE: <verbatim from their message>\n"
    "WANT: <something they want or look forward to> | QUOTE: <verbatim from their message>\n"
    "SAID: <a durable opinion, claim, or promise the COMPANION voiced> | KIND: opinion|claim|promise\n"
    "Rules: never invent; never extract a FACT or THEY from the companion's words; small "
    "talk extracts nothing; quotes must be copied exactly; a THEY line is theirs, not the "
    "truth — never convert a belief into a fact or a fact into a belief; name people and "
    "things as the person named them here, and never add a relationship, role or detail "
    "this message does not state ('sam got the keys' is about Sam, not 'a friend'); keep "
    "what lasts (who someone is to them, what they do, where they live) in its own FACT, "
    "apart from plans and events that will pass, both citing the same quote ('my brother "
    "sam starts at the bakery monday' is two facts: they have a brother named Sam; Sam "
    "starts at the bakery on Monday)."
)


def _field(part, name):
    part = part.strip()
    return part[len(name):].strip() if part.upper().startswith(name.upper()) else None


def run(mind, user_text, assistant_text, who=None, heard_by=None):
    """`who` is the speaker's record key (None = the primary person). Every
    person-shaped record this turn writes belongs to them; nothing about one
    person is ever compared against, or reconciled with, another's.
    `heard_by` (0.15) is who else was in the room to hear it, by key: what
    was said in front of them may be spoken of in front of them again;
    what was said one-on-one stays one-on-one."""
    if not (user_text or "").strip():
        return 0
    stamp = {"who": who} if who else {}
    if heard_by:
        stamp["heard_by"] = list(heard_by)
    out = mind._call(
        "extract", SYSTEM,
        "PERSON: %s\n\nCOMPANION: %s" % (user_text[:2000], (assistant_text or "")[:2000]),
        max_tokens=500,
    )
    if not out or out.strip().upper() == "NONE":
        # Nothing to remember is not nothing to feel: "harbor was gold today"
        # holds no new fact, and it is still the harbor coming back.
        _touch(mind, user_text, assistant_text, who)
        return 0
    stored = 0
    proposed = 0  # lines the model offered as memory; kept/proposed is the extract_quality signal
    new_facts = []
    asst_words = _words(assistant_text or "")
    for line in out.splitlines():
        line = line.strip().lstrip("-").strip()
        parts = line.split("|")
        head = parts[0].strip()
        if head.upper().startswith(("FACT:", "THEY:", "ACHE:", "WANT:", "SAID:")):
            proposed += 1
        try:
            if head.upper().startswith("FACT:"):
                quote = next((_field(p, "QUOTE:") for p in parts if _field(p, "QUOTE:")), None)
                if not quote or not _grounded(quote, user_text):
                    continue  # write-time grounding: no real source, no record
                ents = next((_field(p, "ENTITIES:") for p in parts if _field(p, "ENTITIES:")), "") or ""
                kind = next((_field(p, "KIND:") for p in parts if _field(p, "KIND:")), "profile") or "profile"
                entities = [e.strip() for e in ents.split(",") if e.strip()][:5]
                rec = make_record("f", {"kind": "exchange", "quote": quote[:200], "ref": None},
                                  salience=0.6, text=_field(head, "FACT:"),
                                  entities=entities, kind=kind.strip().lower()[:20], **stamp)
                if not _is_new(mind, "facts", rec):
                    _reinforce(mind, "facts", rec)  # said again: it matters more, not less
                    stored += 1  # grounded and held, even if already known
                elif mind.stores["facts"].append(rec):
                    mind.graph.touch(entities, src_ref=rec["id"])
                    new_facts.append(rec)
                    stored += 1
            elif head.upper().startswith("THEY:"):
                quote = next((_field(p, "QUOTE:") for p in parts if _field(p, "QUOTE:")), None)
                if not quote or not _grounded(quote, user_text):
                    continue  # their inner world still needs their actual words
                if not _carried(_field(head, "THEY:") or "", user_text):
                    continue  # ...and the claim must rest on them, not read into them
                ents = next((_field(p, "ENTITIES:") for p in parts if _field(p, "ENTITIES:")), "") or ""
                kind = (next((_field(p, "KIND:") for p in parts if _field(p, "KIND:")), "") or "").strip().lower()
                kind = ("believes" if kind.startswith("belie")
                        else "feels" if kind.startswith("feel")
                        else "unaware" if kind.startswith("una") or kind.startswith("unk")
                        else "believes")
                entities = [e.strip() for e in ents.split(",") if e.strip()][:5]
                rec = make_record("pm", {"kind": "exchange", "quote": quote[:200], "ref": None},
                                  salience=0.55, text=_field(head, "THEY:"),
                                  entities=entities, kind=kind, **stamp)
                if not _is_new(mind, "person_model", rec):
                    _reinforce(mind, "person_model", rec)
                    stored += 1
                elif mind.stores["person_model"].append(rec):
                    mind.graph.touch(entities, src_ref=rec["id"])
                    _reconcile_mental_states(mind, rec)  # feelings pass: the newer one on a thread wins
                    stored += 1
            elif head.upper().startswith("ACHE:") or head.upper().startswith("WANT:"):
                name = "ACHE:" if head.upper().startswith("ACHE:") else "WANT:"
                quote = next((_field(p, "QUOTE:") for p in parts if _field(p, "QUOTE:")), None)
                if not quote or not _grounded(quote, user_text):
                    continue
                if not _carried(_field(head, name) or "", user_text):
                    continue  # "still here?" is not a worry that the companion left
                store = "aches" if name == "ACHE:" else "desires"
                rec = make_record(store[0], {"kind": "exchange", "quote": quote[:200], "ref": None},
                                  salience=0.6, text=_field(head, name), **stamp)
                if not _is_new(mind, store, rec):
                    _reinforce(mind, store, rec)
                    stored += 1
                elif mind.stores[store].append(rec):
                    stored += 1
            elif head.upper().startswith("SAID:"):
                text = _field(head, "SAID:") or ""
                if not (_words(text) & asst_words):
                    continue  # the mind can't invent its own commitments either
                kind = next((_field(p, "KIND:") for p in parts if _field(p, "KIND:")), "claim") or "claim"
                rec = make_record("sm", {"kind": "exchange", "quote": (assistant_text or "")[:200], "ref": None},
                                  salience=0.5, text=text, kind=kind.strip().lower()[:12], **stamp)
                if _is_new(mind, "self_memory", rec) and mind.stores["self_memory"].append(rec):
                    stored += 1
        except Exception:
            continue  # one bad line never poisons the rest
    try:
        mind.tuning.bump("extract_proposed", proposed)
        mind.tuning.bump("extract_kept", min(stored, proposed))
    except Exception:
        pass  # a signal is advisory; it never breaks the turn
    if new_facts:
        try:
            challenge.check(mind, new_facts)
        except Exception:
            pass  # the guard protects the store; it never breaks the turn
    _touch(mind, user_text, assistant_text, who)
    return stored


def _touch(mind, user_text, assistant_text, who):
    """What an exchange brushes, whether or not it held anything to remember.
    Mechanical; no model call."""
    try:
        desire.touch(mind, user_text, assistant_text)
        expect.touch(mind, user_text, assistant_text, who=who)   # attention follows predictions
        apprehend.touch(mind, user_text, assistant_text)   # dread grows by being brushed
        interest.touch(mind, user_text, assistant_text)    # and life returning to a thing counts
    except Exception:
        pass


def _is_new(mind, store, rec):
    key = norm_key(rec.get("text", ""))
    if not key:
        return False
    who = owner(rec)
    return all(norm_key(r.get("text", "")) != key or owner(r) != who
               for r in mind.live(store))


def _reinforce(mind, store, rec):
    """Rehearsal. A re-mention used to be discarded as a duplicate — so a
    memory could only ever decay, however often it came up. Now the repeat
    strengthens the record it repeats. Logical time `t` is untouched (read
    order is identity); only wear changes."""
    key = norm_key(rec.get("text", ""))
    if not key:
        return False
    who = owner(rec)
    recs = mind.stores[store].load()  # the whole file, so a rewrite loses nothing
    hit = False
    for r in recs:
        if r.get("superseded_by") or owner(r) != who:
            continue
        if norm_key(r.get("text", "")) == key:
            r["salience"] = min(1.0, round(float(r.get("salience", 0.5)) + REINFORCE, 4))
            hit = True
    if hit:
        mind.stores[store].rewrite(recs)
    return hit


def _reconcile_mental_states(mind, new):
    """A newer FEELING on the same thread supersedes the older one: 'feels
    nervous about the interview' gives way to 'feels deflated about the
    interview'. Never deleted — archived naming its successor, like every
    supersede in the mind. Feelings only: beliefs coexist (the false-belief
    milestone — two beliefs about one thing are a person, not a bug)."""
    if new.get("kind") != "feels":
        return
    ents = {e.lower() for e in (new.get("entities") or [])}
    if not ents:
        return
    for old in mind.live("person_model"):
        if old.get("id") == new.get("id") or old.get("kind") != new.get("kind"):
            continue
        if owner(old) != owner(new):
            continue  # one person's feeling never closes another's
        if ents & {e.lower() for e in (old.get("entities") or [])}:
            mind.stores["person_model"].supersede(old["id"], new["id"])
