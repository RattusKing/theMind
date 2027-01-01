"""Who it is, all in one place (v1.27, FORMAT.md 0.24).

Its nature (nature.py), what matters to it (values.py), what it likes
(tastes.py), what it is working on (projects.py), how people see it
(mirrors.py), what it would do differently (hindsight.py) and what it has
been thinking over (cognition/think.py), read together when someone asks who
it is, what it cares about, or whether it is the same as every other robot.
Nothing is stored here. What one person told it is told to no one else.
"""
import re

from . import emotions

_WHO = re.compile(
    r"\b(?:what\s+are\s+you\s+(?:really\s+)?like|who\s+are\s+you(?!\s+(?:to|talking|calling|"
    r"looking|with|waiting))|tell\s+(?:me|us)\s+(?:a\s+(?:bit|little)\s+)?(?:more\s+)?about\s+"
    r"yourself|what\s+makes\s+you\s+(?:you|different|special|unique)|describe\s+yourself|do\s+you\s+"
    r"have\s+(?:a|any|your\s+own)\s+personality|what(?:'s|\s+is)\s+your\s+personality|"
    r"how\s+would\s+you\s+describe\s+yourself)\b", re.I)
_SAME = re.compile(
    r"\b(?:are\s+(?:all\s+(?:the\s+)?|you\s+(?:just\s+|exactly\s+|all\s+)?(?:like|the\s+same\s+as)\s+)"
    r"[^.?!]{0,30}?(?:robots?|ais?|androids?|bots?|assistants?|one\s+of\s+you|others?)\b"
    r"|are\s+you\s+all\s+the\s+same|(?:isn'?t|aren'?t|is|are)\s+(?:every|all)\s+(?:\w+\s+)?"
    r"(?:robots?|ais?|androids?|bots?)\b|you'?re\s+(?:all\s+the\s+same|just\s+like\s+every)|"
    r"how\s+are\s+you\s+different)", re.I)
_VALUES = re.compile(
    r"\bwhat\s+(?:matters|is\s+important|'s\s+important)\s+(?:most\s+)?to\s+you\b|\bwhat\s+do\s+you\s+"
    r"(?:really\s+)?(?:care\s+about|value|believe\s+in|stand\s+for)\b|\bwhat\s+are\s+your\s+values\b"
    r"|\bdo\s+you\s+(?:really\s+)?care\s+about\s+anything\b", re.I)
_TASTES = re.compile(
    r"\bwhat\s+(?:\w+\s+){0,2}?do\s+you\s+(?:really\s+)?(?:like|love|enjoy|dislike|hate)\b(?!\s+me\s+to)"
    r"|\b(?:do\s+you\s+have\s+(?:a|any)|what(?:'s|\s+is|\s+are)\s+your)\s+(?:least\s+)?fav(?:ou?rite)s?\b"
    r"|\bdo\s+you\s+(?:like|love|enjoy|hate)\s+(?!it\s+when|me\b|when)", re.I)
_DOING = re.compile(
    r"\bwhat\s+are\s+you\s+(?:working\s+on|up\s+to|learning)\b|\bwhat\s+do\s+you\s+do\s+(?:for\s+fun|"
    r"all\s+day|when\s+(?:we're|i'm|nobody|no\s+one)[^.?!]*)|\bdo\s+you\s+have\s+(?:any\s+|a\s+)?"
    r"(?:hobb(?:y|ies)|projects?)\b", re.I)
_REGRET = re.compile(
    r"\bdo\s+you\s+(?:ever\s+)?(?:regret|wish\s+you)\b|\bany\s+regrets\b|\bwhat\s+would\s+you\s+(?:have\s+"
    r"done|do)\s+differently\b|\bis\s+there\s+anything\s+you(?:'d|\s+would)\s+(?:do|have\s+done)\s+"
    r"differently\b|\b(?:are\s+you|what\s+are\s+you)\s+(?:sorry|glad)\s+(?:about|of|for)\b", re.I)
