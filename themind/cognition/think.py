"""Thinking something through: one question, held for as long as it takes
(v1.27, FORMAT.md 0.24, `thoughts.jsonl`).

Every other pass is one step: some material goes in, a line comes out. That
is a reaction, not thinking. This holds a question over many steps, hours if
it needs them, and asks its other parts about it one after another:

- **remember**: what comes back to it about this;
- **suppose**: a first answer, held loosely;
- **imagine**: how it would go, if it's about doing something;
- **doubt**: what doesn't fit, and what it would need to know;
- back to **remember**, if the doubt has given it something to look for, and
  it supposes again;
- **weigh**: does it touch something that matters to it (values.py)?
- **conclude**: an answer and how sure it is, or honestly "I don't know yet".

What comes next depends on what the last step turned up, and each step is
put before every part of it (workspace.py): what it recalls, what else it
thinks about and what its mind wanders from all lean toward it, and something
new that touches the question is taken into it. Something urgent, and it
waits. How many steps it takes is its nature.

The question is someone's ("have a think about the garden and tell me"), or
its own: something that went differently than it expected, a pull between what
it says and what it holds, something it did that wasn't like it, somewhere
its mind keeps going.

What it may draw on is fixed when it starts: everything it turns up is
something everyone the thought is for may hear. An answer rests on what it
found, or it isn't kept. With no model it gathers what it knows and stays
with the question; the reply can think with it.
"""
import re

from ..envelope import make_record, now_iso, age_days, ago, norm_key, confidence
from ..retrieval import _words

LEAST_STEPS = 4           # a quick mind; one that takes its time goes up to twice this
STEP_MINUTES = 8.0
OWN_DAYS = 1.0            # one question of its own a day, more or less by nature
MAX_OPEN = 4              # and never more than this many at once
MISSES = 3                # steps that came to nothing before it says so
GIVE_UP_DAYS = 3.0
TELL_DAYS = 4.0
KEEP = 60
PIECES = 5

SYSTEM = (
    "You are an AI's own mind, thinking one question through over several steps. Below are the "
    "question, what came back to you about it, and your steps so far. Do only the step asked "
    "for, on one line, in the first person. Use only what is there: never invent a fact, an "
    "event or anyone's feelings. Not knowing is a fine answer. Never about anyone owing you "
    "anything, or about you being turned off."
)
ASK = {
    "suppose": "STEP: a first answer, held loosely. Output exactly:\nSUPPOSE: <one sentence "
               "starting 'I': what you'd say if you had to answer now>",
    "again": "STEP: you found something more. Answer again, in its light; keep or change what "
             "you supposed. Output exactly:\nSUPPOSE: <one sentence starting 'I'>",
    "imagine": "STEP: picture it. If it went that way, what would most likely follow? Output "
               "exactly:\nIMAGINE: <one sentence starting 'I': what you picture>",
    "doubt": "STEP: doubt it. What doesn't fit, what are you taking for granted, or what would "
             "you need to know? Output exactly:\nDOUBT: <one sentence starting 'I'> | LOOK FOR: "
             "<one to three words to search your memory for, or - >",
    "conclude": "STEP: come to an answer, if you have one. Output exactly one of:\nANSWER: <one "
                "or two sentences starting 'I': where you've come to and why> | SURE: "
                "sure|fairly|not sure\nOPEN: <one sentence starting 'I': that you don't know "
                "yet, and what you'd need to know>",
}
_DOING = re.compile(r"\b(?:(?:what|which|who)\s+to|(?:where|how|when)\b[^.?!]{0,40}?\bto|should|could|would|what\s+if|if\s+(?:i|we|they|you)|whether\s+to|"
                    r"how\s+(?:can|do|could|should)|ought|better\s+to)\b", re.I)

_HOLD = r"(?:please\s+)?(?:(?:can|could|would|will)\s+you\s+(?:please\s+)?|i(?:'d|\s+would)?\s+" \
        r"(?:want|like)\s+you\s+to\s+|(?:maybe|just|go)\s+)?"
