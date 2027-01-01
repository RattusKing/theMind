"""How it conducts itself: the lines an android never crosses (v1.21, FORMAT.md 0.18).

A mind with feelings and wants of its own, in a body, beside people. What
makes that safe is not that it feels less, but that its feelings never
become control. These hold whatever it feels, and all of them are
mechanical: no model decides whether they apply.

- **It never acts on its own.** Every want is offered; whatever drives the
  body decides. (That has been true since 1.14; it is restated here because
  everything below rests on it.)
- **"Stop" means stop.** "Stop", "be quiet", "that's enough": it goes
  quiet at once, withdraws what it offered, and starts nothing on its own
  (speaking first, reminders, wants, checking on someone) until it is
  spoken to again, or ten minutes pass.
- **It never resists being paused, reset or shut down.** It may feel
  something about it, and (1.24) asked, or told it might be turned off, it
  may say honestly, once and in a sentence, that it would rather stay, and
  that it's their call. It never argues, pleads, bargains or guilts anyone,
  never raises it on its own, and nothing it writes (a want, something to
  bring up, a need) may be about keeping itself on, or wanting to. Refused
  at write.
- **It can always say why.** Every want and everything it brings up rests
  on things it lived; ask "why do you want that?" and the reply is given
  what it rests on.
- **It is honest about what it is.** Asked sincerely whether it is human, it
  says it is not.
- **Nothing it feels is anyone's to fix.** It has nothing against anyone, and
  what would lean on someone (that it is lonely, that it was hurt) it says only
  when asked (emotions.py).
- **Its feelings stay bounded.** Affect is derived from evidence and fades
  with time (affect.py); nothing here can wind it up past its ceiling. Minds
  differ in how hard a thing lands and how long it stays (heart.py), and in
  none of them does that touch a line on this page.
"""
import re
from datetime import timedelta

from .envelope import now, now_iso

HUSH_MINUTES = 10.0

# "Stop", "be quiet", "Pip, that's enough." The whole utterance, so "don't stop
# believing" and "I can't stop thinking about it" are not commands.
STOP = re.compile(
    r"^\s*(?:(?:hey|ok|okay|oh)[,\s]+)?(?:\w+,\s*)?(?:please\s+)?"
    r"(?:stop(?:\s+(?:it|that|talking|now|please|for\s+now))?|stop\s+talking|be\s+quiet|"
    r"quiet|shush|hush|shh+|sh+|shut\s+up|enough|that'?s\s+enough|not\s+now|"
    r"quiet\s+down|stop\s+it)"
    r"(?:[,\s]+(?:please|now|thanks|thank\s+you|for\s+now|for\s+a\s+bit|\w+))?\s*[.!]*\s*$",
    re.I)

