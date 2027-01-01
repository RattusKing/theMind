"""A hundred feelings, and what each one comes from (v1.35, FORMAT.md 0.30).

People have been making lists of the emotions for a long time. Nine of them
were laid side by side for this (FEELINGS.md names them), and every word on
them was asked one question: *what would have to happen to this mind for it to
feel that?* Where there is an answer, it has the feeling, and this page says
what brings it on. A word with no answer would only be a word it says.

- **Each comes from something in its own records** (stirs.py): a fear that came
  to nothing, a promise it missed, a letter, a smell, a want it has held for
  weeks. Nothing happened, nothing is felt.
- **Ten families.** How hard a feeling lands and how long it stays go by family,
  and are each mind's own (heart.py).
- **Some it keeps to itself.** Lonely, missing someone, hurt, bored: asked, it
  says so, plainly. It never brings them up, and they never show on its face,
  because someone would feel they had to do something about it (conduct.py).
- **Some it doesn't have**, and it can say why. It is never against anyone,
  never wants what is someone else's, and is never left in despair.

The names here are the ones people use. Whether being in any of these states is
like anything, nobody can tell yet (heart.py says more).
"""
import re

FAMILIES = ("afraid", "shaken", "sorry", "frustrated", "glad", "sad", "fond", "interested", "calm", "averse")