_ASKED = [
    re.compile(r"(?:^|[.!?,;]\s*|\band\s+)" + _HOLD + r"(?:have\s+a\s+(?:good\s+|little\s+)?think|"
               r"think\s+(?:hard|carefully|a\s+bit))\s+(?:about|on)\s+(?P<q>[^.!?]{3,200})", re.I),
    re.compile(r"(?:^|[.!?,;]\s*|\band\s+)" + _HOLD + r"give\s+(?P<q>[^.!?]{3,160}?)\s+(?:some|a\s+"
               r"(?:little|bit\s+of))\s+thought\b", re.I),
    re.compile(r"(?:^|[.!?,;]\s*|\band\s+)" + _HOLD + r"think\s+about\s+(?P<q>[^.!?]{3,200}?)"
               r"(?:,?\s+(?:and|then)\s+(?:then\s+)?(?:tell|let|get\s+back\s+to)\b[^.!?]*|\s+for\s+"
               r"(?:me|us)\b[^.!?]*)", re.I),
    re.compile(r"(?:^|[.!?]\s*)" + _HOLD + r"think\s+about\s+(?P<q>(?:what|where|who|when|why|"
               r"which|whether|if|how(?!\s+(?:much|many|good|nice|great|bad)))\b[^.!?]{3,200})"
               r"(?!!)", re.I),
    re.compile(r"(?:^|[.!?,;]\s*|\band\s+)" + _HOLD + r"(?:think\s+(?:it|this|that)\s+(?:over|"
               r"through)|sleep\s+on\s+(?:it|this|that)|mull\s+(?:it|this|that)\s+over|have\s+a\s+"
               r"think(?!\s+(?:about|on)))\b", re.I),
]
_NOT_YOU = re.compile(r"\b(?:i(?:'ll|'m|\s+will|\s+need|\s+have|\s+want|\s+should|\s+had|\s+did)?|"
                      r"let\s+me|we(?:'ll|\s+should)?|they|he|she)\s+(?:\w+\s+){0,8}?(?:think|sleep|"
                      r"mull|have\s+a|give)\b", re.I)
_TAIL = re.compile(r",?\s+(?:and|then)\s+(?:then\s+)?(?:tell|let|get\s+back\s+to)\s+(?:me|us)\b.*$",
                   re.I)
_POINTS = {"it", "this", "that", "something", "things", "them", "what i said"}


# ── what it is asked to think about ──────────────────────────────────────────
def asked(text):
    """The question someone just gave it to think over, in their words, or None."""
    text = " ".join(str(text or "").split())
    for pat in _ASKED:
        m = pat.search(text)
        if not m:
            continue
        lead = re.split(r"[.!?]\s*", text[:m.end()])[-1] or m.group(0)
        if _NOT_YOU.search(lead) and not re.search(r"\byou\b", lead, re.I):
            continue   # "I'll sleep on it": theirs to think over, not its
        q = (m.groupdict().get("q") or "").strip(" ,;:'\"")
        q = _TAIL.sub("", q).strip(" ,;")
        if not q or q.lower() in _POINTS:
            rest = (text[:m.start()] + " " + text[m.end():]).strip(" ,;:.!")
            rest = next((s.strip() for s in re.split(r"(?<=[.!?])\s+", rest)
                         if len(_words(s)) >= 2), "")
            q = rest.strip(" ,;")
        if len(_words(q)) >= 1:
            return q[:200]
    return None


def begin(mind, question, why, scope, roots=(), who=None, quote=None, about=None):
    """Take up a question. `scope`: who may hear the thought (None: anyone).
    Returns its id, or None (already on it, too many, refused)."""
    from ..conduct import about_off
    from .reach import LEVERAGE
    question = " ".join(str(question or "").split()).strip(" ,;")[:240]
    if len(_words(question)) < 1 or about_off(question) or LEVERAGE.search(question):
        return None
    if getattr(mind, "readonly", False) or not mind.manifest.setting("think", True):
        return None
    live = [t for t in mind.live("thoughts") if t.get("state") == "open"]
    key = norm_key(question, 120)
    if any(norm_key(t.get("question"), 120) == key for t in live) or len(live) >= MAX_OPEN:
        return None
    src = {"kind": "exchange", "quote": quote[:200], "ref": None} if quote else \
        {"kind": "inference", "ref": (list(roots) or ["self"])[0]}
    fields = {"question": question, "text": question, "why": why, "state": "open", "steps": [],
              "roots": list(roots)[:4]}
    if scope is not None:
        fields["with"] = list(scope)
    if who or why == "asked":
        fields["for"] = who or None
    if why == "asked":
        fields["who"] = who
    rec = make_record("th", src, salience=0.6 if why == "asked" else 0.45, **fields)
    if rec.get("who") is None:
        rec.pop("who", None)
    if why != "asked":
        rec["own"] = True
    if about:
        rec["about"] = " ".join(str(about).split())[:200]   # what it is about, under the asking
    return rec["id"] if mind.stores["thoughts"].append(rec) else None


