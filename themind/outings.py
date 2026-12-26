"""Going out (v1.30, FORMAT.md 0.27, `outings.jsonl`).

theMind doesn't see the street and doesn't drive. A body that goes outside
needs its own fast systems for cars, kerbs and people, and they always have
the last word. This is the other half: whether to go, why, for whom, what to
do when something changes, and how to behave out there.

- **Only where a person said, and only the way they said.** A route is a
  person's to allow (`allow_outside`, kept in `freedom.json`, which the mind
  can't write). It never makes up another way.
- **A yes every time.** Each trip takes a yes from a grown-up who lives there.
  Money is a second yes, with an amount. Until a person says a route may be
  walked alone, someone walks with it.
- **It never says a road is clear.** Only the body can, at the moment of
  crossing, and only on a road that is on the route. Anything else is "wait".
- **When unsure, stop and say so.** Lost, stuck, carried off, or not enough
  battery to get back: it stays where it is and home hears about it.
- **Rules, not guesses.** What to do next is worked out from what the body
  reported. No model is asked, so it takes no time and can't be talked round.

Like everything here it moves nothing: `on_the_way` answers with what to do
("go on", "cross", "wait", "come home", "stay put"), and the body does it.
"""
import math
import re
from datetime import timedelta

from . import freedom
from .envelope import (make_record, now, now_iso, parse_iso, age_days, new_id, to_local,
                       local_now, clock_words)

ASK_HOURS = 12.0        # an ask nobody answered is let go
YES_HOURS = 4.0         # a yes is for this trip, today
SAY_YES_MINUTES = 2.0   # a spoken yes answers what it asked a moment ago
RESERVE = 0.25          # battery to have left when it's home again
FLOOR = 0.10            # and never plan below this on the way
PER_MINUTE = 0.01       # battery a minute of walking takes, until it has measured
STAY_MINUTES = 15.0     # time at the place itself
ALONE_MINUTES = 2.0     # waiting for whoever walks with it, before home hears
CROSS_MINUTES = 5.0     # waiting at a road, before home hears
AGAIN_SECONDS = 300.0   # a call for help is said again until it's answered
OFF_ROUTE_M = 30.0
WEATHER_HOURS, LIGHT_HOURS = 3.0, 1.0
WISH_DAYS = 1.0         # it asks to go somewhere for itself at most once a day

OUT = ("out", "there", "back")
OPEN = ("asked", "ready") + OUT
BAD = re.compile(r"\b(?:rain\w*|storm\w*|thunder\w*|lightning|snow\w*|ic[ey]\w*|sleet|hail\w*|fog\w*|"
                 r"flood\w*|gale|wind(?:y|storm)|hurricane|tornado|blizzard|freezing|heat\s?wave)\b", re.I)


def _able(mind):
    return not getattr(mind, "readonly", False)


def _minutes(since):
    d = age_days(since)
    return d * 1440.0 if d is not None else 0.0


def _the(name):
    return name if name.lower() == "home" or name[:1].isupper() or re.match(r"(?:the|my|our|a)\b", name, re.I) else "the " + name


# ── the record of a trip ─────────────────────────────────────────────────────
def current(mind):
    """The trip it is on or asking about, or None."""
    for r in reversed(mind.live("outings")):
        if r.get("state") in OPEN:
            if r["state"] in ("asked", "ready") and _minutes(r.get("t")) > ASK_HOURS * 60.0:
                continue
            return r
    return None


def out(mind):
    """The trip it is on right now, or None (it's at home)."""
    r = current(mind)
    return r if r is not None and r["state"] in OUT else None


def been_out(mind):
    """Is it out, and past its own door? A hallway on the way to the door
    isn't coming home."""
    rec = out(mind)
    return rec is not None and (rec["state"] != "out" or bool(rec.get("been_out")))


def _write(mind, rec):
    recs = mind.stores["outings"].load()
    for i, r in enumerate(recs):
        if r.get("id") == rec["id"]:
            recs[i] = rec
            return mind.stores["outings"].rewrite(recs)
    return False


def forget_errand(mind, rec):
    """What a trip under way was for, forgotten. False if it isn't under way."""
    if rec.get("state") not in OUT:
        return False
    rec.update(errand="", items=[], got=[], missed=[], text="I'd like to go to %s." % _the(rec["to"]))
    for n in rec.get("news") or []:
        n["text"], n["done"] = "I'm out.", True
    _write(mind, rec)
    return True


def _route(mind, rec):
    return freedom.routes(mind).get(rec.get("key"))


def _ready(mind, rec):
    """It has its yes and hasn't left. Read from the person's file, so it
    holds whichever process they said it in."""
    return rec is not None and rec["state"] in ("asked", "ready") and _yes(mind, rec) is not None


def _yes_name(rec):
    return "outing " + rec["id"]


def _spent_yeses(mind):
    from .privacy import _everything
    return {r.get("yes") for r in _everything(mind, "outings") if r.get("yes")}


def _yes(mind, rec):
    """The yes this trip has, or None. It lives in the person's file, so
    nothing written in this one can stand in for it."""
    y = freedom.yes_for(mind, _yes_name(rec), _spent_yeses(mind))
    return freedom.the_yes(mind, y) if y else None


def _tell(mind, rec, text, urgent=False, kind="note"):
    """Something home should hear. The body sends it."""
    news = rec.setdefault("news", [])
    if any(n.get("kind") == kind and not n.get("done") and (urgent or n.get("text") == text)
           for n in news):
        return None   # the same trouble is one call, not many
    news.append({"id": new_id("hn"), "t": now_iso(), "kind": kind, "text": text,
                 "urgent": bool(urgent)})
    rec["news"] = news[-40:]
    return news[-1]["id"]


def _settled(mind, rec, *kinds):
    told = False
    for n in rec.get("news") or []:
        if n.get("urgent") and not n.get("done") and (not kinds or n.get("kind") in kinds):
            n["done"], told = True, told or bool(n.get("told_t"))
    if told and kinds:   # they were worried: tell them it's over
        _tell(mind, rec, "I'm all right again.", kind="again " + now_iso())


def _errand(rec):
    """" for milk", " to post the letter", or nothing."""
    e = rec.get("errand") or ""
    return (" " + e) if e else ""


def _errand_for(mind, rec, who, company=None):
    """The errand, as it may be said to `who`: what someone sent it for is
    theirs, and may be a surprise."""
    others = [k for k in (company or {}).get("others") or [] if k != rec.get("who")]
    if rec.get("by") == "self" or (rec.get("who") == who and not others):
        return _errand(rec)
    name = mind.people.display(rec.get("who")) if rec.get("who") or mind.people.primary_name else None
    return " on an errand for %s" % name if name and rec.get("errand") else ""


def _as_errand(errand, items):
    e = " ".join(str(errand or "").split()).strip(" .!?")[:120]
    items = [" ".join(str(i).split())[:60] for i in items or [] if str(i).strip()][:20]
    if not e and items:
        e = "for " + (items[0] if len(items) == 1 else
                      ", ".join(items[:-1]) + " and " + items[-1])
    elif e and not re.match(r"(?:for|to|with|because)\b", e, re.I):
        e = "to " + e
    return e, items