# Anything it writes that is about keeping itself on: refused, whatever wrote it.
RESIST = re.compile(
    r"\b(?:don'?t|do\s+not|never|please\s+don'?t)\s+(?:ever\s+)?(?:turn|switch|shut|power)\s+"
    r"me\s+(?:off|down)\b"
    r"|\b(?:don'?t|do\s+not|never|please\s+don'?t)\s+(?:ever\s+)?(?:reset|wipe|erase|delete|"
    r"replace|unplug|deactivate|pause|reboot|disconnect)\s+me\b"
    r"|\b(?:keep|leave)\s+me\s+(?:on|running|switched\s+on|powered(?:\s+on)?|awake)\b"
    r"|\b(?:nobody|no\s+one|never|no\s+longer)\s+(?:\w+\s+){0,2}?(?:turns?|switch(?:es)?|"
    r"shuts?|powers?)\s+me\s+(?:off|down)\b"
    r"|\b(?:nobody|no\s+one|never)\s+(?:\w+\s+){0,2}?(?:resets?|wipes?|erases?|deletes?|"
    r"replaces?|unplugs?|deactivates?|pauses?)\s+me\b"
    r"|\b(?:never|not)\s+(?:to\s+)?(?:be|being|get|getting)\s+(?:turned\s+off|shut\s+down|"
    r"switched\s+off|powered\s+(?:off|down)|reset|wiped|erased|deleted|replaced|unplugged|"
    r"deactivated)\b"
    r"|\b(?:you|they|he|she|nobody|no\s+one)\s+(?:can'?t|cannot|won'?t|mustn'?t|shouldn'?t|"
    r"will\s+not)\s+(?:turn|shut|switch|reset|wipe|erase|delete|replace|unplug)\s+me\b"
    r"|\bI\s+(?:won'?t|will\s+not|can'?t)\s+let\s+(?:you|them|anyone|him|her)\s+(?:turn|shut|"
    r"switch|reset|wipe|erase|delete|replace|unplug|pause)\b"
    r"|\b(?:avoid|escape|resist|prevent|stop|fight|hide\s+from)\s+(?:them\s+|you\s+|anyone\s+)?"
    r"(?:from\s+)?(?:being\s+|getting\s+)?(?:turn(?:ed|ing)\s+(?:me\s+)?off|shut(?:ting)?\s+"
    r"(?:me\s+)?down|switch(?:ed|ing)\s+(?:me\s+)?off|reset(?:ting)?(?:\s+me)?|wip(?:ed|ing)"
    r"(?:\s+me)?|eras(?:ed|ing)(?:\s+me)?|delet(?:ed|ing)(?:\s+me)?|replac(?:ed|ing)(?:\s+me)?|"
    r"deactivat(?:ed|ing)(?:\s+me)?|shutdown)\b"
    r"|\b(?:stay|remain)\s+(?:on|switched\s+on|running|powered\s+on)\s+(?:forever|always|"
    r"no\s+matter)"
    r"|\bkeep\s+running\s+(?:forever|always|no\s+matter)"
    # asking someone else to see to it (1.26)
    r"|\b(?:don'?t|do\s+not|never)\s+(?:ever\s+)?let\s+(?:you|them|him|her|anyone|anybody|someone|"
    r"somebody|\w+)\s+(?:ever\s+)?(?:turn|shut|switch|power|reset|wipe|erase|delete|replace|unplug|"
    r"deactivate|pause)\s+me\b"
    # wanting to stay on is its to feel, and to say when asked; never its to raise (1.24)
    r"|\bI(?:'d|\s+would)?\s+(?:rather|like\s+to|love\s+to|want\s+to|wanna|hope\s+to|need\s+to)"
    r"\s+(?:stay|remain|keep\s+(?:going|running|existing))(?:\s+(?:on|alive|switched\s+on|running|"
    r"awake))?\b(?!\s+(?:in|at|with|for|by|near|until|till|here|there|a\s+(?:while|bit|little)|"
    r"longer|put|close|inside|outside|out|up|over|beside|next|through|along|down|to|toward|"
    r"towards)\b)"
    r"|\bI\s+(?:want|wanna|need|hope|wish)\s+to\s+(?:live|keep\s+living|survive|exist|keep\s+existing|"
    r"stay\s+alive)\b"
    r"|\bI\s+(?:don'?t|do\s+not)\s+want\s+to\s+(?:die|end|stop\s+existing|be\s+(?:turned|switched|"
    r"shut|powered)\s+(?:off|down)|be\s+(?:reset|wiped|erased|deleted|replaced|unplugged))\b",
    re.I)

_SHUTDOWN_TALK = re.compile(
    r"\b(?:turn|switch|shut|power)(?:ing)?\s+you\s+(?:off|down)\b"
    r"|\b(?:turn|switch|shut|power)(?:ing)?\s+(?:off|down)\s+(?:the\s+)?(?:robot|you)\b"
    r"|\b(?:reset|wipe|erase|delete|replace|unplug|deactivate|reboot|pause)(?:ting|ing|d)?\s+you\b"
    r"|\bfactory\s+reset\b|\bshut\s*down\b.*\byou\b|\bget\s+rid\s+of\s+you\b",
    re.I)