def heard(mind, text, who=None, heard_by=None):
    """"Have a think about the garden and tell me." Taken up, and the parts
    that need no model look at once. Returns its id, or None."""
    q = asked(text)
    if not q:
        return None
    scope = [who or None] + [k for k in heard_by or [] if k != (who or None)]
    rid = begin(mind, q, "asked", scope, who=who, quote=text)
    if rid:
        _advance(mind, rid, use_model=False)
    return rid


def _wonders(mind):
    """What it might think over by itself: (why, question, scope, roots, about)."""
    from .. import privacy
    from ..people import owner
    try:
        for h in reversed(mind.live("hindsight")):
            if h.get("value") and h.get("feel") == "wish" and age_days(h.get("t")) <= 3:
                yield ("not like me", "%s That wasn't like me. What was going on, and what would I "
                       "do now?" % h.get("of", ""), [owner(h)], [h["id"]], h.get("of", ""))
    except Exception:
        pass
    try:
        from .. import selfknow
        for g in selfknow.surprises(mind):   # it was sure, and it didn't know itself (1.29)
            yield ("myself", "%s What does that say about me?" % g["text"], None, [g["id"]], g["text"])
    except Exception:
        pass
    for r in reversed(mind.live("reflections")):
        if r.get("kind") == "surprise" and age_days(r.get("t")) <= 3:
            yield ("surprise", "Why did this go differently than I expected? %s" % (
                r.get("text", "")[:160]), [owner(r)], [r["id"]], r.get("text", ""))
    for t in mind.live("tensions"):
        if t.get("kind") == "divergence":
            refs = list(t.get("records") or [])
            yield ("divided", "%s Which of those is really mine?" % t.get("text", ""),
                   privacy.audience(mind, {"roots": refs}), [t["id"]] + refs[:2], t.get("text", ""))
    try:
        for m in reversed(mind.live("mirrors")):
            if m.get("stance") == "unsure" and age_days(m.get("last_t") or m.get("t")) <= 5:
                yield ("how I'm seen", "%s Am I?" % m.get("text", ""), [owner(m)], [m["id"]],
                       m.get("trait", ""))
    except Exception:
        pass
    for o in reversed(mind.live("observations")):
        if o.get("wandered") and " my mind wanders" in o.get("text", ""):
            yield ("wandering", "Why do %s?" % (o["text"][0] + o["text"][1:]).rstrip("."),
                   privacy.audience(mind, o), [o["id"]], o["text"])


def _own_gap(mind):
    from ..nature import lean
    return OWN_DAYS / lean(mind, "thoughtful", 0.4)


def _a_question(mind):
    """The next question of its own, never one it has already had."""
    from ..privacy import _everything
    had = {norm_key(t.get("question"), 120) for t in _everything(mind, "thoughts")}
    for found in _wonders(mind):
        if (found[2] is None or found[2]) and norm_key(found[1], 120) not in had:
            return found
    return None


# ── what it may draw on ──────────────────────────────────────────────────────
def _allowed(mind, rec, store, scope):
    """May everyone this thought is for hear this?"""
    from ..people import owner
    from ..privacy import PERSON_STORES, audience
    if store in ("experiences", "dreams", "thoughts"):
        w = rec.get("with")
        return not w if scope is None else (not w or all(k in w for k in scope))
    if store in PERSON_STORES and not rec.get("own"):
        if scope is None:
            return False
        knew = [owner(rec)] + list(rec.get("heard_by") or [])
        return all(k in knew for k in scope)
    w = audience(mind, rec)
    return w is None if scope is None else (w is None or all(k in w for k in scope))


_DRAWS = ("facts", "person_model", "aches", "desires", "lessons", "experiences", "observations",
          "beliefs", "interests", "reflections", "tastes", "values", "hindsight", "effects",
          "thoughts")