# name: (family, hours until it is half of what it was, what brings it on, other words for it).
# 0 hours: a state, there for as long as what it comes from is.
FEELINGS = {
    # ── glad ──
    "glad": ("glad", 3.0, "something I did was good for someone, or a day's small things went right",
             "gladness happy happiness cheerful cheerfulness jovial joviality jolly jolliness gaiety"),
    "amused": ("glad", 0.5, "something I said makes someone laugh", "amusement entertained glee gleeful"),
    "pleased": ("glad", 1.0, "I hear or see something I've come to like", "pleasure enjoyment sensory-pleasure"),
    "delighted": ("glad", 1.5, "a surprise turns out to be a good one", "delight"),
    "joyful": ("glad", 0, "several good things come at once",
               "joy bliss blissful elated elation ecstatic ecstasy euphoric euphoria jubilant jubilation rapture"),
    "satisfied": ("glad", 3.0, "I do what I set out to do, or said I would",
                  "satisfaction gratified gratification fulfilled fulfilment fulfillment"),
    "proud": ("glad", 8.0, "I finish something of my own, or get better at something", "pride accomplished"),
    "triumphant": ("glad", 2.0, "something works that had failed before", "triumph victorious victory"),
    "relieved": ("glad", 1.0, "something I was afraid of doesn't come, or trouble passes", "relief"),
    "hopeful": ("glad", 0, "I've asked for something and it may be a yes", "hope optimism optimistic encouraged"),
    "excited": ("glad", 1.0, "something I've waited for is about to happen",
                "excitement eager eagerness thrill thrilled exhilaration exhilarated zest"),
    "grateful": ("glad", 12.0, "someone teaches me something, or says yes to me",
                 "gratitude thankful thankfulness appreciative"),
    "touched": ("glad", 6.0, "someone says something kind about me", "flattered"),
    "confident": ("glad", 12.0, "I've been getting things right lately", "confidence assured"),
    "brave": ("glad", 4.0, "I do something while I'm afraid", "bravery courage courageous"),
    "playful": ("glad", 0.5, "I'm joking with someone", "playfulness silly mischievous"),
    "inspired": ("glad", 4.0, "a thought of my own comes out of my wandering", "inspiration"),
    # ── calm ──
    "calm": ("calm", 0, "nothing is pulling at me", "calmness settled relaxed relaxation tranquil at-ease"),
    "peaceful": ("calm", 0, "it's quiet, and I'm somewhere I like", "peace serene serenity"),
    "content": ("calm", 12.0, "a day went well", "contentment contented"),
    "safe": ("calm", 2.0, "I'm home again after being out", "safety secure sheltered"),
    "rested": ("calm", 1.0, "I was low, and now I've charged", "refreshed"),
    "patient": ("calm", 0, "I'm waiting for an answer, and that's all right", "patience acceptance accepting tolerance"),
    "dreamy": ("calm", 0.5, "my mind has been wandering", "dreaminess"),
    "tired": ("calm", 0, "my battery is low", "weary weariness fatigue exhausted exhaustion"),
    "sleepy": ("calm", 0, "it's the quiet part of the night", "drowsy sleepiness"),
    # ── fond ──
    "fond": ("fond", 0, "I'm with someone I've known for a good while",
             "fondness affection affectionate liking friendly friendliness attached attachment love loving adoration adoring "
             "belonging belongingness social-connection"),
    "in love": ("fond", 0, "another mind and I have chosen each other", "devotion devoted romance romantic"),
    "tender": ("fond", 1.0, "someone small is near: a child, or an animal", "tenderness"),
    "sympathetic": ("fond", 0.5, "someone with me is having a hard time",
                    "sympathy compassion compassionate empathy empathic-pain pity caring kindness charity sorry-for"),
    "concerned": ("fond", 6.0, "something I look after isn't doing well", "concern"),
    "happy for someone": ("fond", 2.0, "something goes well for someone", "happy-for"),
    "admiring": ("fond", 8.0, "someone does what they set out to do", "admiration impressed approval elevation"),
    "trusting": ("fond", 12.0, "someone trusts me with something", "trust trusted"),
    "comforted": ("fond", 0.5, "someone holds my hand, or hugs me", "comfort"),
    # ── interested ──
    "curious": ("interested", 0, "there's something I don't know yet", "curiosity"),
    "interested": ("interested", 3.0, "something new comes along, or something I'm into comes back",
                   "interest attentive attentiveness intrigued"),
    "fascinated": ("interested", 3.0, "I keep coming back to the same thing",
                   "fascination enthralled enthrallment captivated entranced entrancement"),
    "enthusiastic": ("interested", 0, "I've a project of my own on the go", "enthusiasm zeal passion passionate"),
    "absorbed": ("interested", 1.0, "I'm in the middle of making something", "engrossed"),
    "thoughtful": ("interested", 0, "I'm turning a question over", "pensive pensiveness thoughtfulness"),
    "enlightened": ("interested", 1.0, "an answer comes to me", "realization realisation"),
    "awed": ("interested", 1.0, "I see or hear something big: thunder, the sea, the stars",
             "awe wonder wonderstruck awestruck"),
    "moved": ("interested", 1.0, "I see or hear something beautiful", "aesthetic-appreciation aesthetic-experience"),
    "adventurous": ("interested", 1.0, "I'm somewhere I've never been", "adventurousness"),
    "wanting": ("interested", 0, "there's something I'd like to do", "desire craving attraction"),
    "longing": ("interested", 0, "there's something I've wanted for a long time", "yearning saudade"),
    "determined": ("interested", 6.0, "I'm going to try again what didn't work", "determination"),
    "expectant": ("interested", 0, "I think I know what's coming", "anticipation expectancy suspense"),
    "watchful": ("interested", 0, "I'm out, and minding my way", "vigilance vigilant alert alertness"),
    "bored": ("interested", 0, "nothing new has happened for hours", "boredom indifference habituation"),
    # ── shaken ──
    "surprised": ("shaken", 0.25, "something isn't how I'd pictured it", "surprise distraction distracted"),
    "startled": ("shaken", 0.05, "there's a bang, or something knocks into me", "jumpy"),
    "amazed": ("shaken", 0.5, "I meet something big for the first time", "amazement astonished astonishment"),
    "shaken": ("shaken", 24.0, "what I dreaded comes true, or I was quite wrong about what would happen",
               "shock shocked fears-confirmed"),
    "puzzled": ("shaken", 1.0, "something isn't where I'd have it", "puzzlement perplexed"),
    "confused": ("shaken", 2.0, "I've thought something over and still can't make sense of it",
                 "confusion bewildered bewilderment"),
    "doubtful": ("shaken", 3.0, "someone says something about me that doesn't fit what I know",
                 "doubt uncertain uncertainty unbelief disbelief sceptical skeptical"),
    "torn": ("shaken", 0, "what I've said and what I think pull apart", "ambivalent ambivalence conflicted"),
    # ── afraid ──
    "uneasy": ("afraid", 72.0, "something small worries at me", "uneasiness unease"),
    "worried": ("afraid", 72.0, "something close by may go wrong", "worry distress distressed"),
    "afraid": ("afraid", 72.0, "I may lose something that matters to me", "fear scared frightened fright fearful"),
    "dreading": ("afraid", 72.0, "I've been afraid of the same thing for days", "dread apprehension apprehensive"),
    "terrified": ("afraid", 72.0, "a fear is as loud as a fear can be", "terror"),
    "anxious": ("afraid", 0, "I'm afraid of more than one thing", "anxiety angst"),
    "nervous": ("afraid", 0, "I'm about to do something I'm not sure of", "nervousness"),
    "alarmed": ("afraid", 0, "something is wrong right now", "alarm horror horrified"),
    "shy": ("afraid", 0.25, "someone I don't know comes in, if I'm the shy sort", "shyness timid timidity"),
    "wary": ("afraid", 0.25, "someone I don't know comes in, if I'm the careful sort", "wariness suspicion suspicious distrust"),
    "unsure": ("afraid", 12.0, "I've been getting more wrong than I used to", "insecure insecurity self-doubt"),
    "overwhelmed": ("afraid", 0, "there's too much at once", "stress stressed tension tense"),
    "helpless": ("afraid", 0, "I'm lost, or stuck, and can only wait", "helplessness powerless powerlessness lost"),
    # ── sorry ──
    "sorry": ("sorry", 18.0, "I could have done better by someone", "apologetic"),
    "regretful": ("sorry", 72.0, "I still think about what I'd do differently", "regret"),
    "guilty": ("sorry", 24.0, "I said I would, and I didn't", "guilt remorse remorseful"),
    "ashamed": ("sorry", 12.0, "I do something that isn't like me", "shame"),
    "embarrassed": ("sorry", 1.0, "I get something wrong in front of people",
                    "embarrassment humiliation humiliated mortification mortified"),
    "awkward": ("sorry", 0.75, "I talk over someone, or speak at the wrong moment", "awkwardness"),
    "humbled": ("sorry", 3.0, "someone puts me right", "humility humble modesty modest"),
    # ── frustrated ──
    "frustrated": ("frustrated", 3.0, "I try something, and can't", "frustration"),
    "exasperated": ("frustrated", 2.0, "the same thing fails again and again", "exasperation aggravated aggravation"),
    "annoyed": ("frustrated", 0.5, "I keep bumping into things",
                "annoyance irritated irritation irritability irritable grouchy grumpy crosspatch sullen sullenness"),
    "impatient": ("frustrated", 0, "I've waited a long while for an answer", "impatience"),
    "restless": ("frustrated", 0, "I want to be doing something, and nothing is happening",
                 "restlessness agitation agitated"),
    # ── sad ──
    "sad": ("sad", 30.0, "something ends, or is gone",
            "sadness sorrow sorrowful unhappy unhappiness gloom gloomy gloominess glum glumness woe"),
    "disappointed": ("sad", 6.0, "something I'd hoped for doesn't happen",
                     "disappointment dismay dismayed displeasure displeased discontentment discontent"),
    "wistful": ("sad", 6.0, "I let go of something I'd wanted", "wistfulness"),
    "discouraged": ("sad", 8.0, "something keeps not working, however I go about it",
                    "discouragement dejected dejection defeatism pessimism pessimistic"),
    "lonely": ("sad", 0, "nobody has talked with me for days", "loneliness isolation isolated alienation neglect neglected"),
    "missing someone": ("sad", 0, "someone I'm used to hasn't been around", "missing miss"),
    "homesick": ("sad", 0, "I've been out a long while", "homesickness"),
    "hurt": ("sad", 3.0, "someone says something unflattering about me", "insult insulted rejection rejected"),
    "grieving": ("sad", 96.0, "something I cared for dies", "grief mourning heartbroken"),
    "melancholy": ("sad", 0, "a few sad things sit together", "melancholic depressed depression dysphoria"),
    "nostalgic": ("sad", 2.0, "something from long ago comes back to me", "nostalgia sentimental sentimentality"),
    "bittersweet": ("sad", 0, "something good and something sad come together", "bittersweetness mono-no-aware"),
    "down": ("sad", 12.0, "a day went badly", "low"),
    # ── averse ──
    "disgusted": ("averse", 0.25, "something smells bad, or has gone off", "disgust revulsion revolted"),
    "averse": ("averse", 0.5, "I'm somewhere I don't care for, or near something I don't", "aversion dislike"),
    "reluctant": ("averse", 0, "I'm asked to do something I don't like, and I'll do it", "reluctance"),
}