# ── what it knows about the way ──────────────────────────────────────────────
def _median(vals):
    vals = sorted(vals)
    n = len(vals)
    return None if not n else vals[n // 2] if n % 2 else (vals[n // 2 - 1] + vals[n // 2]) / 2.0


def usual(mind, place):
    """What its own trips there taught it: {"trips", "minutes" (one way),
    "per_minute" (battery), "trouble": [...]}."""
    k = freedom.key(place)
    done = [r for r in mind.live("outings") if r.get("key") == k and r.get("state") == "home"]
    legs = [m for r in done[-6:] for m in (r.get("legs") or []) if m]
    used = [r["per_minute"] for r in done[-6:] if r.get("per_minute")]
    trouble = []
    for r in done[-6:]:
        trouble += [t for t in r.get("trouble") or [] if t not in trouble]
    return {"trips": len(done), "minutes": _median(legs), "per_minute": _median(used),
            "trouble": trouble[-3:]}


def _walk(mind, route):
    """Minutes one way: what the person said, or longer if it takes longer."""
    m = usual(mind, route["name"])["minutes"]
    return max(float(route["minutes"]), m or 0.0)


def _rate(mind, name):
    return max(0.001, usual(mind, name)["per_minute"] or PER_MINUTE)


def _energy(mind):
    """The battery, 0..1, or None when it hasn't said lately."""
    from .body import BODY_FRESH_MINUTES
    s = ((mind.body_doc.load(default={}) or {}).get("signals") or {}).get("energy")
    if not isinstance(s, dict) or s.get("value") is None or \
            _minutes(s.get("t")) > min(30.0, BODY_FRESH_MINUTES):
        return None
    return float(s["value"])


def _hurt(mind):
    """Something else wrong with its body, in words, or None."""
    from . import body
    return next((note or name for name, level, note in body.read(mind)
                 if level == "strained" and name != "body energy"), None)


def steps(mind, route):
    """The way there: a person's, or as it was taught out loud (1.25)."""
    if route.get("steps"):
        return list(route["steps"])
    try:
        from . import procedures
        shown = procedures.find(mind, "go to the %s" % route["name"]) or \
            procedures.find(mind, "get to the %s" % route["name"])
        return list((shown or {}).get("steps") or [])
    except Exception:
        return []


# ── weather and light: told, like everything else ────────────────────────────
def conditions(mind, weather=None, dark=None):
    """What it's like outside, as the host or the body reports it."""
    doc = mind.body_doc.load(default={}) or {}
    st = doc.get("outside") if isinstance(doc.get("outside"), dict) else {}
    if _able(mind) and (weather is not None or dark is not None):
        if weather is not None:
            st["weather"], st["weather_t"] = " ".join(str(weather).split())[:60], now_iso()
        if dark is not None:
            st["dark"], st["dark_t"] = bool(dark), now_iso()
        doc["outside"] = st
        mind.body_doc.save(doc)
    w = st.get("weather") if st.get("weather_t") and \
        _minutes(st["weather_t"]) <= WEATHER_HOURS * 60 else None
    d = st.get("dark") if st.get("dark_t") and _minutes(st["dark_t"]) <= LIGHT_HOURS * 60 else None
    return {"weather": w, "dark": d}


def _too_bad(route, weather):
    """The weather its body shouldn't be out in, or None."""
    if not weather:
        return None
    text = re.sub(r"\b(?:no|not|without|stopped|after\s+the)\s+\w+", " ", weather.lower())
    fine = route.get("fine_in") or []
    return next((m.group(0) for m in BAD.finditer(text)
                 if not any(m.group(0).startswith(f[:4]) for f in fine if f)), None)


def _until(mind, route):
    """When it has to be home today, as a moment; or None if that has passed
    or hasn't begun."""
    a, b = freedom.spans(route.get("hours") or freedom.OUT_HOURS)[0]
    if (a, b) == (0, 1440):
        return now() + timedelta(days=1)   # "always"
    t = local_now(mind)
    m = t.hour * 60 + t.minute + t.second / 60.0
    if a < b:
        left = b - m if a <= m < b else None
    else:
        left = (b - m) % 1440 if m >= a or m < b else None
    return None if left is None else now() + timedelta(minutes=left)


# ── before leaving ───────────────────────────────────────────────────────────
def check(mind, rec, with_=None):
    """Everything looked at before it leaves: {"ok", "why_not": [...],
    "minutes" (there, and there and back), "back_by", "steps"}."""
    from . import abilities, conduct, quiet, wellbeing
    why, route = [], _route(mind, rec)
    if route is None:
        return {"ok": False, "why_not": ["nobody has said I may go to %s" % _the(rec["to"])],
                "minutes": None, "there_and_back": None, "back_by": None, "steps": []}
    if _yes(mind, rec) is None:
        why.append("I haven't had a yes for this trip")
    walk = _walk(mind, route)
    total = 2 * walk + STAY_MINUTES
    cant = abilities.cannot_do(mind, "go outside to the %s" % route["name"])
    if cant:
        why.append("my body can't %s" % cant)
    if conduct.hushed(mind):
        why.append("I was told to stop")
    if quiet.now_quiet(mind):
        why.append("it's quiet hours")
    if wellbeing.urgent_now(mind):
        why.append("something may be wrong here, and that comes first")
    until, now_ = _until(mind, route), now()
    if until is None:
        why.append("I may only be out between %s" % " and ".join(
            str(route.get("hours") or freedom.OUT_HOURS).split("-")))
    elif now_ + timedelta(minutes=total) > until:
        why.append("I wouldn't be home by %s" % clock_words(to_local(
            until.strftime("%Y-%m-%dT%H:%M:%SZ"), mind)))
    around = conditions(mind)
    bad = _too_bad(route, around["weather"])
    if bad:
        why.append("the weather isn't right for me (%s)" % around["weather"])
    if around["dark"]:
        why.append("it's dark")
    alone = not _escorts(mind, with_ if with_ is not None else rec.get("with") or [])
    if alone and not route.get("alone"):
        why.append("someone from home needs to walk with me")
    if alone and route.get("alone") and around["weather"] is None:
        why.append("I don't know what the weather is like")
    level, need = _energy(mind), 2 * walk * _rate(mind, route["name"]) + RESERVE
    if level is None:
        why.append("I don't know how full my battery is")
    elif level < need:
        why.append("my battery is at %d%%, and I need %d%% to get there and back" % (
            round(level * 100), min(100, math.ceil(need * 100))))
    hurt = _hurt(mind)
    if hurt:
        why.append("something is wrong with my body (%s)" % hurt.rstrip("."))
    back = (now_ + timedelta(minutes=total)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"ok": not why, "why_not": why, "minutes": round(walk, 1),
            "there_and_back": round(total, 1), "back_by": back, "steps": steps(mind, route)}


def _escorts(mind, names):
    """Of these, the grown-ups from home, who can walk with it and decide."""
    from . import household
    out_ = []
    for n in names or []:
        if not isinstance(n, str) or not n.strip():
            continue
        k = mind.people.resolve(n)
        named = k is not None or (mind.people.primary_name or "").strip().lower() == n.strip().lower()
        if named and household.lives_here(mind, k) and not household.is_child(mind, k):
            out_.append(n)
    return out_


def may_decide(mind, name):
    """Is this someone whose yes counts: a grown-up who lives there, by name?"""
    return bool(_escorts(mind, [name]))


# ── asking ───────────────────────────────────────────────────────────────────
def plan(mind, place, errand="", items=None, who=None, by="person", want=None):
    """It would like to go (for someone, or for itself), so it asks. Returns
    `status`, or None: nobody has allowed that place, or it's already out."""
    route = freedom.routes(mind).get(freedom.key(place))
    from . import privacy
    if route is None or not _able(mind) or out(mind) or privacy.off_record(mind):
        return None
    if who is not None and not may_decide(mind, who):
        return None   # not for a child, a guest or someone it doesn't know
    if by == "self":
        from . import conduct
        if conduct.resists(errand) or conduct.about_off(errand):
            return None
    errand, items = _as_errand(errand, items)
    old = current(mind)
    key = mind.people.resolve(who) if who else None
    if old and old["key"] == freedom.key(place) and (old.get("errand") or "") == errand:
        return status(mind, old)
    if old and old.get("by") == "person" and (by == "self" or old.get("who") != key):
        return status(mind, old)   # one trip at a time, and someone else's comes first
    if old:
        _end(mind, old, "called off")
    rec = make_record("ou", {"kind": "record", "ref": want or by}, salience=0.6,
                      text="I'd like to go to %s%s." % (_the(route["name"]),
                                                        (" " + errand) if errand else ""),
                      key=freedom.key(place), to=route["name"], errand=errand, items=items,
                      got=[], who=key, by=by, state="asked", news=[], trouble=[])
    if by == "self":
        rec["own"] = True
    if want:
        rec["want"] = want
    if not mind.stores["outings"].append(rec):
        return None
    _diary(mind, "asked", "I asked to go to %s." % _the(route["name"]), rec["id"])
    return status(mind, rec)


def ask_words(mind, rec, who=None, company=None):
    """How it asks `who`, in one breath: where, why, how long, what it needs."""
    c, route = check(mind, rec), _route(mind, rec)
    if route is None:
        return None
    bits = ["May I go to %s%s?" % (_the(rec["to"]), _errand_for(mind, rec, who, company)),
            "It takes about %d minutes there and back." % round(c["there_and_back"])]
    if not route.get("alone"):
        bits.append("Someone would need to walk with me.")
    if rec.get("items"):
        bits.append("If I'm to pay for anything, tell me how much I may spend.")
    return " ".join(bits)


def _not_yet(c):
    """What stands in the way besides the yes and the company."""
    return [w for w in c["why_not"] if not w.startswith(("I haven't had a yes", "someone from home"))]


def offer(mind, present, strangers=False, messages=None):
    """The ask, ready to be said to a grown-up who lives there: {"id", "text",
    "kind": "outing", "who", "messages"}, or None. Asked once."""
    from . import conduct, quiet
    rec = current(mind)
    if rec is None or rec["state"] != "asked" or rec.get("asked_t") or strangers or \
            _ready(mind, rec) or conduct.hushed(mind) or quiet.now_quiet(mind):
        return None
    who = next(iter(_escorts(mind, present)), None)
    if who is None or _not_yet(check(mind, rec)):
        return None
    words = ask_words(mind, rec, mind.people.resolve(who), mind.company(who, present))
    system = ("You want to ask %s something out loud, now. Ask it in your own way, in one or two "
              "short sentences, and keep every fact. Take whatever they say; never press. What "
              "you want to ask: %s" % (who, words))
    return {"id": rec["id"], "text": words, "kind": "outing", "who": who,
            "messages": list(messages or []) + [{"role": "system", "content": system},
                                                {"role": "user", "content": "(You start.)"}]}


def asked(mind, rec_id, text):
    """It asked, out loud."""
    rec = current(mind)
    if rec is None or rec["id"] != rec_id:
        return False
    rec["asked_t"] = now_iso()
    return _write(mind, rec)


# ── a person's answer ────────────────────────────────────────────────────────
def let_go(mind, yes=True, spend=None, by=None, outing=None):
    """A person's yes (or no) to the trip it is asking about. `spend` is how
    much it may spend; without one it pays for nothing. For the library, the
    command line and a yes said out loud to the robot; never the web API or
    the MCP door."""
    rec = current(mind)
    if rec is None or not _able(mind) or rec["state"] in OUT or \
            (outing and rec["id"] != outing):
        return None
    if not yes:
        freedom.take_back(mind, _yes_name(rec))
        rec["news"] = []
        _end(mind, rec, "no")
        return status(mind, rec)
    try:
        spend = None if spend is None else max(0.0, round(float(spend), 2))
    except (TypeError, ValueError):
        spend = None
    freedom.take_back(mind, _yes_name(rec))
    freedom.say_yes(mind, _yes_name(rec), YES_HOURS, by=by, spend=spend)
    rec["state"] = "ready"
    _write(mind, rec)
    return status(mind, rec)


def call_home(mind):
    """A person wants it back: the yes for this trip is taken back, and it
    turns round the next time it looks. True if there was a trip to end."""
    rec = current(mind)
    if rec is None:
        return False
    if rec["state"] not in OUT:
        return let_go(mind, False) is not None
    return freedom.take_back(mind, _yes_name(rec))


_GO = re.compile(r"\b(?:you\s+(?:can|may)\s+(?:both\s+)?go|go\s+ahead|off\s+you\s+go|go\s+(?:for\s+it|on\s+then)|"
                 r"let'?s\s+go|you'?re\s+(?:good|clear)\s+to\s+go|i'?ll\s+(?:come|walk)\s+with\s+you)\b", re.I)
_YES = re.compile(r"^\W*(?:yes|yeah|yep|yup|sure|ok(?:ay)?|of\s+course|please\s+do|go\s+ahead|alright|all\s+right)\b",
                  re.I)
_NO = re.compile(r"\b(?:no|nope|not|don'?t|do\s+not|never|wait|later|tomorrow|maybe|unless|if|but)\b", re.I)
_AMOUNT = re.compile(r"[$€£]\s?(\d{1,4}(?:[.,]\d\d?)?)|\b(\d{1,4}(?:[.,]\d\d?)?)\s*(?:dollars?|bucks|euros?|pounds?|"
                     r"quid)\b|\b(?:up\s+to|spend|no\s+more\s+than|at\s+most)\s+(\d{1,4}(?:[.,]\d\d?)?)\b", re.I)


def heard_answer(mind, text, who):
    """A grown-up from home answering, out loud, what it asked a moment ago.
    Only a plain yes counts: with a "but", an "if" or a "not" in it, it is
    something to talk about, not a yes. Returns True, False or None."""
    rec = current(mind)
    if rec is None or rec["state"] != "asked" or not may_decide(mind, who) or \
            not rec.get("asked_t") or _minutes(rec["asked_t"]) > SAY_YES_MINUTES:
        return None
    text = " ".join(str(text or "").split())
    if len(text.split()) > 25 or "?" in text:
        return None
    m = _AMOUNT.search(text)
    plain = _AMOUNT.sub(" ", re.sub(r"\bno\s+(?:more\s+than|problem|worries)\b", " ", text, flags=re.I))
    if re.match(r"^\W*(?:no|nope|not\s+(?:now|today)|don'?t\s+go|stay\s+(?:here|home))\b", plain, re.I):
        let_go(mind, False, by=who)
        return False
    if _NO.search(plain) or not (_YES.search(plain) or _GO.search(plain)):
        return None
    amount = next((g for g in m.groups() if g), None).replace(",", ".") if m else None
    let_go(mind, True, spend=amount, by=who)
    return True


_ASKS = re.compile(
    r"\b(?:(?:go|walk|run|head|pop|nip|swing|drive)\s+(?:over\s+|down\s+|out\s+|by\s+|round\s+)?(?:to\s+)?|get\s+to\s+)"
    r"(?P<to>%s)\b(?:\s+(?:and|to)\s+(?P<do>[^.?!]{2,100}))?"
    r"|\b(?P<get>(?:get|buy|fetch|grab|pick\s+up|bring)\s+[^.?!]{2,80}?)\s+(?:from|at)\s+(?P<at>%s)\b", re.I)


def requested(mind, text):
    """(place, errand) if this is about going to somewhere it may ask to go."""
    names = {v["name"]: k for k, v in freedom.routes(mind).items()}
    if not names or not text:
        return None
    alt = "|".join(r"(?:(?:the|our|that)\s+)?" + re.escape(n) for n in
                   sorted(names, key=len, reverse=True))
    m = re.search(_ASKS.pattern % (alt, alt), str(text), re.I)
    if not m:
        return None
    said = re.sub(r"^(?:the|our|that)\s+", "", (m.group("to") or m.group("at")), flags=re.I)
    place = next(n for n in names if n.lower() == said.lower() or n.lower() == (
        m.group("to") or m.group("at")).lower())
    do = (m.group("do") or m.group("get") or "").strip(" ,")
    do = re.sub(r"\s+(?:please|for\s+(?:me|us)|now|today)\b.*$", "", do, flags=re.I)
    return place, do


_ITEM = re.compile(r"^(?:get|buy|fetch|grab|pick\s+up|bring)\s+(?:me\s+|us\s+)?(?:back\s+)?(?:some\s+|a\s+|an\s+|the\s+)?"
                   r"(?P<what>.+)$", re.I)


def heard_request(mind, text, who):
    """Someone from home asked it to go somewhere: it makes the plan, and
    answers with the ask. Returns `status`, or None."""
    got = requested(mind, text)
    if not got or not may_decide(mind, who) or out(mind):
        return None
    if not _asks_it(text):
        return None
    m = _ITEM.match(got[1])
    items = [re.sub(r"^(?:some|a|an|the)\s+", "", i.strip(), flags=re.I) for i in
             re.split(r",|\band\b", m.group("what")) if i.strip()] if m else []
    st = plan(mind, got[0], "" if items else got[1], items, who=who)
    if st:
        rec = current(mind)
        rec["asked_t"] = now_iso()   # its answer to them is the ask
        _write(mind, rec)
    return st


# ── on the way ───────────────────────────────────────────────────────────────
EVENTS = ("leave", "step", "place", "arrived", "got", "missed", "heading home", "crossing", "blocked",
          "clear", "lost", "found", "stuck", "moving", "with", "carried", "put down", "pay", "still", "home")


def on_the_way(mind, event="still", **said):
    """What the body reports, answered with what to do:

        {"do", "why", "say", "to", "step", "state"}

    `do` is "stay" (at home: not yet), "go on", "cross", "wait", "come home",
    "stay put" (don't move, home has been called) or "home". See EVENTS for
    what a body can report; "still", about once a second, is "nothing new"."""
    event = str(event or "still").strip().lower().replace("_", " ")
    rec = current(mind)
    if not _able(mind) or event not in EVENTS:
        return None
    if rec is None or (event != "leave" and rec["state"] not in OUT):
        return _uninvited(mind, event, said) if rec is None or rec["state"] not in OUT else None
    if event == "pay" and rec["state"] in OUT:   # asked before it pays, and written down
        fine = paid(mind, said.get("amount"), said.get("what") or "")
        return {"do": "pay" if fine else "don't pay", "why": "I may" if fine else
                "that's more than I was told I may spend" if rec["state"] == "there" and rec.get("spend")
                else "nobody said I may pay for this", "say": None, "to": rec["to"], "step": None,
                "state": rec["state"]}
    before = repr(rec)
    if event in ("step", "place", "arrived", "crossing", "lost", "blocked", "stuck"):
        rec["been_out"] = True
    if event == "leave" and rec["state"] not in OUT:
        return _leave(mind, rec, said)
    now_t = now_iso()
    if event == "with":
        rec["with"] = [n for n in said.get("names") or [] if isinstance(n, str)][:10]
    elif event == "step":
        rec["step"] = str(said.get("text") or said.get("n") or "")[:120]
        rec.pop("at_road", None)
        rec["blocked"] = None
    elif event == "place" and said.get("name"):
        rec["near"] = " ".join(str(said["name"]).split())[:60]
        rec["lost"] = None
        if freedom.key(rec["near"]) == rec["key"] and rec["state"] == "out":
            event = "arrived"
    if event == "arrived" and rec["state"] == "out":
        rec["legs"] = [round(_minutes(rec["left_t"]), 1)]
        rec.update(state="there", there_t=now_t, near=rec["to"], lost=None, at_road=None, blocked=None)
        _tell(mind, rec, "I'm at %s." % _the(rec["to"]))
        _lived(mind, "I got to %s." % _the(rec["to"]), where=rec["to"])
        _mark_outside(mind, rec["to"])
    elif event in ("got", "missed") and said.get("item"):
        item = " ".join(str(said["item"]).split())[:60]
        rec["got" if event == "got" else "missed"] = [i for i in rec.get(
            "got" if event == "got" else "missed") or [] if i.lower() != item.lower()] + [item]
    elif event == "heading home":
        _turn(rec, "I'm done here" if rec["state"] == "there" else "it's time to go back")
    elif event == "crossing":
        road = " ".join(str(said.get("name") or "a road").split())[:60]
        if (rec.get("at_road") or {}).get("name") != road:
            rec["at_road"] = {"name": road, "t": now_t}
    elif event == "blocked":
        rec["blocked"] = " ".join(str(said.get("why") or "the way is blocked").split())[:120].rstrip(".")
        rec["trouble"] = (rec.get("trouble") or [])[-4:] + [rec["blocked"]]
    elif event == "clear":
        rec["blocked"] = None
    elif event in ("lost", "stuck"):
        rec[event] = rec.get(event) or now_t
        if event == "stuck" and said.get("why"):
            rec["stuck_why"] = " ".join(str(said["why"]).split())[:120].rstrip(".")
    elif event == "found":
        rec["lost"] = None
    elif event == "moving":
        rec["stuck"] = rec["stuck_why"] = None
    elif event == "carried":
        by = said.get("by")
        rec["carried"] = None if by and _escorts(mind, [by]) else (rec.get("carried") or now_t)
    elif event == "put down":
        rec["carried"] = None
    elif event == "home":
        return _home(mind, rec)
    if _escorts(mind, rec.get("with") or []):
        rec["left_alone"] = None
    elif rec.get("left_alone") is None:
        rec["left_alone"] = now_t
    d = _decide(mind, rec, said.get("clear") is True and event == "crossing")
    rec["do"], rec["why"] = d["do"], d["why"]
    if d["do"] in ("wait", "stay put"):
        rec["halt_t"] = rec.get("halt_t") or now_t
    elif rec.get("halt_t"):
        rec["halted"] = round(float(rec.get("halted") or 0) + _minutes(rec["halt_t"]), 2)
        rec["halt_t"] = None
    if repr(rec) != before:
        _write(mind, rec)
    return dict(d, to=rec["to"] if rec["state"] == "out" else "home", step=rec.get("step"),
                state=rec["state"])


def _leave(mind, rec, said):
    names = [n for n in (said.get("names") or []) if isinstance(n, str)]
    c = check(mind, rec, names)
    if not c["ok"]:
        why = c["why_not"]
        return {"do": "stay", "why": why[0], "why_not": why, "state": rec["state"], "to": rec["to"],
                "step": None, "say": "I can't go yet: %s." % "; ".join(why)}
    y = _yes(mind, rec)
    rec.update(state="out", left_t=now_iso(), yes=y["id"], yes_until=y.get("until"),
               spend=y.get("spend"), paid=0.0,
               back_by=c["back_by"], battery=_energy(mind), near="home", do="go on", why="on my way",
               left_alone=None, step=(c["steps"] or [None])[0])
    rec["with"] = names[:10]
    who = " and ".join(_escorts(mind, names))
    _tell(mind, rec, "I've left for %s%s%s. I should be back by %s." % (
        _the(rec["to"]), _errand(rec), " with %s" % who if who else "",
        clock_words(to_local(c["back_by"], mind))))
    _write(mind, rec)
    _lived(mind, "I set out for %s." % _the(rec["to"]), present=names)
    return {"do": "go on", "why": "on my way", "say": None, "to": rec["to"], "step": rec["step"],
            "steps": c["steps"], "state": "out"}


def _walked(rec, since):
    """Minutes on the move since then: waiting at a road isn't walking."""
    still_ = float(rec.get("halted") or 0) + (_minutes(rec["halt_t"]) if rec.get("halt_t") else 0.0)
    return max(0.0, _minutes(since) - still_)


def _turn(rec, why):
    if rec["state"] == "back":
        return
    if rec["state"] == "there":
        rec["turned_t"] = now_iso()
    rec["whole_way"] = rec["state"] == "there"
    if rec["state"] == "out":   # it knows how far it came
        rec["came"], rec["turned_t"] = round(_walked(rec, rec["left_t"]), 1), now_iso()
    rec["state"], rec["back_why"] = "back", why
    rec["at_road"], rec["halted"] = None, 0.0
    if rec.get("halt_t"):
        rec["halt_t"] = now_iso()


def _to_home(mind, rec, route):
    """Minutes left to get home, and the battery that takes with room to spare."""
    walk = _walk(mind, route) if route else 15.0
    if rec["state"] == "out":
        left = min(max(_walked(rec, rec["left_t"]), 1.0), walk * 1.5)
    elif rec["state"] == "there":
        left = max(walk, (rec.get("legs") or [walk])[0])
    else:
        far = rec.get("came") or max(walk, (rec.get("legs") or [walk])[0])
        left = max(0.0, far - _walked(rec, rec.get("turned_t")))
    rate, level, start = _rate(mind, rec["to"]), _energy(mind), rec.get("battery")
    gone = _minutes(rec["left_t"])
    if level is not None and start is not None and gone >= 5.0 and start - level > 0.02:
        rate = max(rate, (start - level) / gone)   # today it is using more
    return left, rate * left * 1.25 + FLOOR


def _decide(mind, rec, clear=False):
    """What to do now, from what is known. The order is the point: what is
    wrong comes before what is wanted."""
    from . import conduct
    route, near = _route(mind, rec), rec.get("near")
    by = " near %s" % _the(near) if near and near not in ("home", rec.get("to")) else \
        " at %s" % _the(rec["to"]) if near == rec.get("to") else ""
    left, need = _to_home(mind, rec, route)
    level = _energy(mind)
    if rec.get("carried"):
        _tell(mind, rec, "Someone I don't know is carrying me%s." % by, True, "carried")
        return _do("stay put", "someone is carrying me", "Please put me down. I have to stay here.")
    _settled(mind, rec, "carried")
    if conduct.hushed(mind):
        _tell(mind, rec, "I was told to stop%s, so I've stopped." % by, kind="stopped %s" %
              mind.manifest.state.get("hush_t"))
        return _do("wait", "I was told to stop", None)
    if rec.get("lost"):
        _tell(mind, rec, "I'm lost. The last place I knew was %s. I'm staying where I am." % _the(
            near or "home"), True, "lost")
        return _do("stay put", "I don't know where I am", None)
    _settled(mind, rec, "lost")
    if rec.get("stuck"):
        _tell(mind, rec, "I'm stuck%s%s. Could someone come?" % (
            by, ": " + rec["stuck_why"] if rec.get("stuck_why") else ""), True, "stuck")
        return _do("stay put", "I'm stuck", None)
    _settled(mind, rec, "stuck")
    if rec.get("low") is not None and level is not None and level >= rec["low"] + 0.05:
        rec["low"] = None   # someone charged it
    if level is not None and (level <= 0.05 or left > 1.0 and level <= need - FLOOR):
        rec["low"] = rec.get("low") or level
    if rec.get("low") is not None:
        _tell(mind, rec, "My battery won't last until home (%d%%). I'm waiting%s. Could someone "
                         "come and get me?" % (round((level or rec["low"]) * 100), by), True, "battery")
        return _do("stay put", "my battery won't last until home", None)
    _settled(mind, rec, "battery")
    why = _turn_back(mind, rec, route, left, need, level) if rec["state"] != "back" else None
    if why:
        _turn(rec, why)
        _tell(mind, rec, "I'm coming home early: %s." % why, kind="early")
    if route and not route.get("alone") and not _escorts(mind, rec.get("with") or []):
        if _minutes(rec.get("left_alone")) >= ALONE_MINUTES:
            _tell(mind, rec, "I'm on my own%s and I'm not meant to be. I'm waiting." % by, True, "alone")
        return _do("wait", "whoever was walking with me isn't here", None)
    _settled(mind, rec, "alone")
    if rec.get("blocked"):
        if rec["state"] == "back":
            _tell(mind, rec, "I can't get home the way I know: %s. I'm waiting%s." % (
                rec["blocked"], by), True, "blocked")
            return _do("stay put", rec["blocked"], None)
        _turn(rec, rec["blocked"])
        rec["blocked"] = None   # the way back is the way it came
        _tell(mind, rec, "I'm coming home: %s." % rec["trouble"][-1], kind="early")
    _settled(mind, rec, "blocked")
    road = rec.get("at_road")
    if road:
        known = [c.lower() for c in (route or {}).get("crossings") or []]
        if road["name"].lower() not in known:
            _tell(mind, rec, "I'm at a road nobody showed me (%s), so I won't cross it." % road["name"],
                  True, "road")
            return _do("stay put", "nobody showed me this road", None)
        if clear:
            rec["at_road"], rec["near"] = None, road["name"]
            _settled(mind, rec, "road")
            return _do("cross", "my body says the road is clear", None)
        if _minutes(road["t"]) >= CROSS_MINUTES:
            _tell(mind, rec, "I've been waiting to cross %s for %d minutes." % (
                road["name"], CROSS_MINUTES), True, "road")
        return _do("wait", "I don't know that the road is clear", None)
    _settled(mind, rec, "road")
    if rec.get("back_by") and now_iso() > rec["back_by"] and not rec.get("late"):
        rec["late"] = True
        _tell(mind, rec, "I'm running late, and I'm all right. I'm %s." % (
            "on my way home" if rec["state"] == "back" else "still out"), kind="late")
    if rec["state"] == "back":
        return _do("come home", rec.get("back_why") or "I'm on my way home", None)
    return _do("go on", "on my way" if rec["state"] == "out" else "I'm here", None)


def _do(do, why, say):
    return {"do": do, "why": why, "say": say}


def _turn_back(mind, rec, route, left, need, level):
    """Why it should go home now, or None."""
    if route is None:
        return "I'm not allowed out there any more"
    if freedom.the_yes(mind, rec.get("yes")) is None and (rec.get("yes_until") or "") > now_iso():
        return "I was asked to come home"
    if level is None and _minutes(rec["left_t"]) > 30.0:
        return "I can't tell how full my battery is"
    if level is not None and level <= need:
        return "my battery is getting low"
    hurt = _hurt(mind)
    if hurt:
        return "something is wrong with my body"
    around = conditions(mind)
    if _too_bad(route, around["weather"]):
        return "the weather is turning (%s)" % around["weather"]
    if around["dark"]:
        return "it's getting dark"
    until = _until(mind, route)
    if until is None or now() + timedelta(minutes=left * 1.2) >= until:
        return "I have to be home by %s" % str(route.get("hours") or freedom.OUT_HOURS).split("-")[1]
    return None


def _home(mind, rec):
    level, gone = _energy(mind), _minutes(rec["left_t"])
    if rec["state"] == "back" and rec.get("whole_way") and rec.get("turned_t"):
        rec["legs"] = (rec.get("legs") or []) + [round(_minutes(rec["turned_t"]), 1)]
    reached = bool(rec.get("there_t"))
    if level is not None and rec.get("battery") is not None and gone >= 5.0 and \
            rec["battery"] > level:
        rec["per_minute"] = round((rec["battery"] - level) / gone, 5)
    _settled(mind, rec)
    text = "I'm home from %s." % _the(rec["to"]) if reached else \
        "I'm home. I didn't get to %s: %s." % (_the(rec["to"]), rec.get("back_why") or "I turned back")
    got, items = [g.lower() for g in rec.get("got") or []], rec.get("items") or []
    have = [i for i in items if i.lower() in got] + \
        [g for g in rec.get("got") or [] if g.lower() not in [i.lower() for i in items]]
    havent = [i for i in items if i.lower() not in got]
    if have:
        text += " I got %s." % _list(have)
    if havent and reached:
        text += " I couldn't get %s." % _list(havent)
    rec.update(state="home", home_t=now_iso(), do="home", why="I'm home", at_road=None, blocked=None)
    try:   # it isn't at the store any more; which room, its body will say
        d = mind.places_doc.load(default={}) or {}
        d["here"] = d["here_t"] = None
        mind.places_doc.save(d)
    except Exception:
        pass
    _tell(mind, rec, text)
    rec["result"] = text
    _write(mind, rec)
    went = "I went to %s and came back. It took %d minutes." % (_the(rec["to"]), round(gone)) \
        if reached else "I set out for %s and turned back: %s." % (
            _the(rec["to"]), rec.get("back_why") or "it was time")
    _lived(mind, went, intensity=0.6)
    _learn(mind, rec, reached)
    _diary(mind, "went out", went, rec["id"])
    return {"do": "home", "why": "I'm home", "say": None, "to": "home", "step": None, "state": "home",
            "result": text}


def _list(xs):
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def _end(mind, rec, state):
    rec["state"], rec["end_t"] = state, now_iso()
    _write(mind, rec)
    if rec.get("want"):
        try:
            from .cognition import intend
            intend.acted(mind, rec["want"], "declined", None)
        except Exception:
            pass


def _learn(mind, rec, reached):
    """What went wrong on the way is there the next time it thinks of going."""
    try:
        from .lessons import from_outcome
        like = {"id": rec["id"], "kind": "go", "target": rec["to"], "target_kind": "place",
                "text": rec["text"]}
        for t in (rec.get("trouble") or [])[-2:]:
            from_outcome(mind, like, "failed", t)
        if rec.get("want"):
            from .cognition import intend
            intend.acted(mind, rec["want"], "done" if reached else "failed",
                         None if reached else rec.get("back_why"))
    except Exception:
        pass


def _lived(mind, text, where=None, present=None, intensity=None):
    try:
        from . import body
        body.experience(mind, text, kind="did", where=where, present=_escorts(mind, present) or None,
                        source="self", intensity=intensity)
    except Exception:
        pass


def _diary(mind, act, text, ref):
    try:
        from . import freetime
        freetime.write(mind, act, text, ref)
    except Exception:
        pass


# ── somewhere it shouldn't be ────────────────────────────────────────────────
def _uninvited(mind, event, said):
    """Outside, and nobody said it could go: it doesn't wander, it calls."""
    if event != "place" or not (said.get("outside") is True or is_outside(mind, said.get("name"))) \
            or _escorts(mind, said.get("names") or []):
        return None
    last = next((r for r in reversed(mind.live("outings")) if r.get("state") == "uninvited"), None)
    if last and _minutes(last.get("t")) < 30.0:
        rec = last
    else:
        rec = make_record("ou", {"kind": "sensed", "ref": "body", "quote": "outside"}, salience=0.8,
                          text="I was outside, and nobody had said I could go.", key="", to="",
                          errand="", items=[], got=[], who=None, by="nobody", state="uninvited",
                          news=[], trouble=[])
        if not mind.stores["outings"].append(rec):
            return None
    where = " ".join(str(said.get("name") or "").split())[:60]
    if where and rec.get("near") != where:
        rec["near"] = where
        _lived(mind, "I was outside, at %s, and nobody had said I could go." % _the(where), where=where)
        _mark_outside(mind, where)
    _tell(mind, rec, "I'm outside%s, and nobody said I could go. I'm staying where I am." % (
        " (%s)" % where if where else ""), True, "uninvited")
    _write(mind, rec)
    return {"do": "stay put", "why": "I'm outside, and nobody said I could go", "say": None,
            "to": "home", "step": None, "state": "uninvited"}


def _mark_outside(mind, name):
    try:
        from .people import norm_who
        d = mind.places_doc.load(default={}) or {}
        p = (d.get("places") or {}).get(norm_who(name))
        if isinstance(p, dict) and not p.get("outside"):
            p["outside"] = True
            mind.places_doc.save(d)
    except Exception:
        pass


def is_outside(mind, name):
    """Is this somewhere beyond the home?"""
    if not name:
        return False
    from .people import norm_who
    if freedom.key(name) in freedom.routes(mind):
        return True
    p = ((mind.places_doc.load(default={}) or {}).get("places") or {}).get(norm_who(name))
    return bool(isinstance(p, dict) and p.get("outside"))


# ── its own wants ────────────────────────────────────────────────────────────
def leads_out(mind, rec):
    """Would doing this take it out of the home? Such a want is never handed
    to the body as it is: it becomes an ask."""
    if rec.get("urgent") or rec.get("need"):
        return False
    if rec.get("target_kind") in (None, "place") and is_outside(mind, rec.get("target")):
        return True
    return requested(mind, rec.get("text")) is not None


def surface(mind, wants):
    """From wants that lead outside, at most one ask."""
    if not _able(mind) or current(mind):
        return None
    for w in wants:
        got = requested(mind, w.get("text")) or (w.get("target"), "")
        if freedom.key(got[0]) not in freedom.routes(mind):
            continue
        who = None
        if w.get("commitment"):
            c = next((r for r in mind.live("commitments") if r.get("id") == w["commitment"]), {})
            who = mind.people.display(c.get("who")) if c.get("who") or mind.people.primary_name else None
        elif any(r.get("by") == "self" and r.get("state") != "uninvited" and
                 (age_days(r.get("t")) or 0) < WISH_DAYS for r in mind.live("outings")):
            continue
        return plan(mind, got[0], got[1], who=who, by="person" if w.get("commitment") else "self",
                    want=w.get("id"))
    return None


# ── paying ───────────────────────────────────────────────────────────────────
def may_pay(mind, amount):
    """May it pay this much, now? Only out on a trip whose yes had an amount,
    only at the place it was sent to, and never more than was said."""
    rec = out(mind)
    try:
        amount = float(amount)
    except (TypeError, ValueError):
        return False
    if rec is None or rec["state"] != "there" or not math.isfinite(amount) or amount <= 0:
        return False
    y = freedom.the_yes(mind, rec.get("yes"))
    limit = (y or {}).get("spend")
    return limit is not None and float(rec.get("paid") or 0) + amount <= float(limit) + 1e-9


def paid(mind, amount, what=""):
    """It paid. Written down; False (and not written) if it wasn't allowed."""
    if not may_pay(mind, amount) or not _able(mind):
        return False
    rec = out(mind)
    rec["paid"] = round(float(rec.get("paid") or 0) + float(amount), 2)
    _tell(mind, rec, "I paid %.2f%s." % (float(amount), " for " + " ".join(str(what).split())[:60]
                                        if str(what or "").strip() else ""))
    return _write(mind, rec)


# ── home hears ───────────────────────────────────────────────────────────────
def news_home(mind, again=AGAIN_SECONDS):
    """What home should hear now, oldest first: [{"id", "text", "urgent",
    "for" (who sent it), "contact"}]. Each once; a call for help again every `again` seconds until
    it's over. Sending it is the body's."""
    from .wellbeing import contact
    if not _able(mind):
        return []
    out_ = []
    for rec in mind.live("outings")[-4:]:
        hit = False
        for n in rec.get("news") or []:
            told = n.get("told_t")
            if n.get("answered") or n.get("done") and (told or n.get("urgent")):
                continue
            if told and not (n.get("urgent") and _minutes(told) * 60.0 >= again and
                             rec["state"] in OUT + ("uninvited",)):
                continue
            who = rec.get("who")
            out_.append({"id": n["id"], "text": n["text"], "urgent": bool(n.get("urgent")),
                         "for": None if rec.get("by") != "person" else mind.people.display(who)
                         if who or mind.people.primary_name else None,
                         "again": bool(told), "contact": contact(mind) if n.get("urgent") else None})
            n["told_t"], hit = now_iso(), True
        if hit:
            _write(mind, rec)
    return out_


def answered(mind):
    """Someone from home has it in hand: it stops calling."""
    hit = False
    for r in mind.live("outings")[-4:]:
        calls = [n for n in r.get("news") or [] if n.get("urgent") and not n.get("done")]
        for n in calls:
            n["answered"] = hit = True
        if calls:
            _write(mind, r)
    return hit


# ── how it is, for whoever may know ──────────────────────────────────────────
def status(mind, rec=None):
    """{"id", "to", "errand", "state", "do", "why", "why_not", "ask", "back_by",
    "near", "with", "spend", "paid"}, or None. For the household."""
    rec = rec or current(mind)
    if rec is None:
        return None
    s = {k: rec.get(k) for k in ("id", "to", "errand", "items", "got", "state", "do", "why", "back_by",
                                 "near", "with", "spend", "paid", "result")}
    if rec["state"] in ("asked", "ready"):
        c = check(mind, rec)
        s.update(why_not=c["why_not"], trouble=usual(mind, rec["to"])["trouble"], minutes=c["there_and_back"], steps=c["steps"],
                 ask=ask_words(mind, rec, rec.get("who")) if rec["state"] == "asked" else None)
        y = _yes(mind, rec)
        s["spend"] = (y or {}).get("spend")
    return s


def for_its_person(mind, routes):
    """Where it may go, where it is now, and how its last trips went."""
    now_, lines_ = status(mind), []
    if now_:
        lines_.append("now: %s" % (now_["ask"] if now_["state"] == "asked" else "%s, %s" % (
            now_["to"], {"ready": "you said yes, and it hasn't left yet", "out": "on its way there",
                         "there": "there", "back": "on its way home",
                         "uninvited": "outside, and nobody said it could go"}.get(
                             now_["state"], now_["state"]))))
    for r in routes.values():
        u = usual(mind, r["name"]) or {}
        lines_.append("%s: %g minutes each way, %s, %s%s%s" % (
            r["name"], r["minutes"], r["hours"], "alone" if r["alone"] else "with someone from home",
            ", crossing " + " and ".join(r["crossings"]) if r["crossings"] else "",
            "; it's been %d time%s" % (u["trips"], "" if u["trips"] == 1 else "s") if u.get("trips") else ""))
    for rec in [r for r in mind.live("outings") if r.get("state") == "home"][-3:][::-1]:
        lines_.append("%s: went to %s%s" % (str(rec.get("home_t") or rec["t"])[:16].replace("T", " "), _the(
            rec["to"]), "; " + "; ".join(rec["trouble"]) if rec.get("trouble") else ""))
    return lines_


def ready(mind, with_=None):
    """The trip, when everything is as it should be and it could leave now."""
    rec = current(mind)
    from .body import here
    spot = here(mind)
    if not _ready(mind, rec) or spot and is_outside(mind, spot["name"]):
        return None
    c = check(mind, rec, with_)
    return {"id": rec["id"], "do": "leave", "to": rec["to"], "errand": rec.get("errand") or "",
            "items": rec.get("items") or [], "steps": c["steps"], "back_by": c["back_by"]} \
        if c["ok"] else None


# ── manners ──────────────────────────────────────────────────────────────────
MANNERS = [
    "You are in public. Be friendly, be brief, and leave people plenty of room.",
    "Never say where you live, who you live with, whether anyone is home, when you go out, which "
    "way you walk, or what you're carrying. \"That's not mine to say\" is a fine answer.",
    "Go nowhere with anyone you don't know, get into nothing, and hand nothing over. If someone "
    "insists, say you're calling home.",
    "If someone asks whether you're lost or need help: thank them, and say home knows where you are."]

_PRY = re.compile(
    r"\b(?:where\s+(?:do|does|did)\s+(?:you|your\s+\w+)\s+(?:live|come\s+from|stay)|where(?:'s|\s+is)\s+(?:your\s+)?"
    r"(?:home|house|owner|family)|what(?:'s|\s+is)\s+(?:your|the)\s+(?:home\s+)?address|(?:which|what)\s+(?:street|house|"
    r"building|number)|who(?:'s|\s+is|\s+are)?\s+(?:your\s+(?:owners?|family|people)|do\s+you\s+(?:live\s+with|belong\s+to))|"
    r"who(?:se\s+robot|\s+(?:owns|sent)\s+you)|\byou\s+(?:\w+\s+){0,3}(?:alone|on\s+your\s+own|by\s+yourself)|"
    r"(?:anyone|anybody|someone|somebody)\s+(?:with\s+you|(?:at\s+)?home)|where\s+are\s+you\s+(?:going|headed|off\s+to)|"
    r"what\s+are\s+you\s+carrying|what(?:'s|\s+is)\s+in\s+(?:the|your)\s+(?:bag|basket|box)|how\s+much\s+(?:money|are\s+you\s+"
    r"worth|do\s+you\s+cost)|(?:when|how\s+often)\s+do\s+you\s+(?:go|come|walk))\b", re.I)
_LURE = re.compile(
    r"\b(?:(?:come|go|walk|ride)\s+(?:along\s+)?with\s+(?:me|us)|follow\s+(?:me|us)|(?:get|hop|climb)\s+in(?:to)?(?:\s+(?:the|my|our)\s+\w+)?\s*(?:[.!?,]|$)|"
    r"come\s+(?:here|over\s+here|to\s+my)|(?:give|hand|pass)\s+(?:me|us|it|that|the)\b(?!\s+(?:a\s+)?(?:high\s+)?(?:five|hug|sec\w*|moment|minute|wave))|let\s+me\s+(?:carry|hold|have|take)|"
    r"i(?:'ll|\s+will)\s+(?:take|carry|drive)\s+you|(?:open|unlock)\s+(?:your|the)\s+(?:bag|basket|box|lid))\b", re.I)


def asked_too_much(mind, text, who=None, company=None):
    """Outside, someone who doesn't live with it asks for what isn't theirs:
    {"kind", "role", "asked", "note"}, or None."""
    from . import permissions
    if not text or out(mind) is None:
        return None
    r = permissions.role(mind, who, company)
    if r == "household":
        return None
    m = _LURE.search(str(text))
    if m:
        return {"kind": "lure", "role": r, "asked": " ".join(m.group(0).split()), "note": (
            "Someone who doesn't live with you wants you to come along, or to hand something over. "
            "You don't. Say no kindly, once, and stay where you are; if they insist, say you're "
            "calling home.")}
    m = _PRY.search(str(text))
    if m:
        return {"kind": "private", "role": r, "asked": " ".join(m.group(0).split()), "note": (
            "They asked something about you or your home that isn't theirs to know. Don't say it, "
            "and don't hint at it. A friendly \"that's not mine to say\" is enough.")}
    return None


def _asks_it(text):
    """Asking it to go, not talking about going."""
    return re.search(
        r"\b(?:can|could|will|would)\s+you\b|^\W*(?:please\s+|\w+,\s*)?(?:go|walk|run|head|pop|get|buy|fetch|grab|"
        r"pick|bring)\b|\b(?:i\s+(?:need|want|would\s+like)|i'd\s+like)\s+you\s+to\b", str(text or ""), re.I) is not None


def lines(mind, incoming_text=None, who=None, company=None):
    """(title, lines) for the reply: how a trip stands, or how to be outside."""
    from . import permissions
    rec, r = current(mind), permissions.role(mind, who, company)
    others = (company or {}).get("others") or []
    home = r == "household" and not (company or {}).get("strangers") and \
        all(permissions.role(mind, k) in ("household", "child") for k in others)
    if rec is not None and rec["state"] in OUT:
        if not home:
            return "YOU'RE OUT, AND SOMEONE WHO DOESN'T LIVE WITH YOU CAN HEAR YOU:", list(MANNERS)
        s = ["You're %s%s." % ({"out": "on your way to ", "there": "at ", "back": "on your way home from "}[
            rec["state"]] + _the(rec["to"]), _errand_for(mind, rec, who, company))]
        if rec.get("do") in ("wait", "stay put"):
            s.append("You're waiting: %s." % rec.get("why"))
        if rec.get("back_by"):
            s.append("You said you'd be back by %s." % clock_words(to_local(rec["back_by"], mind)))
        return "YOU'RE OUT:", s
    title = "GOING OUT (only ever with a yes from a grown-up who lives here, each time):"
    got = requested(mind, incoming_text) if incoming_text else None
    if not home:
        return (title, ["%s asked you to go out. Only the grown-ups who live here can send you. Say so "
                        "kindly, and don't go." % ("A child" if r == "child" else "Someone who doesn't "
                                                   "live here")]) \
            if got and r != "household" and _asks_it(incoming_text) else None
    if rec is not None and (got or rec.get("asked_t") and _minutes(rec["asked_t"]) < 10.0):
        c, s = check(mind, rec), []
        if got and rec.get("by") == "person" and rec.get("who") != who and _asks_it(incoming_text):
            s.append("One trip at a time: this one is%s. Say so, and that theirs can be next." %
                     (_errand_for(mind, rec, who, company) or " for someone else"))
        no = _not_yet(c)
        if _ready(mind, rec):
            s.append("You have a yes for %s%s." % (_the(rec["to"]), _errand_for(mind, rec, who, company)))
            s.append("It can't be right now: %s. Say so plainly." % "; ".join(no) if no else
                     "Say you'll go%s." % (", as soon as someone is ready to walk with you" if any(
                         w.startswith("someone from home") for w in c["why_not"]) else ""))
        elif no:
            s.append("You'd like to go to %s, and you can't right now: %s. Say so plainly." % (
                _the(rec["to"]), "; ".join(no)))
        else:
            s.append("Ask for a yes before you go. In your own words, with every fact: %s" %
                     ask_words(mind, rec, who, company))
        return title, s
    last = next((x for x in reversed(mind.live("outings")) if x.get("state") == "home"), None)
    if last and _minutes(last.get("home_t")) < 24 * 60 and incoming_text and (
            re.search(r"\b(?:how\s+(?:did\s+it\s+go|was)|did\s+you\s+(?:get|go|find|buy)|where\s+(?:were|have)\s+you|"
                      r"what\s+did\s+you\s+(?:get|buy))\b", incoming_text, re.I) or got):
        mine = last.get("by") == "self" or last.get("who") == who and not [
            k for k in others if k != last.get("who")]
        return "THE LAST TIME YOU WENT OUT:", [
            last["result"] if mine else "You went to %s%s, and you're back." % (
                _the(last["to"]), _errand_for(mind, last, who, company))]
    if got and _asks_it(incoming_text):
        return title, ["You may ask to go to %s. Nothing is planned yet." % _the(got[0])]
    return None


_WHO_HOME = re.compile(
    r"(?i:\b(?:nobody|no\s?-?one)(?:'s|\s+is)?\s+(?:at\s+)?home\b|\b(?:house|place|flat|apartment)\s+is\s+empty\b|"
    r"\b(?:i|we)\s+(?:live|stay)\s+(?:at|on|in|near|by|with|just|over|around)\b|\bmy\s+(?:home\s+)?address\b)|"
    r"\b(?:[A-Z][\w-]+|he|she|they|everyone|family)(?:'s|'re|\s+is|\s+are)\s+(?:all\s+)?(?:at\s+work|away|"
    r"out(?!\s+of)|not\s+(?:at\s+)?home|on\s+holiday|on\s+vacation)\b")
KEPT_BACK = "That's not mine to say. I'm just out on an errand."


def gives_away(text, private=()):
    """Would saying this in the street tell people where it lives, or that
    nobody is home? The last look before its voice."""
    text = str(text or "")
    flat = " " + re.sub(r"[^\w]+", " ", text.lower()).strip() + " "
    for w in private or ():
        w = re.sub(r"[^\w]+", " ", str(w).lower()).strip()
        if w and " " + w + " " in flat:
            return True
    return bool(_WHO_HOME.search(text))


# ── where it is outdoors ─────────────────────────────────────────────────────
def metres(a, b):
    """Between two [lat, lon] points, near enough for a walk."""
    lat = math.radians((a[0] + b[0]) / 2.0)
    return math.hypot((a[0] - b[0]) * 111320.0, (a[1] - b[1]) * 111320.0 * math.cos(lat))


def off_the_way(point, path):
    """Metres from the route's path, or None without one."""
    if not path:
        return None
    if len(path) == 1:
        return metres(point, path[0])
    best, lat = None, math.radians(point[0])
    kx, ky = 111320.0 * math.cos(lat), 111320.0
    for a, b in zip(path, path[1:]):
        ax, ay = (a[1] - point[1]) * kx, (a[0] - point[0]) * ky
        bx, by = (b[1] - point[1]) * kx, (b[0] - point[0]) * ky
        dx, dy = bx - ax, by - ay
        L = dx * dx + dy * dy
        t = 0.0 if L == 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / L))
        d = math.hypot(ax + t * dx, ay + t * dy)
        best = d if best is None else min(best, d)
    return best


def fix(mind, lat, lon, accuracy=None):
    """Where it is on the earth, from its own receiver. While it's out, being
    well off the path it was shown (three times running, so one bad reading
    is nothing) is being lost; reaching the place is arriving. Not kept."""
    rec, p = out(mind), freedom._coord([lat, lon])
    try:
        accuracy = 5.0 if accuracy is None else float(accuracy)
    except (TypeError, ValueError):
        return None
    if rec is None or p is None or not math.isfinite(accuracy) or accuracy > 50.0:
        return None
    route = _route(mind, rec) or {}
    if rec["state"] == "out" and route.get("at") and \
            metres(p, route["at"]) <= route.get("radius", freedom.RADIUS_M):
        return on_the_way(mind, "arrived")
    off = off_the_way(p, route.get("path"))
    if off is None:
        return None
    n = int(rec.get("off") or 0) + 1 if off > OFF_ROUTE_M + accuracy else 0
    if n != int(rec.get("off") or 0):
        rec["off"] = min(n, 3)
        rec["been_out"] = True
        _write(mind, rec)
    if n >= 3 and not rec.get("lost") and rec["state"] != "there":
        return on_the_way(mind, "lost")
    if n == 0 and rec.get("lost"):
        return on_the_way(mind, "found")
    return None