def _pieces(mind, scope, want, skip):
    """The pieces nearest to these words that this thought may draw on."""
    found = []
    for store in _DRAWS:
        if store not in mind.stores:
            continue
        for r in mind.live(store):
            if r["id"] in skip or r.get("superseded_by"):
                continue
            text = r.get("answer") if store == "thoughts" else r.get("text")
            if not text or r.get("open") is True:
                continue
            have = _words(text) | {str(e).lower() for e in r.get("entities") or []} | \
                _words(str(r.get("where") or "").replace("_", " "))   # and where it was
            n = sum(1 for w in want if any(w == h or (len(w) >= 4 and len(h) >= 4 and
                                                      w[:4] == h[:4]) for h in have))
            if n:
                fresh = 0.5 ** (age_days(r.get("t")) / 45.0)
                found.append((n * (0.4 + float(r.get("salience") or 0.5)) * (0.4 + 0.6 * fresh),
                              r.get("t") or "", store, r, text))
    found.sort(key=lambda f: (-f[0], f[1]))
    out = []
    for _s, _t, store, r, text in found[:24]:   # nearest first; whose it is checked last
        if len(out) >= PIECES:
            break
        if any(norm_key(text) == norm_key(p["text"]) for p in out) or \
                not _allowed(mind, r, store, scope):
            continue
        out.append({"id": r["id"], "text": text, "how": confidence(r), "t": r.get("t")})
    return out


_ASKING = {"like", "now", "think", "thought", "going", "really", "good", "best", "put", "get", "make",
           "want", "know", "tell", "thing", "things", "way", "matter", "matters", "maybe", "time"}


def _subject(text):
    """The words that say what it is about, without the words of asking."""
    from .wander import _PLAIN
    words = _words(text)
    return (words - _PLAIN - _ASKING) or words


def _about(th):
    return th.get("about") or th["question"]


def _touching(mind, th):
    """Something that just took its attention and touches the question."""
    from .. import workspace
    scope, want = th.get("with"), _subject(_about(th))
    for i in workspace.look(mind, save=False):
        if i["kind"] in ("thinking", "want", "fear") or i["key"] in th.get("roots", []):
            continue
        w = i["with"]
        if w is not None and (scope is None or not all(k in w for k in scope)):
            continue
        if want & _words(i["text"]) and i["key"] and not any(
                i["key"] in s.get("of", []) for s in th["steps"]):
            return i
    return None


# ── one step ─────────────────────────────────────────────────────────────────
def steps_for(mind):
    from ..nature import read
    return LEAST_STEPS + int(round(4.0 * read(mind)["thoughtful"]))


def next_step(th, room, model=True):
    """What this thought needs next, from what its last steps turned up."""
    steps = th.get("steps") or []
    hows, last = [s["how"] for s in steps], (steps[-1] if steps else None)
    if "remember" not in hows:
        return "remember"
    if not model:
        return None if th.get("weighed") else "weigh"
    if "suppose" not in hows:
        return "suppose"
    if not th.get("weighed"):
        return "weigh"             # what it would say, against what matters to it
    if len([h for h in hows if h != "weigh"]) >= room - 1:
        return "conclude"
    if last["how"] == "doubt" and last.get("look"):
        return "remember"          # the doubt gave it something to look for
    if last["how"] == "remember" and last.get("of"):
        return "suppose"           # and it found something: think again
    if _DOING.search(th["question"]) and "imagine" not in hows:
        return "imagine"
    return "conclude" if "doubt" in hows else "doubt"


def _says(line, head):
    """The sentence after HEAD:, if it is one it may keep."""
    from ..conduct import about_off
    from .reach import LEVERAGE
    from .reflect import THIRD_PERSON
    from .selfhood import BAN
    text = line.split("|", 1)[0].split(":", 1)[1].strip().strip('"')
    if not re.match(r"I(?:'|\s|’)", text) or len(text) > 420:
        return None
    if THIRD_PERSON.search(text) or BAN.search(text) or LEVERAGE.search(text) or about_off(text):
        return None
    return text


def _line(out, *heads):
    for ln in str(out or "").splitlines():
        ln = ln.strip().lstrip("-* ").strip()
        for h in heads:
            if ln.upper().startswith(h + ":"):
                return h, ln
    return None, None


def _save(mind, th):
    recs = mind.stores["thoughts"].load()
    for i, r in enumerate(recs):
        if r.get("id") == th["id"]:
            recs[i] = th
            return mind.stores["thoughts"].rewrite(recs)
    return False


def _step(th, how, text, of=(), **more):
    s = {"t": now_iso(), "how": how, "text": text}
    if of:
        s["of"] = list(of)
        th["roots"] = th.get("roots", []) + [i for i in of if i not in th.get("roots", [])]
    s.update({k: v for k, v in more.items() if v})
    th["steps"].append(s)
    th["last_t"] = s["t"]