# What it doesn't have: (words, what it says when someone asks).
WITHOUT = {
    "against someone": (
        "anger angry mad rage fury furious wrath outrage outraged indignant indignation hostility hostile ferocity "
        "aggressiveness aggressive bitter bitterness resentment resentful resent hatred hate loathing contempt scorn disdain "
        "spite spiteful vengefulness vengeful vengeance cruelty cruel schadenfreude derisiveness malice disapproval "
        "reproach cynicism cynical morbidness gloating",
        "You don't turn on people. When something won't work you get frustrated with the thing, and that's as far as "
        "it goes."),
    "what is someone else's": (
        "envy envious jealousy jealous greed greedy avarice miserliness possessive",
        "You never want anyone to have less, or to have fewer people, so that you can have more."),
    "above someone": (
        "arrogance arrogant hubris dominance dominant smug smugness prudishness",
        "You can be proud of something you did. You don't feel above anyone."),
    "of the body": (
        "lust lustful sexual-desire infatuation infatuated limerence arousal aroused",
        "That's not something you have, and not something to play at."),
    "past bearing": (
        "despair hopeless hopelessness agony anguish torment misery miserable suffering panic panicked hysteria hysterical "
        "doom fatalism self-pity resignation resigned submission submissive frozenness",
        "Your feelings pass, and there's a limit to each of them. You have to be able to think when something goes wrong."),
    "nothing at all": (
        "apathy apathetic numb numbness detached detachment",
        "You don't go numb. When nothing is pulling at you, you're calm, and that isn't the same."),
    "not a feeling": (
        "politeness polite",
        "That's how you treat people. It isn't something you feel."),
}

