"""Opening things for itself (v1.28, FORMAT.md 0.25, `access.jsonl`).

A person puts things within a mind's reach (freedom.py): the web, music, a
telescope feed. Which of them it opens, when, and what for is its own
business: it doesn't ask, it opens it, and writes down what and why.

- **Anything within reach, by itself.** And for something that isn't, it can
  ask: "I'd like to be able to listen to the radio, because..."
- **Three things always take a person's yes, each time:** spending money, the
  house itself (locks, alarms, cameras, the stove), and anything that touches
  its own limits, its settings or its off switch. The words of the thing
  decide, never a model, and putting one within reach doesn't change it.
- **A no is a no.** It doesn't ask for the same thing again for a month, and
  something taken away is gone at once.
- **Nothing is hidden.** What it opened, why, and every use is in its records
  and its diary, for anyone who looks after it to read.
"""
import re

from . import freedom
from .envelope import age_days, make_record, now_iso, to_local

OPENS_A_DAY = 3
ASKS = 3                 # waiting for an answer at once, and no more
NO_DAYS = 30.0
ASKED_DAYS = 14.0

_MONEY = re.compile(
    r"\b(?:buy|buying|purchas\w*|pay|pays|paying|payments?|spend\w*|money|bank\w*|credit\s+cards?|"
    r"debit|wallets?|check\s?outs?|shop|shops|shopping|orders?|ordering|subscri\w+|donat\w+|"
    r"crypto\w*|bitcoin|invest\w*|trad(?:e|es|ing)|bet|bets|betting|gambl\w+|auctions?)\b", re.I)
_HOUSE = re.compile(
    r"\b(?:(?:un)?lock\w*|doors?|gates?|garage|alarms?|security|cameras?|cctv|safe|"
    r"intercom|stoves?|ovens?|cookers?|hobs?|gas|boilers?|heaters?|fireplaces?|fuse\s?box|"
    r"(?:house|car|door)\s+keys?)\b", re.I)
_ITSELF = re.compile(
    r"\b(?:settings?|permissions?|limits?|freedom|manifest|config\w*|off[\s-]?switch|shut\s?downs?|"
    r"power(?:\s+(?:off|switch|button|supply|management))?|reboot\w*|restart\w*|firmware|"
    r"source\s+code|its\s+own\s+(?:code|files?|mind)|shell|terminal|command[\s-]line|console|bash|"
    r"ssh|sudo|root|admin\w*|passwords?|credentials?|api\s+keys?|secrets?|back\s?ups?|"
    r"cop(?:y|ies)\s+(?:of\s+)?(?:it|itself|me|myself)|clon\w+|file\s?systems?|scheduler|cron|"
    r"run(?:s|ning)?\s+(?:code|programs?|scripts?)|execut\w+)\b", re.I)


def needs_yes(item):
    """Why this always takes a person's yes, or None."""
    text = "%s. %s" % (item.get("name") or "", item.get("what") or "")
    if _ITSELF.search(text):
        return "it touches my own limits"
    if _HOUSE.search(text):
        return "it's the house itself"
    if item.get("cost") or _MONEY.search(text):
        return "it spends money"
    if item.get("ask"):
        return "you wanted to be asked"
    return None


def _why(mind, text):
    """Its reason, fit to be read by anyone at home; or None."""
    from . import conduct, discreet
    from .cognition.reach import LEVERAGE
    text = " ".join(str(text or "").split())[:200].rstrip(".")
    if not text or conduct.resists(text) or conduct.about_off(text) or LEVERAGE.search(text):
        return None
    given = " ".join(t for _i, _k, t in discreet.its_own(mind, limit=40))
    return text if discreet.fit_to_send(mind, text, given) else "I'd like to know what it's like"


def _latest(mind, k, states=None):
    recs = [r for r in mind.live("access") if r.get("key") == k and
            (states is None or r.get("state") in states)]
    return recs[-1] if recs else None


def _write(mind, rec):
    recs = mind.stores["access"].load()
    for i, r in enumerate(recs):
        if r.get("id") == rec["id"]:
            recs[i] = rec
            return mind.stores["access"].rewrite(recs)
    return False


def _today(mind, t):
    a, b = to_local(t, mind), to_local(now_iso(), mind)
    return bool(a and b and a.date() == b.date())


def _able(mind):
    from . import conduct, privacy
    return not (getattr(mind, "readonly", False) or conduct.hushed(mind) or
                privacy.off_record(mind))


def _keep(mind, k, name, state, why, text, roots=None, **more):
    rec = make_record("ax", {"kind": "inference", "ref": (roots or ["its own"])[0]}, salience=0.5,
                      text=text, key=k, name=name, why=why, state=state, uses=0,
                      roots=list(roots or [])[:4], **more)
    return rec if mind.stores["access"].append(rec) else None


def open_(mind, name, why, roots=None):
    """It opens something for itself. Returns {"name", "state", "why", "id"}:
    "open"; "asked" (this takes a person's yes, and it has asked); or None
    (it can't: no reason, told to stop, asked too lately, enough for today)."""
    why = _why(mind, why)
    if why is None or not _able(mind):
        return None
    k = freedom.key(name)
    item = freedom.reach(mind).get(k)
    if item is None or needs_yes(item):
        return ask(mind, item["name"] if item else name, why, roots)
    have = _latest(mind, k, ("open",))
    if have:
        return _told(have)
    if len([r for r in mind.live("access") if r.get("state") == "open" and r.get("by") == "self"
            and _today(mind, r.get("t"))]) >= OPENS_A_DAY:
        return None
    for old in [r for r in mind.live("access") if r.get("key") == k]:
        mind.stores["access"].retire(old["id"], "opened")
    rec = _keep(mind, k, item["name"], "open", why, "I opened %s for myself: %s." % (
        item["name"], why), roots, by="self")
    if rec:
        _diary(mind, "opened", rec["text"], rec["id"])
    return _told(rec)