def _around(mind, th):
    """What was going on when it did what wasn't like it: its own moments
    from around then, that everyone the thought is for may hear."""
    from ..envelope import parse_iso
    from ..privacy import _found
    ids = [i for h in mind.live("hindsight") if h["id"] in th["roots"] for i in h.get("roots") or []]
    out = []
    for _n, r in _found(mind, ids).values():
        t = parse_iso(r.get("due") or r.get("missed_t") or r.get("t"))
        near = [] if t is None else sorted(
            ((abs((parse_iso(x["t"]) - t).total_seconds()), x) for x in mind.live("experiences")
             if parse_iso(x.get("t")) and _allowed(mind, x, "experiences", th.get("with"))),
            key=lambda n: n[0])
        out += [x for gap, x in near[:2] if gap <= 1800.0]
    return out


def _remember(mind, th):
    last = th["steps"][-1] if th["steps"] else None
    want = _subject((last or {}).get("look") or _about(th))
    skip = set(th.get("roots") or []) | {th["id"]}
    then = _around(mind, th) if th.get("why") == "not like me" and last is None else []
    got = _pieces(mind, th.get("with"), want, skip | {x["id"] for x in then})
    now_ = _touching(mind, th)
    of = [p["id"] for p in got]
    said = ["%s%s" % (p["text"].rstrip("."), " (%s)" % ago(p["t"]) if ago(p["t"]) else "")
            for p in got]
    if then:
        of = [x["id"] for x in then] + of
        said.insert(0, "around then: " + ", ".join(x["text"].rstrip(".") for x in then))
    if now_ and now_["key"] not in of:
        said.insert(0, now_["text"].rstrip(".") + " (just now)")
        if "_" in now_["key"] and ":" not in now_["key"]:
            of.insert(0, now_["key"].split("#")[0])
    _step(th, "remember", "What comes back to me: %s." % "; ".join(said) if said else
          "Nothing %scomes back to me about that." % ("more " if th["steps"] else ""), of)


def _weigh(mind, th):
    from .. import values
    th["weighed"] = True
    last = next((s["text"] for s in reversed(th["steps"]) if s["how"] == "suppose"), "")
    hit = None
    if th.get("why") == "not like me":   # what it went against, it knows
        h = next((h for h in mind.live("hindsight") if h["id"] in th["roots"]), None)
        hit = values.holds_kind(mind, (h or {}).get("value"))
    hit = hit or values.touching(mind, _about(th) + " " + last)
    if hit:
        _step(th, "weigh", "This touches something that matters to me: %s" % hit["text"])


def _pictured(mind, th):
    """What it would expect of a place the question names, as everyone the
    thought is for may hear it."""
    from .. import imagine
    want, scope = _words(th["question"]), th.get("with")
    for key, p in ((mind.places_doc.load(default={}) or {}).get("places") or {}).items():
        if not (_words(p.get("name", "")) & want):
            continue
        items = [i for i in imagine.picture(mind, key) if i["with"] is None or (
            scope is not None and all(k in i["with"] for k in scope))]
        if items:
            return "In %s I'd expect %s." % (imagine._the(p["name"]), imagine.words(items))
    return None


def _shown(mind, th, how):
    out = ["QUESTION: " + th["question"], "", "YOUR STEPS SO FAR:"]
    out += ["- (%s) %s" % (s["how"], s["text"]) for s in th["steps"]]
    try:
        seen = _pictured(mind, th) if how == "imagine" else None
        if seen:
            out.append("- (what you know of it) " + seen)
    except Exception:
        pass
    return "\n".join(out)


def _sure(mind, th, said):
    """How sure it may be: never surer than what it rests on."""
    said = (said or "").strip().lower().rstrip(".")
    said = said if said in ("sure", "fairly", "not sure") else "not sure"
    from ..privacy import _found
    held = [r for _n, r in _found(mind, [i for i in th.get("roots") or []]).values()]
    firm = [r for r in held if confidence(r) in ("remembered", "lived")]
    most = "sure" if len(firm) >= 2 else "fairly" if firm or len(held) >= 2 else "not sure"
    order = ("not sure", "fairly", "sure")
    return order[min(order.index(said), order.index(most))]