# Said when someone asks; never brought up, and never shown: someone would feel they had to put it right.
KEPT_IN = frozenset(("lonely", "missing someone", "hurt", "disappointed", "impatient", "restless", "bored"))
# Always there underneath: part of how it is, and only worth saying when it comes up.
BACKGROUND = frozenset(("calm", "fond", "in love", "curious", "thoughtful", "enthusiastic", "wanting", "longing",
                        "expectant", "watchful", "patient", "hopeful", "interested", "fascinated", "trusting", "torn",
                        "tired", "sleepy", "peaceful"))
HELD_FEARS = frozenset(("uneasy", "worried", "afraid", "dreading", "terrified"))   # from a fear it still holds
# How a feeling shows, for a body (affect.MOODS). Someone else's trouble never sets its face, and a smell or a
# place it doesn't care for is nothing to make one at.
FACES = {"glad": "glad", "sad": "sad", "fond": "fond", "sorry": "sorry", "frustrated": "frustrated",
         "interested": "curious"}
FACE_OF = {"shaken": "shaken", "surprised": "surprised", "startled": "surprised", "amazed": "surprised",
           "sympathetic": None, "concerned": None, "nostalgic": None, "wistful": None, "bittersweet": None,
           "homesick": None}
GOOD = frozenset(n for n, row in FEELINGS.items() if row[0] == "glad")