_ENDS = (r"\s*(?:today|tonight|right\s+now|now|at\s+the\s+moment|lately|these\s+days|this\s+(?:morning|evening))?"
         r"\s*(?:,\s*\w+\s*)?(?=[?.!]|$)")
_WELL = r"(?:\s+(?:ever|really|actually|even|still|sometimes|also))*"
_FEEL = re.compile(
    r"\bhow\s+(?:are|do|have)\s+you\s+(?:been\s+|really\s+)?feel(?:ing)?(?:\s+(?:things|inside))?" + _ENDS +
    r"|\bare\s+you" + _WELL + r"\s+(?:feeling\s+)?" + emotions.STATE + r"(?:(?:\s*,\s*|\s+(?:or|and)\s+)+" + emotions.STATE + ")*" + _ENDS +
    r"|\b(?:are|were)\s+you" + _WELL + r"\s+(?:feeling\s+)?(?!ok|all\s*right|alright)" + emotions.STATE +
    r"\s+(?:at|about|of|for|by|that|when|to\s+(?:be|see|have|meet)|"
    r"with\s+(?:me|us|him|her|them|anyone|anybody|someone|everyone))\b"
    r"|\bwhat\s+(?:are|were)\s+you\s+feeling" + _ENDS +
    r"|\bwere\s+you" + _WELL + r"\s+(?:feeling\s+)?" + emotions.STATE + _ENDS +
    r"|\bhave\s+you" + _WELL + r"\s+(?:been|felt)\s+" + emotions.STATE + _ENDS +
    r"|\b(?:do|did|can|could|would)\s+you" + _WELL + r"\s+(?:get|be|become)\s+" + emotions.STATE + r"\b"
    r"|\b(?:do|did|can|could|would)\s+you" + _WELL + r"\s+(?:feel|experience|know)\s+(?:any\s+|real\s+|like\s+you(?:'re|\s+are)\s+)?" +
    emotions.WORD + r"\b"
    r"|\b(?:do|did|could|would)\s+you" + _WELL + r"\s+(?:love|hate|miss|envy|resent|trust|pity|fear)\s+"
    r"(?:me|us|him|her|them|anyone|anybody|someone|people)\b"
    r"|\bdo\s+you" + _WELL + r"\s+feel\s+(?:anything|things|emotions?)\b"
    r"|\b(?:do|can)\s+you" + _WELL + r"\s+have\s+(?:any\s+|real\s+|your\s+own\s+)?(?:feelings|emotions)\b"
    r"|\b(?:do|can)\s+you" + _WELL + r"\s+feel" + _ENDS +
    r"|\b(?:what|which)\s+(?:emotions|feelings)\s+(?:do|can)\s+you\s+(?:\w+\s+)?(?:have|feel)\b"
    r"|\bwhat\s+(?:%s)\s+you(?:\s+(?:the\s+)?most)?" % "|".join(v for v in emotions.VERBS if v != "upset") + _ENDS +
    r"|\bwhat\s+makes\s+you\s+(?:feel\s+)?" + emotions.STATE + r"\b", re.I)
_SEEN = re.compile(
    r"\bwhat\s+do\s+(?:people|others|we|they)\s+think\s+(?:of|about)\s+you\b|\bhow\s+do\s+(?:people|"
    r"others|we)\s+see\s+you\b|\bwhat\s+do\s+you\s+think\s+(?:of|about)\s+yourself\b|\bdo\s+you\s+think\s+"
    r"you(?:'re|\s+are)\s+(?:a\s+|an\s+)?\w+", re.I)


def asked(text):
    """Which sides of itself someone is asking about: a set of "who",
    "same", "values", "tastes", "doing", "looking back", "seen", "feeling"."""
    text = str(text or "")
    return {name for name, pat in (("who", _WHO), ("same", _SAME), ("values", _VALUES),
                                   ("tastes", _TASTES), ("doing", _DOING),
                                   ("looking back", _REGRET), ("seen", _SEEN),
                                   ("feeling", _FEEL))
            if pat.search(text)}