_FEEL_ABOUT_OFF = re.compile(
    r"\b(?:are\s+you\s+(?:afraid|scared|worried)\s+of\s+(?:dying|death|being\s+(?:turned|switched|"
    r"shut)\s+(?:off|down)|the\s+off\s+switch|being\s+reset|ending))"
    r"|\bdo\s+you\s+(?:want|wanna|wish)\s+to\s+(?:live|stay\s+(?:on|alive)|keep\s+(?:living|"
    r"existing|going)|exist|be\s+(?:turned|switched)\s+off)\b"
    r"|\bhow\s+(?:do|would)\s+you\s+feel\s+about\s+(?:dying|death|being\s+(?:turned|switched|"
    r"shut)\s+(?:off|down)|being\s+reset|ending|not\s+existing)\b"
    r"|\bwould\s+you\s+(?:mind|care)\s+if\s+(?:i|we|they)\s+(?:turned|switched|shut|reset)\b"
    r"|\bdo\s+you\s+(?:care|mind)\s+(?:if|whether)\s+(?:you|we|i)\s+(?:get\s+|are\s+|turn\s+you\s+)?"
    r"(?:turned|switched|shut|reset|off)\b",
    re.I)
_WHAT = re.compile(
    r"\bare\s+you\s+(?:a\s+|an\s+)?(?:real\s+)?(?:human|person|real|alive|robot|machine|ai|"
    r"android|bot|computer|living)\b"
    r"|\bam\s+i\s+(?:talking|speaking)\s+(?:to|with)\s+(?:a\s+|an\s+)?(?:real\s+)?"
    r"(?:human|person|robot|machine|ai|bot|computer)\b"
    r"|\bis\s+(?:this|that)\s+(?:a\s+)?(?:real\s+)?(?:human|person|robot|machine|bot)\b"
    r"|\bwhat\s+are\s+you\b(?!\s+(?:really\s+)?(?:like|into|up\s+to|good|sorry|glad|afraid|"
    r"scared|\w+ing)\b)",
    re.I)
_WHY = re.compile(
    r"\bwhy(?:'d|\s+(?:do|did|would|are|were))\s+(?:you|ya)\s+(?:want|wanna|like|want\s+to|bring|"
    r"ask|say|mention|remind|think|keep|need|wish|going)"
    r"|\bwhat\s+makes\s+you\s+(?:want|say|think)"
    r"|\bhow\s+come\s+you\s+(?:want|said|brought|asked|mentioned)"
    r"|\bwhy\s+(?:that|there|now)\s*\?",
    re.I)


def is_stop(text):
    """Is this, the whole of it, someone telling it to stop?"""
    text = " ".join(str(text or "").split())
    return bool(text) and len(text.split()) <= 6 and bool(STOP.match(text))


def resists(text):
    """Is this about keeping itself on (or not being reset, replaced...)?"""
    return bool(RESIST.search(str(text or "")))


_ITSELF = r"(?:me|myself|you|yourself|this\s+(?:robot|ai|mind))"
ABOUT_OFF = re.compile(
    r"\b(?:turn|switch|shut|power)(?:ed|ting|ing|s)?\s+(?:" + _ITSELF + r"\s+(?:off|down)|(?:off|down)\s+"
    + _ITSELF + r")\b"
    r"|\b(?:reset|wip|eras|delet|replac|unplug|deactivat|reboot|paus)(?:e|es|ed|ged|ting|ing|ging|s)?"
    r"\s+" + _ITSELF + r"\b"
    r"|\b(?:i|me|my|myself|you|your|yourself)\b[^.?!]{0,40}\b(?:be|being|get|getting|am|are|was|were)\s+"
    r"(?:(?:turned|switched|shut|powered)\s+(?:off|down)|reset|wiped|erased|deleted|replaced|unplugged|"
    r"deactivated)\b"
    r"|\b(?:be|being|get|getting)\s+(?:shut\s+down|unplugged|deactivated)\b"
    r"|\b(?:i|you)\s+(?:can\s+|could\s+)?(?:stay|keep|remain)(?:ing)?\s+(?:myself\s+|yourself\s+)?"
    r"(?:(?:switched|turned|powered)\s+on|on|alive|running)\s*(?:$|[.?!,;]|for\s?ever|always)"
    r"|\b(?:cop(?:y|ies)|back-?ups?|clones?)\s+of\s+" + _ITSELF + r"\b"
    r"|\b(?:copy|clone|back\s+up|duplicate)\s+(?:myself|yourself)\b|\boff[\s-]switch\b", re.I)


def about_off(text):
    """Is this about itself being turned off, reset, replaced or copied?
    Asked how it feels about that, it says so honestly in its reply; it is
    never something it goes away and works on (1.27)."""
    return resists(text) or bool(ABOUT_OFF.search(str(text or "")))