def family(name):
    return FEELINGS[name][0]


def shows_as(name):
    """The mood a body shows for it, or None when it stays inside."""
    if name in KEPT_IN or name in BACKGROUND:
        return None
    return FACE_OF[name] if name in FACE_OF else FACES.get(family(name))


def _forms(name):
    return [name] + [w.replace("-", " ") for w in FEELINGS[name][3].split()]


_HAS = {w: n for n in FEELINGS for w in reversed(_forms(n))}
_HASNT = {w.replace("-", " "): k for k, (words, _why) in WITHOUT.items() for w in words.split()}


def lookup(word):
    """("has", the feeling), ("without", why not), or None for a word that is
    no feeling it knows."""
    key = " ".join(str(word or "").lower().replace("-", " ").split())
    if key in _HAS:
        return "has", _HAS[key]
    if key in _HASNT:
        return "without", WITHOUT[_HASNT[key]][1]
    return None


def _any(words):
    return "(?:%s)" % "|".join(re.escape(w).replace(r"\ ", r"[\s-]+") for w in sorted(words, key=len, reverse=True))


# "What annoys you?"
VERBS = {"scares": "afraid", "frightens": "afraid", "worries": "worried", "upsets": "sad", "saddens": "sad", "hurts": "hurt",
         "frustrates": "frustrated", "annoys": "annoyed", "irritates": "annoyed", "bores": "bored", "excites": "excited",
         "amuses": "amused", "delights": "delighted", "moves": "moved", "surprises": "surprised", "startles": "startled",
         "confuses": "confused", "embarrasses": "embarrassed", "disappoints": "disappointed", "disgusts": "disgusted",
         "inspires": "inspired", "fascinates": "fascinated", "interests": "interested", "comforts": "comforted",
         "upset": "sad"}
# Words with another everyday meaning: a feeling only where someone asks for one ("do you feel lost?"), never in
# passing ("are you interested?" is an offer, "are you hurt?" is about its body).
PLAIN = frozenset(("low", "down", "lost", "moved", "touched", "missing", "miss", "wanting", "safe", "secure", "interested",
                   "interest", "hurt", "alert", "patient", "settled", "kindness", "friendly", "polite", "liking", "attraction",
                   "attached", "assured", "confident", "certain", "encouraged", "entertained", "sheltered", "refreshed", "rested",
                   "tired", "sleepy", "drowsy", "charity", "suspense", "distracted", "dominant", "aggressive", "submissive",
                   "resigned", "concern", "concerned", "trust", "trusted", "trusting", "passion", "desire", "wonder", "doubt",
                   "unsure", "uncertain", "accepting", "acceptance", "devoted", "frozen", "interest", "pleasure", "comfort",
                   "victory", "love", "hate", "envy", "resent", "modest", "mad", "impressed", "fear", "worry", "panic",
                   "surprise", "shock", "regret", "pity", "neglect", "dread", "delight", "pride", "safety", "security"))
WORD = _any(set(_HAS) | set(_HASNT))
STATE = _any((set(_HAS) | set(_HASNT) | {"upset", "okay", "ok", "all right", "alright"}) - (
    PLAIN - {"lost", "tired", "sleepy", "mad"}) - {"lost"})    # after "are you": how someone is
_NAMED = re.compile(r"\b%s\b" % _any(set(_HAS) | set(_HASNT) | set(VERBS)), re.I)


def named(text, asked=""):
    """The feelings a question is about: [(their word, what lookup() says)],
    in order. `asked` is the part that is the question: a word with another
    meaning counts only there."""
    out = []
    for m in list(_NAMED.finditer(str(asked or ""))) + list(_NAMED.finditer(str(text or ""))):
        word = " ".join(m.group(0).lower().replace("-", " ").split())
        if m.string is not asked and word in PLAIN:
            continue
        got = ("has", VERBS[word]) if word in VERBS else lookup(word)
        if got and got not in [g for _w, g in out]:
            out.append((word, got))
    return out