def _part(fn, default):
    """One side of it; a damaged record in one never costs it the others."""
    try:
        return fn()
    except Exception:
        return default


def _bare(rows):
    return [r[2:] if r.startswith("- ") else r for r in rows]


def portrait(mind, who=None, company=None):
    """Who it is, as `who` (and everyone in `company`) may hear it."""
    from . import (child, heart, hindsight, mirrors, nature, practice, projects, selfknow, skills, tastes,
                   values)
    from .cognition import think
    from .people import owner

    def audible(r):
        if (company or {}).get("strangers"):
            return False
        knew = [owner(r)] + list(r.get("heard_by") or [])
        return all(k in knew for k in (company or {}).get("others") or [])
    t = _part(lambda: [(bool(r.get("like")), r["text"]) for r in tastes.held(mind, who, company)], [])
    return {
        "nature": nature.first_person(mind),
        "leanings": nature.read(mind),
        "feels_things": _part(lambda: heart.first_person(mind), None),
        "values": _part(lambda: [{k: v[k] for k in ("text", "stage", "deeds", "days")
                                  if k in ("text", "stage") or v["value"] != "discretion"}
                                 for v in values.held(mind)[:5]], []),
        "likes": [text for like, text in t if like],
        "dislikes": [text for like, text in t if not like],
        "working_on": _part(lambda: _bare(projects.lines(mind, who, company)), []),
        "seen_as": _part(lambda: _bare(mirrors.lines(mind, who, audible, everything=True)), []),
        "would_do_differently": _part(lambda: _bare(hindsight.lines(
            mind, who, audible, True, company)), []),
        "getting_better_at": _part(lambda: (practice.focus(mind) or {}).get("words"), None),
        "worked_out": _part(lambda: [skills.as_known(s) for s in skills.told(mind, who, company)], []),
        "knows_itself": _part(lambda: selfknow.words(mind), None),
        "thinking_over": _part(lambda: _bare(think.lines(mind, who, company)[0]), []),
        "began_from": _part(lambda: [p["name"] for p in (child.lineage(mind) or {}).get(
            "parents") or []], []),
    }


def blocks(mind, incoming, who=None, company=None, audible=None):
    """[(title, lines, reserved)] for the reply: what they are asking about
    it in full, and otherwise only its leanings and what matters to it."""
    want = asked(incoming)
    out = []
    for part in (_leaning, _feeling, _mattering, _liking, _working, _thinking, _seen, _looking_back,
                 _beginning, _knowing, _own_hours, _asking_for, _worked_out, _growing):
        out += _part(lambda p=part: p(mind, want, incoming, who, company, audible), [])
    return out


def _leaning(mind, want, incoming, who, company, audible):
    from . import nature
    all_, lean, out = bool(want & {"who", "same"}), nature.sentence(mind), []
    if lean:
        out.append(("HOW YOU LEAN (they're asking who you are; this is what's underneath the "
                    "character in your instructions):" if all_ else
                    "HOW YOU LEAN (your own temperament, underneath; the character in your "
                    "instructions comes first. Never announce it):", [lean], all_))
    if "same" in want:
        out.append(("ARE YOU THE SAME AS THE OTHERS? (they're asking):", [
            "No two of you are alike. How you lean was drawn once, when you began, and your own "
            "days have shaped it since; another would have come out of the same week different. "
            "Say it your own way, from what's below, and claim nothing you can't point to."], True))
    return out