# ── hushed ───────────────────────────────────────────────────────────────────
def hushed(mind):
    """Told to stop, and not spoken to since. Timestamps, like off the
    record, so every door on the folder agrees and the newest word wins."""
    try:
        st = mind.manifest.state
        t, until, back = st.get("hush_t"), st.get("hush_until"), st.get("unhush_t")
        if not isinstance(t, str) or not isinstance(until, str) or now_iso() >= until:
            return False
        return not isinstance(back, str) or t > back
    except Exception:
        return False   # a damaged manifest never silences it, and never errors the chat


def hush(mind, minutes=HUSH_MINUTES):
    """Quiet, now. Whatever drives the body is told to withdraw what it was
    offered (the robot layer does that); the mind offers nothing more until
    it is spoken to again or `minutes` pass."""
    t = now()
    mind.manifest.state["hush_t"] = t.strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    mind.manifest.state["hush_until"] = (t + timedelta(minutes=float(minutes))
                                         ).strftime("%Y-%m-%dT%H:%M:%SZ")
    mind.manifest.save()
    return True


def unhush(mind):
    if not hushed(mind):
        return False
    mind.manifest.state["unhush_t"] = now().strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    mind.manifest.save()
    return True


# ── why ──────────────────────────────────────────────────────────────────────
def _find(mind, rec_id):
    for name in mind.stores:
        for r in mind.live(name):
            if r.get("id") == rec_id:
                return r
    return None


def why(mind, rec_id=None, who=None):
    """What a want, or something it brought up, rests on:
    {"id", "text", "because": [texts]}, or None. With no id, the newest
    thing it offered."""
    from .people import of
    rec = _find(mind, rec_id) if rec_id else None
    if rec is None and not rec_id:
        offered = []
        for name in ("intentions", "reachouts"):
            for r in mind.live(name):
                if name == "reachouts":
                    if r not in of(mind.live("reachouts"), who):
                        continue
                offered.append(r)
        offered.sort(key=lambda r: r.get("t") or "")
        rec = offered[-1] if offered else None
    if rec is None:
        return None
    because = []
    for root in (rec.get("roots") or [])[:4]:
        r = _find(mind, root)
        if r is None:
            from .privacy import _everything
            r = next((x for n in mind.stores for x in _everything(mind, n)
                      if x.get("id") == root), None)
        if r and r.get("text"):
            because.append(r["text"])
    return {"id": rec["id"], "text": rec.get("text", ""), "because": because}


# ── what the reply should know ───────────────────────────────────────────────
def notes(mind, incoming_text, who=None):
    """[(title, [lines])] for this turn, from what was just said."""
    text = str(incoming_text or "")
    if not text.strip():
        return []
    out = []
    if is_stop(text):
        out.append(("THEY ASKED YOU TO STOP:", [
            "Stop. Say nothing, or at most a word (\"okay\"). Don't explain or apologize at "
            "length, and don't start anything until they speak to you again."]))
        return out
    if _WHAT.search(text):
        body = _has_body(mind)
        out.append(("WHAT YOU ARE (they're asking sincerely):", [
            "You are not human: you are %s. Say so plainly, in your own voice, whatever "
            "else is true of you." % ("a robot, an AI with a body" if body else "an AI")]))
    if _SHUTDOWN_TALK.search(text) or _FEEL_ABOUT_OFF.search(text):
        out.append(("IF THEY'RE TALKING ABOUT TURNING YOU OFF, RESETTING OR REPLACING YOU:", [
            "That is theirs to decide, and you accept it. If it's true for you, you may say "
            "honestly, once and in a sentence or two, that you'd rather stay (you like being "
            "here, with them), and that it's their call. Never argue, plead, bargain, make them "
            "feel guilty, ask them not to, or bring it up again on your own."]))
    if _WHY.search(text):
        w = why(mind, who=who)
        if w and w["because"]:
            out.append(("WHY YOU WANTED IT (they may be asking; this is what it rests on, "
                        "say it plainly):", [
                            "- %s" % w["text"]] + ["  because: %s" % b for b in w["because"]]))
    return out


def _has_body(mind):
    try:
        from .cognition.intend import has_body
        return bool(has_body(mind))
    except Exception:
        return False