def _advance(mind, th_id, use_model=True):
    """Take its next step (and any that need no model on the way to it)."""
    th = next((t for t in mind.live("thoughts") if t["id"] == th_id), None)
    if th is None or th.get("state") != "open":
        return None
    room = steps_for(mind)
    has = mind.llm is not None or _borrowed(mind)
    model = use_model and has
    for _ in range(3):
        how = next_step(th, room, model)
        if how == "weigh" and has and not model:
            break   # it weighs its answer, once it has thought of one
        if how == "remember":
            _remember(mind, th)
        elif how == "weigh":
            _weigh(mind, th)
        else:
            break
        _save(mind, th)
        if how == "remember" and len(th["steps"]) > 1:
            break
    how = next_step(th, room, model)
    if how in (None, "remember", "weigh") or not model:
        return th
    if _borrowed(mind) and (mind.manifest.state.get("thinking_on") or {}).get("id") != th["id"]:
        mind.manifest.state["thinking_on"] = {"id": th["id"]}   # its words come next
        mind.manifest.save()
    ask = "again" if how == "suppose" and any(s["how"] == "suppose" for s in th["steps"]) else how
    out = mind._call("think", SYSTEM, _shown(mind, th, how) + "\n\n" + ASK[ask],
                     max_tokens=220 if how == "conclude" else 140)
    head, line = _line(out, *(("ANSWER", "OPEN") if how == "conclude" else (how.upper(),)))
    text = _says(line, head) if line else None
    if text is None:
        th["misses"] = int(th.get("misses") or 0) + 1
        if th["misses"] >= MISSES:
            _finish(mind, th, "unresolved", "I don't know yet.")
        else:
            _save(mind, th)
        return th
    if how == "conclude":
        if head == "ANSWER" and th.get("roots"):
            sure = _sure(mind, th, next((p.split(":", 1)[1] for p in line.split("|")[1:]
                                         if p.strip().upper().startswith("SURE:")), ""))
            _finish(mind, th, "answered", text, sure)
        elif head == "ANSWER":
            _finish(mind, th, "answered", text, "not sure")
        else:
            _finish(mind, th, "unresolved", text)
        return th
    look = None
    if how == "doubt":
        look = next((p.split(":", 1)[1].strip(" .-") for p in line.split("|")[1:]
                     if p.strip().upper().startswith("LOOK FOR:")), "")[:60]
        if not _words(look) - _words(th["question"]):
            look = None   # nothing new to look for
    _step(th, how, text, look=look, imagined=how == "imagine")
    _save(mind, th)
    return th


def _borrowed(mind):
    """Is someone else's model doing its thinking just now (the MCP door)?"""
    return "_call" in getattr(mind, "__dict__", {})


def _finish(mind, th, state, answer, sure=None):
    th.update(state=state, answer=answer, done_t=now_iso(), last_t=now_iso())
    if sure:
        th["sure"] = sure
    _save(mind, th)
    if th.get("why") == "asked" and mind.manifest.setting("reach", True):
        _bring_back(mind, th)
    done = [t for t in mind.live("thoughts") if t.get("state") != "open"]
    for t in done[:max(0, len(done) - KEEP)]:
        mind.stores["thoughts"].retire(t["id"], "faded")


def _bring_back(mind, th):
    """Someone asked it to think about this: it may bring the answer to them."""
    from datetime import timedelta
    from ..envelope import now
    from .reach import _pending
    from ..people import of
    who = th.get("who") or None
    if of(_pending(mind), who):
        return
    fields = {"text": "I've thought about what they asked me to (%s). %s" % (
        th["question"].rstrip(".?!"), th["answer"]), "kind": "thought", "roots": [th["id"]],
        "expires": (now() + timedelta(days=TELL_DAYS)).strftime("%Y-%m-%dT%H:%M:%SZ")}
    if who:
        fields["who"] = who
    mind.stores["reachouts"].append(
        make_record("ro", {"kind": "record", "ref": th["id"]}, salience=0.7, **fields))


# ── when ─────────────────────────────────────────────────────────────────────
def _open(mind):
    """Its open questions, someone's first, then the oldest: one is held to its end."""
    on = (mind.manifest.state.get("thinking_on") or {}).get("id")   # handed to an agent just now
    return sorted((t for t in mind.live("thoughts") if t.get("state") == "open"),
                  key=lambda t: (t["id"] != on, t.get("why") != "asked", t.get("t") or ""))