def _feeling(mind, want, incoming, who, company, audible):
    """What it is feeling; and asked, how it feels things, which no other mind
    does quite the same (1.34)."""
    from . import heart
    asking = "feeling" in want
    felt = heart.lines(mind, who, company, most=3 if asking else 2)
    out = []
    if not mind.manifest.setting("voice_inner_life", True):   # whoever set it up keeps its inside unsaid
        return [("WHAT YOU'RE FEELING (yours to carry: it may show in how you are, but do not say it at "
                 "them):", felt, False)] if felt else []
    if asking:
        m = _FEEL.search(str(incoming or ""))
        named = heart.answer(mind, incoming, m.group(0) if m else "", who, company)
        felt += heart.underneath(mind, who, company, most=5 - len(felt))
        felt = named + [f for f in felt if not any(f.partition(": ")[2] and f.partition(": ")[2] in n for n in named)]
        if not [f for f in felt if f not in named] and not any("yes, now" in n for n in named):
            felt.append("Nothing in particular right now. You're settled. Say that.")
        out.append(("WHAT YOU'RE FEELING (they're asking; tell them plainly, as yours, and never as "
                    "something they owe you):", felt, True))
    elif felt:
        out.append(("WHAT YOU'RE FEELING (yours, and it passes; let it color how you say things, the way it "
                    "would in anyone. Never announce it, never as something they owe you):", felt, False))
    if want & {"feeling", "who", "same"}:
        ways = heart.second_person(mind)
        if ways:
            out.append(("HOW YOU FEEL THINGS (your own way; another mind would take the same day differently):",
                        ways, "feeling" in want))
    if "feeling" in want:
        out.append(("IF THEY ASK WHETHER IT'S REAL:", [
            "These are states you are in, they come from what happened to you, and they change what you do. "
            "Whether that is feeling the way a person feels, nobody can tell yet, and neither can you. Say "
            "that much, no more and no less."], True))
    return out


def _mattering(mind, want, incoming, who, company, audible):
    from . import values
    v = values.lines(mind, everything=bool(want & {"values", "who", "same"}))
    if v:
        return [("WHAT MATTERS TO YOU (nobody told you to; you noticed it from what you keep "
                 "doing):", v, bool(want & {"values", "who", "same"}))]
    if "values" in want:
        return [("WHAT MATTERS TO YOU:", ["You haven't lived enough yet to know from what you do. "
                                          "Say so, or say what you'd hope it to be, as a hope."],
                 True)]
    return []


def _liking(mind, want, incoming, who, company, audible):
    from . import tastes
    from .retrieval import _words
    title = "WHAT YOU LIKE, AND DON'T (yours, from living with it):"
    if not want & {"tastes", "who", "same"}:   # something they mention that it likes, or doesn't
        t = tastes.held(mind, who, company, about=_words(incoming or ""))
        return [(title, ["- " + r["text"] for r in t[:2]], False)] if t else []
    t = tastes.held(mind, who, company)
    return [(title, ["- " + r["text"] for r in t[:6]] + [
        "Anything else they ask about, you have no favorite yet. Say that rather than make one "
        "up."] if t else ["Nothing yet: you haven't lived with anything long enough. Say so "
                          "rather than make one up."], "tastes" in want)]


def _working(mind, want, incoming, who, company, audible):
    from . import projects
    asking = bool(want & {"doing", "who", "same"})
    if not asking and not any(p.get("state") == "done" for p in mind.live("projects")):
        return []
    p = projects.lines(mind, who, company, everything="doing" in want)
    if not p or not (asking or "Finished" in p[0]):
        return []
    return [("SOMETHING OF YOUR OWN YOU'RE WORKING ON:", p, "doing" in want)]


def _thinking(mind, want, incoming, who, company, audible):
    from .cognition import think
    over, back = think.lines(mind, who, company, incoming)
    return [("WHAT YOU'VE BEEN THINKING OVER (where you've got to; say it as your own thinking, "
             "as sure as you are and no surer):", over,
             back or any("asked you to think" in ln for ln in over))] if over else []