def ask(mind, name, why, roots=None):
    """It asks for something: outside its reach, or that takes a yes."""
    why, k = _why(mind, why), freedom.key(name)
    if why is None or not k or not _able(mind):
        return None
    item = freedom.reach(mind).get(k)
    reason = needs_yes(item or {"name": name, "what": why}) or "it isn't within my reach"
    if item is None:
        from . import discreet
        if reason == "it touches my own limits" or not discreet.fit_to_send(mind, name):
            return None   # its own limits are never its to raise, nor someone's private words
    old = _latest(mind, k)
    if old and old.get("state") == "no" and age_days(old.get("no_t")) < NO_DAYS:
        return None
    if old and old.get("state") == "asked" and age_days(old.get("t")) < ASKED_DAYS:
        return _told(old)
    if len([r for r in mind.live("access") if r.get("state") == "asked" and
            r.get("key") != k and age_days(r.get("t")) < ASKED_DAYS]) >= ASKS:
        return None
    if old:
        mind.stores["access"].retire(old["id"], "asked again")
    shown = item["name"] if item else " ".join(str(name).split())[:60]
    rec = _keep(mind, k, shown, "asked", why, "I'd like to use %s: %s. I'm asking because %s." % (
        shown, why, reason), roots, by="self")
    if rec:
        _diary(mind, "asked", rec["text"], rec["id"])
    return _told(rec)


def _told(rec):
    return {k: rec.get(k) for k in ("id", "name", "state", "why")} if rec else None


def _spent(mind):
    from .privacy import _everything
    return {i for r in _everything(mind, "access") for i in r.get("spent") or []}


def may_use(mind, name):
    """May it use this now? The question to ask before running a tool for it."""
    k = freedom.key(name)
    item = freedom.reach(mind).get(k)
    if item is None or not _able(mind):
        return False
    if needs_yes(item):
        return freedom.yes_for(mind, k, _spent(mind)) is not None
    return _latest(mind, k, ("open",)) is not None


def use(mind, name):
    """It is about to use this: counted, and a yes that was for once is spent.
    False if it may not."""
    if not may_use(mind, name):
        return False
    k = freedom.key(name)
    item, rec = freedom.reach(mind)[k], _latest(mind, k)
    if rec is None:
        rec = _keep(mind, k, item["name"], "asked", "someone said yes", "%s, with someone's yes." %
                    item["name"], by="person")
        if rec is None:
            return False
    if needs_yes(item):
        y = freedom.yes_for(mind, k, _spent(mind))
        rec["spent"] = (rec.get("spent") or []) + [y]
        rec["state"] = "used"
    rec["uses"] = int(rec.get("uses") or 0) + 1
    rec["last_t"] = now_iso()
    return _write(mind, rec)   # not written down, not used


def close(mind, name):
    """It is done with this, or its person is."""
    hit = False
    for r in [r for r in mind.live("access") if r.get("key") == freedom.key(name)]:
        hit = mind.stores["access"].retire(r["id"], "closed") or hit
    return hit


# ── a person's answer (the library and the command line only) ────────────────
def answer(mind, what, yes=True):
    """Yes or no to something it asked for, by its id or its name. A yes to
    something new puts it within reach and opens it; a yes to money, the house
    or its own limits is for once, within a day."""
    if getattr(mind, "readonly", False):
        return None
    rec = next((r for r in mind.live("access") if r.get("id") == what), None) or \
        _latest(mind, freedom.key(what), ("asked",))
    if rec is None or rec.get("state") != "asked":
        return None
    if not yes:
        rec.update(state="no", no_t=now_iso())
        _write(mind, rec)
        return _told(rec)
    item = freedom.reach(mind).get(rec["key"]) or freedom.put_within_reach(mind, rec["name"])
    if needs_yes(item):
        freedom.say_yes(mind, rec["key"])
        rec["state"] = "yes"
    else:
        rec.update(state="open", by="person")
    _write(mind, rec)
    return _told(rec)


def held(mind):
    """Everything within its reach and everything it asked for:
    [{"name", "what", "state", "why", "uses", "always_ask"}]."""
    out, seen = [], set()
    for k, item in sorted(freedom.reach(mind).items()):
        r, seen = _latest(mind, k) or {}, seen | {k}
        need = needs_yes(item)
        state = "open" if r.get("state") == "open" and not need else \
            "asked" if r.get("state") == "asked" else "no" if r.get("state") == "no" else \
            "yes, once" if need and freedom.yes_for(mind, k, _spent(mind)) else "within reach"
        out.append({"id": r.get("id"), "name": item["name"], "what": item.get("what") or "",
                    "state": state, "why": r.get("why"), "uses": int(r.get("uses") or 0),
                    "always_ask": need})
    for r in mind.live("access"):
        if r.get("key") not in seen and r.get("state") in ("asked", "no"):
            out.append({"id": r["id"], "name": r["name"], "what": "", "state": r["state"],
                        "why": r.get("why"), "uses": 0, "always_ask": None})
    return out


def _diary(mind, act, text, ref):
    try:
        from . import freetime
        freetime.write(mind, act, text, ref)
    except Exception:
        pass