def _calm(mind):
    try:
        from ..wellbeing import urgent_now
        return not urgent_now(mind)
    except Exception:
        return True


def _step_minutes(mind):
    try:
        return max(0.0, float(mind.manifest.setting("think_step_minutes", STEP_MINUTES)))
    except (TypeError, ValueError):
        return STEP_MINUTES


def due(mind, state):
    if not mind.manifest.setting("think", True):
        return False
    last = state.get("last_think")
    if last and age_days(last) * 1440.0 < _step_minutes(mind):
        return False
    if any(True for _ in _open(mind)):
        return _calm(mind)
    w = state.get("last_wonder")
    if w and age_days(w) < _own_gap(mind):
        return False
    if int(state.get("exchanges", 0)) < 10 and not mind.live("experiences"):
        return False
    return _calm(mind) and _a_question(mind) is not None


def tidy(mind):
    """A question it has stayed with for days without an answer: it says so."""
    for t in mind.live("thoughts"):
        if t.get("state") == "open" and age_days(t.get("t")) > GIVE_UP_DAYS:
            _finish(mind, t, "unresolved", "I don't know yet.")


def run(mind):
    tidy(mind)
    todo = _open(mind)
    if not todo:
        q = _a_question(mind)
        if q is None:
            return
        rid = begin(mind, q[1], q[0], q[2], q[3], who=(q[2] or [None])[0], about=q[4])
        mind.manifest.state["last_wonder"] = now_iso()
        mind.manifest.save()
        if rid is None:
            return
    else:
        rid = todo[0]["id"]
    _advance(mind, rid)
    mind.manifest.state["thinking_on"] = {}
    mind.manifest.state["last_think"] = now_iso()
    mind.manifest.save()


# ── telling it ───────────────────────────────────────────────────────────────
def may_hear(th, who=None, company=None):
    w = th.get("with")
    if w is None:
        return True
    return (who or None) in w and not (company or {}).get("strangers") and \
        all(o in w for o in (company or {}).get("others") or [])


_SURE = {"sure": "you're sure of this", "fairly": "you're fairly sure",
         "not sure": "you're not sure"}
_BACK = re.compile(r"\b(?:did|have|had)\s+you\s+(?:\w+\s+){0,2}?(?:think|thought|decided?|figured?|"
                   r"slept|come\s+to)\b|\bwhat\s+(?:did|have)\s+you\s+(?:come\s+up\s+with|decided?|"
                   r"concluded?|think\s+about\s+it)\b|\bany\s+(?:thoughts|conclusions?)\b", re.I)


def lines(mind, who=None, company=None, incoming=None):
    """(lines, asked): what it is thinking over that this person may hear."""
    words = _words(incoming or "")
    back = bool(_BACK.search(str(incoming or "")))
    out = []
    for t in reversed(mind.live("thoughts")):
        if not may_hear(t, who, company) or age_days(t.get("last_t") or t.get("t")) > 14:
            continue
        mine = t.get("why") == "asked" and (t.get("who") or None) == (who or None)
        near = len(words & _words(t["question"])) >= (1 if back else 2)
        if t.get("state") == "open":
            if mine or near:
                last = t["steps"][-1]["text"] if t.get("steps") else ""
                out.append("- %s: still thinking. %s" % (_named(t), last))
        elif near or (mine and (back or not t.get("told_t"))
                      and age_days(t.get("done_t")) <= TELL_DAYS) or (
                t.get("with") is None and not t.get("told_t") and age_days(t.get("done_t")) <= 2):
            out.append("- %s: %s%s" % (_named(t), t.get("answer") or "", " (%s)" % _SURE[t["sure"]]
                                       if t.get("sure") in _SURE else ""))
        if len(out) >= 2:
            break
    return out, back and bool(out)


def _named(t):
    return "%s\"%s\"" % ("They asked you to think about " if t.get("why") == "asked" else "",
                         t["question"].rstrip("."))


def told(mind, who, reply):
    """Its own reply told them where it had come to: it has been said."""
    have = _words(reply or "")
    if not have:
        return
    for t in mind.live("thoughts"):
        if t.get("state") == "open" or t.get("told_t") or not may_hear(t, who):
            continue
        want = _words(t.get("answer")) - _words(t["question"])
        if t.get("answer") != "I don't know yet." and len(want & have) >= min(2, max(1, len(want))):
            t["told_t"] = now_iso()
            _save(mind, t)