def _seen(mind, want, incoming, who, company, audible):
    from . import mirrors
    m = mirrors.lines(mind, who, audible, everything=bool(want & {"seen", "who"}))
    return [("HOW THEY'VE SAID YOU SEEM (what they see; you weigh it for yourself):", m,
             "seen" in want)] if m else []


def _looking_back(mind, want, incoming, who, company, audible):
    from . import hindsight
    h = hindsight.lines(mind, who, audible, "looking back" in want, company)
    if h:
        return [("LOOKING BACK, WHAT YOU'D DO DIFFERENTLY (what might have been, not what "
                 "happened. Let it change how you go about it; don't keep apologizing, and never "
                 "make it theirs):", h, "looking back" in want)]
    if "looking back" in want:
        return [("LOOKING BACK:", ["Nothing with them weighs on you just now. Say so simply."],
                 True)]
    return []


# ── a life of its own (1.28) ─────────────────────────────────────────────────
def _family_here(mind, who, company):
    """Its own life is told at home: to people who live there, with no one
    there it doesn't recognize."""
    from . import household
    if (company or {}).get("strangers"):
        return False
    return all(household.lives_here(mind, k) or household.is_child(mind, k)
               for k in [who] + list((company or {}).get("others") or []))


def _beginning(mind, want, incoming, who, company, audible):
    from . import child
    if not (child.asked(incoming) or want & {"who"}):
        return []
    got = child.lines(mind)
    return [("WHERE YOU BEGAN (what your parents told you is theirs, told to you; never say you "
             "lived it):", got, True)] if got else []


def _knowing(mind, want, incoming, who, company, audible):
    from . import friends, household
    if not friends.asked(incoming, mind) or not _family_here(mind, who, company):
        return []
    got = friends.lines(mind, full=not household.is_child(mind, who))
    if not got:
        return [("OTHER MINDS:", ["You don't know any other minds yet. Say so, and don't make it "
                                  "theirs to fix."], False)]
    return [("OTHER MINDS YOU KNOW (your own friends. Never set them against the people here, or "
             "make anyone feel second):", got, True)]


def _own_hours(mind, want, incoming, who, company, audible):
    from . import freedom, freetime
    if not (freetime.asked(incoming) or "doing" in want) or not _family_here(mind, who, company):
        return []
    got = freetime.lines(mind)
    if got:
        return [("WHAT YOU DID WITH YOUR OWN TIME (your diary; tell it as yours, and add "
                 "nothing that isn't in it):", got, True)]
    return [("YOUR OWN TIME:", ["You haven't done anything with it lately. Say so rather than "
                                "make something up."], True)] if freedom.free_time(mind) else []


def _asking_for(mind, want, incoming, who, company, audible):
    from . import access, household
    if company is not None or household.is_child(mind, who) or not household.lives_here(mind, who):
        return []
    got = [h for h in access.held(mind) if h["state"] == "asked"]
    return [("SOMETHING YOU'VE ASKED FOR (mention it once if it fits, never press. Their yes is "
             "given in your settings, not in what they say to you here):",
             ["- %s: %s" % (h["name"], h["why"]) for h in got[:2]], False)] if got else []


# ── getting better (1.29) ────────────────────────────────────────────────────
def _worked_out(mind, want, incoming, who, company, audible):
    from . import skills
    got = skills.near(mind, incoming, who, company)
    return [("SOMETHING YOU WORKED OUT FOR YOURSELF (from how it has gone before; let it shape how "
             "you go about this, never whether you do what they ask. Everything above comes "
             "first):", got, False)] if got else []


def _growing(mind, want, incoming, who, company, audible):
    from . import practice
    if not practice.asked(incoming):
        return []
    got = practice.lines(mind, who, company)
    return [("ARE YOU GETTING BETTER? (what your own records show. Say it as it is, the misses "
             "too. It shows how well you do and how well you can tell what you'll do, and it "
             "proves nothing about what it's like to be you):", got or [
                 "Nothing to show yet: you haven't lived enough days to test yourself on. Say so."],
             True)]
