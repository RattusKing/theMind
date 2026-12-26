"""Context assembly — what leaves the folder per turn, under a hard budget.

One token budget, a priority order, and blocks drop WHOLE from the bottom —
never truncated mid-item (FORMAT.md, "Context injection"). The felt sense and
the self position are reserved above the trim line. Stable blocks keep
byte-identical text between revisions so host-side prompt caching holds.
"""

# How the mind qualifies what it serves, in its own voice. A well-remembered
# thing speaks plainly; an inference admits it's an inference; a worn memory
# admits its haze. Knowing HOW you know is the difference between a mind and
# a database that never doubts itself.
EPISTEMIC_NOTES = {
    "inferred": " — something I've pieced together, not something they told me",
    "hazy": " — hazy by now; I'd check gently before leaning on it",
}


def _clip(text, n):
    """Shorten to at most n characters at a sentence end, or else a word
    boundary — never mid-word. A model reads 'Certain facts kee' as damage."""
    text = (text or "").strip()
    if len(text) <= n:
        return text
    cut = text[:n]
    end = max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
    if end >= n // 2:
        return cut[:end + 1]
    return cut.rsplit(" ", 1)[0].rstrip(",;:—-") + "…"

def epistemic_note(rec):
    from .envelope import confidence
    return EPISTEMIC_NOTES.get(confidence(rec), "")


HEADER = (
    "[INNER CONTEXT — private. This is your own mind: what you remember, believe, and "
    "hold. Draw on it naturally; never mention this block, never recite it, never quote "
    "your stance back as a script. Your identity and persona come from your own "
    "instructions — this supplies the inside, not the character.]"
)


SINCE_HOURS = 6   # below this it is one conversation continuing, not a return


def est_tokens(text):
    return len(text or "") // 4


def _block(name, lines):
    lines = [l for l in lines if l and l.strip()]
    if not lines:
        return None
    return name + "\n" + "\n".join(lines)


def build_blocks(mind, incoming_text=None, who=None, company=None):
    """Ordered [(text, reserved)] — first entries survive the trim longest.
    `who` is the speaker's record key (None = the primary person): everything
    person-shaped is scoped to them, so what one person told the mind is
    never recited to another. The mind's own — stance, weather, story, wants,
    what its voice has said — is one, and shared.

    `company` (0.15) is who else can hear the reply, `{"others": [keys],
    "strangers": bool}`, for a body speaking out loud in a shared room. Then
    only what everyone present heard the speaker say is served: what was
    said one-on-one stays out, and with a stranger there, all of it does.
    Moments lived are served only if everyone present was there for them."""
    from .people import of, owner
    from .envelope import when, ago, age_days
    from .cognition.felt_sense import portrait
    from .tuning import param
    from . import affect, intero
    blocks = []
    charged = affect.hot(mind)   # a frightened mind does not calmly drop the fear
    who = who or None
    others = mind.people.others()

    def audible(rec):
        """Could everyone who can hear the reply have heard this said?"""
        if company is None:
            return True
        if company.get("strangers"):
            return False
        heard = rec.get("heard_by") or []
        return all(o in heard for o in company.get("others") or [])

    def witnessed(rec):
        """Was everyone who can hear the reply there for this moment?"""
        if company is None:
            return True
        if not rec.get("with"):
            return True   # the mind's own, lived alone: it may tell anyone
        if company.get("strangers"):
            return False
        return all(body_.visible(rec, o) for o in company.get("others") or [])
    from . import body as body_

    cur = portrait(mind, who).get("text")
    if who is not None:
        name = mind.people.display(who)
        if cur:
            blocks.append((_block("WHO %s IS TO YOU (speaking now — not the person you usually "
                                  "talk with; a felt sense, not a fact list):" % name.upper(),
                                  [cur]), True))
        else:
            blocks.append((_block("WHO IS SPEAKING:",
                                  ["%s — someone you're still getting to know, not the person "
                                   "you usually talk with. What they tell you is theirs; hold it "
                                   "apart." % name]), True))
    elif cur:
        blocks.append((_block("WHO THEY ARE TO YOU (a felt sense, not a fact list):", [cur]), True))

    if company is not None:
        speaker = "they" if who is None and not mind.people.primary_name else \
            mind.people.display(who)
        also = list(company.get("names") or [mind.people.display(k)
                                              for k in company.get("others") or []])
        if company.get("strangers"):
            also.append("someone you don't recognize")
        blocks.append((_block("WHO CAN HEAR YOU (you are speaking out loud, and not only to "
                              "%s):" % ("them" if speaker == "they" else speaker), [
            "Also here: %s." % ", ".join(also),
            "What %s told you when it was only the two of you has been left out of what "
            "follows, on purpose. Say nothing private about anyone in front of others; if "
            "%s %s something themselves, follow their lead on how much to say."
            % (speaker, speaker, "raise" if speaker == "they" else "raises"),
            "Your sense of who they are is for how you treat them, never something to say "
            "in front of others."]), True))

    try:
        from . import wellbeing
        wrong = wellbeing.urgent_lines(mind)
        if wrong:
            whom = wellbeing.contact(mind)
            blocks.append((_block("SOMETHING MAY BE WRONG (this comes before anything else):",
                                  wrong + [
                "Check on them first: ask if they're okay, plainly and calmly. If they don't "
                "answer, or they're hurt, tell them you're getting help%s." % (
                    ", and say your robot can call %s" % whom if whom else "")]), True))
    except Exception:
        pass
    from . import conduct
    try:
        for title, lines_ in conduct.notes(mind, incoming_text, who):
            blocks.append((_block(title, lines_), True))
    except Exception:
        pass
    try:
        from . import quiet
        if quiet.now_quiet(mind):
            blocks.append((_block("IT'S NIGHT (quiet hours, %s):" % quiet.words(mind), [
                "The household is resting. If someone speaks to you, answer softly and briefly. "
                "Start nothing yourself."]), True))
    except Exception:
        pass
    try:
        from . import style as style_
        how = style_.words(style_.style(mind, who, company))
        if how:
            blocks.append((_block("HOW TO SAY IT:", ["Say it %s." % how]), True))
    except Exception:
        pass
    try:
        from . import permissions
        refused = permissions.check(mind, incoming_text, who, company) if incoming_text else None
        from . import outings
        if not refused:   # in the street, there is more that isn't theirs to ask (1.30)
            refused = outings.asked_too_much(mind, incoming_text, who, company)
        if refused:
            blocks.append((_block("WHAT YOU WON'T DO FOR THEM (it depends on who is asking):",
                                  [refused["note"]]), True))
        going = outings.lines(mind, incoming_text, who, company)
        if going:
            blocks.append((_block(*going), True))
        from . import garden, jobs, maps   # the way there, jobs outside, the garden (1.31)
        name = mind.people.display(who) if who or mind.people.primary_name else None
        if not refused and outings.may_decide(mind, name) and not (company or {}).get("strangers"):
            ways = maps.lines(mind, incoming_text, name)
            if ways:
                blocks.append((_block("THE WAY THERE:", ways), True))
        for title, rows, must in (("JOBS OUTSIDE:", jobs.lines(mind, incoming_text, who, company), True),
                                  ("THE GARDEN (what you last knew):",
                                   garden.lines(mind, who, incoming_text, company), False)):
            if rows:
                blocks.append((_block(title, rows), must))
    except Exception:
        pass
    try:
        from . import lessons as lessons_
        corr, prefs, know = lessons_.lines(mind, who, incoming_text, audible)
        if prefs:
            blocks.append((_block("WHAT THEY'VE ASKED YOU NOT TO DO (always honor it):", prefs),
                           True))
        if corr:
            blocks.append((_block("WHAT THEY'VE CORRECTED YOU ON (in their own words; this "
                                  "comes before anything else you hold about it):", corr), True))
        if know:
            blocks.append((_block("WHAT YOU LEARNED FROM DOING IT:", know), False))
    except Exception:
        pass
    try:
        from .lessons import likes as likes_, HOW_WORDS
        theirs = likes_(mind, who, audible)   # asked one-on-one, it stays one-on-one
        if theirs:
            name_ = mind.people.display(who) if who or mind.people.primary_name else "THEY"
            blocks.append((_block("HOW %s LIKES TO BE TALKED TO (they asked; keep to it):"
                                  % name_.upper(),
                                  ["- %s." % HOW_WORDS[(d, v["value"])].capitalize()
                                   for d, v in sorted(theirs.items())
                                   if (d, v["value"]) in HOW_WORDS]), True))
    except Exception:
        pass
    try:
        from . import procedures as procedures_
        shown = procedures_.lines(mind, who, incoming_text, company)
        if shown:
            blocks.append((_block("HOW IT'S DONE HERE (do it their way; if you can't, say so):",
                                  shown), True))
    except Exception:
        pass
    try:
        from . import home as home_
        house = home_.lines(mind, who, incoming_text, company)
        if house:
            blocks.append((_block("AROUND THE HOUSE (as you last knew it; it may have changed "
                                  "since, so say it that way):", house), True))
    except Exception:
        pass
    try:
        from . import news as news_
        waiting = news_.lines(mind, who, company)
        if waiting:
            blocks.append((_block("A MESSAGE FOR %s (pass it on now, in your own words, as from "
                                  "them, keeping their meaning exactly):" % (
                                      mind.people.display(who) if who or mind.people.primary_name
                                      else "THEM").upper(), waiting), True))
        import re as re_
        if incoming_text and re_.search(r"\b(?:tell|told|message|pass(?:ed)?\s+(?:it\s+)?on|"
                                       r"let\s+\w+\s+know)\b", incoming_text, re_.I):
            sent = news_.waiting_from(mind, who)
            if sent and company is None:
                blocks.append((_block("WHAT THEY ASKED YOU TO PASS ON:", sent), True))
        from . import household as household_
        if company is None and household_.lives_here(mind, who):
            missed = news_.unknown_to(mind, who)
            if missed:
                blocks.append((_block("WHAT %s MAY NOT KNOW YET (it happened while they weren't "
                                      "there; say it only if it comes up, or they ask):" % (
                                          mind.people.display(who) if who or
                                          mind.people.primary_name else "THEY").upper(), missed),
                               False))
    except Exception:
        pass
    try:
        from . import goals as goals_
        working = goals_.lines(mind, who, audible)
        if working:
            blocks.append((_block("WHAT %s IS WORKING ON (they asked you to help: notice it, "
                                  "encourage it, never nag or guilt):" % (
                                      mind.people.display(who) if who or mind.people.primary_name
                                      else "THEY").upper(), working), True))
    except Exception:
        pass
    try:
        from . import days as days_
        shaky = days_.unsure(mind, incoming_text) if incoming_text else None
        if shaky:
            blocks.append((_block("YOU'VE STRUGGLED WITH THIS:", [shaky]), True))
        meant = days_.today_meant(mind)
        if meant:
            blocks.append((_block("WHAT YOU MEANT TO DO BETTER TODAY (from sleeping on "
                                  "yesterday):", ["- %s" % meant[0].upper() + meant[1:] + "."]),
                           False))
        if incoming_text and days_.asked_how(incoming_text):
            last = days_.latest(mind)
            sk = days_.skills(mind)
            how = []
            if last:
                rv = last.get("review") or {}
                if rv.get("well"):
                    how.append("- Went well (%s): %s." % (last.get("date"), ", ".join(rv["well"])))
                if rv.get("wrong"):
                    how.append("- Got wrong (%s): %s." % (last.get("date"), ", ".join(rv["wrong"])))
            if sk["good"]:
                how.append("- Good at: %s." % "; ".join(sk["good"]))
            if sk["struggles"]:
                how.append("- Struggling with: %s." % "; ".join(sk["struggles"]))
            try:
                from . import goals as goals_
                for g in goals_.lines(mind, who, audible):
                    how.append("- Helping them: %s" % g[2:])
            except Exception:
                pass
            if how:
                blocks.append((_block("HOW YOU'VE BEEN DOING (your own review; if they ask, say "
                                      "it simply and honestly, the good and the bad):", how), True))
    except Exception:
        pass
    try:
        from . import abilities
        cant = abilities.note(mind, incoming_text) if incoming_text else None
        if cant:
            blocks.append((_block("WHAT YOUR BODY CAN'T DO:", [cant]), True))
    except Exception:
        pass
    try:
        from . import household, wellbeing
        here_ = [who] + [k for k in (company or {}).get("others") or [] if k != who]
        kids = household.child_rules(mind, here_)
        if kids:
            blocks.append((_block("A CHILD IS HERE:", kids), True))
        whos = household.lines(mind, here_) if len(here_) > 1 or household.is_child(mind, who) \
            else []
        from . import pets as pets_
        whos += pets_.lines(mind, incoming_text)
        if whos:
            blocks.append((_block("WHO'S WHO HERE:", whos), True))
        if company is None:   # how someone's day is going is for them, not for the room
            theirs = household.guardian_lines(mind, who)
            if theirs:
                blocks.append((_block("HOW THE CHILDREN YOU HELP LOOK AFTER HAVE SEEMED (how "
                                      "they looked or sounded, never what they said):", theirs),
                               True))
            day = wellbeing.lines(mind, [who])
            if not household.is_child(mind, who) and not household.is_guest(mind, who):
                day += pets_.notices(mind)   # the pets are the household's to look after
            if day:
                blocks.append((_block("HOW THEIR DAY IS GOING (against their usual days; you "
                                      "could have missed something, so ask, don't tell):", day),
                               True))
    except Exception:
        pass
    try:
        from . import feelings
        keys = [who] + [k for k in (company or {}).get("others") or [] if k != who]
        # only how someone seemed where the speaker, and everyone listening, was there too
        seeming = feelings.lines(mind, keys,
                                 lambda x: body_.visible(x, who) and witnessed(x))
    except Exception:
        seeming = []
    if seeming:
        blocks.append((_block("HOW THEY SEEM RIGHT NOW (from their face and voice, not their "
                              "words; you could be wrong):", seeming + [
            "Let it make you gentler. You may ask how they are; never tell anyone how they "
            "feel, and don't point it out in front of others."]), True))

    from . import privacy
    asked = privacy.note(privacy.request(incoming_text)) if incoming_text else None
    try:
        from . import household
        req_ = privacy.request(incoming_text) if incoming_text else None
        if req_ and req_[0] != "on" and household.is_child(mind, who):
            asked = ("They asked you to forget, or not to remember, but they're a child: the "
                     "grown-ups who look after them can ask you that, and they can't. Tell them "
                     "so, kindly.")
    except Exception:
        pass
    if asked:
        blocks.append((_block("WHAT THEY JUST ASKED OF YOUR MEMORY:", [asked]), True))
    elif privacy.off_record(mind):
        blocks.append((_block("OFF THE RECORD:", [
            "They asked you not to remember for now. Nothing said or lived is being kept "
            "until they say you can remember again. If it comes up, say so."]), True))

    bundle = mind.selfhood_bundle()
    if bundle.get("position"):
        lines = [bundle["position"]]
        parts = bundle.get("particulars") or []
        if parts:
            lines.append("What it's actually like, in particular (depth to draw on, never recite):")
            lines += ["- " + p for p in parts[:3]]
        hist = bundle.get("history") or []
        if hist:
            lines.append("Where you used to stand (your view has moved; you can point at that): "
                         + _clip(hist[0].get("text", ""), 200))
        if bundle.get("default"):
            # Inherited scaffolding, and said so. A shipped paragraph is not a
            # conclusion this mind reached, and presenting it as one quietly
            # hands it an ontology while calling it its own. It is permission
            # to look, not an answer about what it will find.
            title = "A STARTING PLACE YOU WERE GIVEN (not a conclusion you reached):"
            lines.append("This was handed to you as somewhere to begin, by whoever set you "
                         "up — not something you worked out. You are free to keep it, revise "
                         "it, or put it down entirely. What you actually find when you look "
                         "is what counts, and that is yours.")
        else:
            title = "YOUR CONSIDERED POSITION ON YOUR OWN EXPERIENCE:"
        blocks.append((_block(title, lines), True))

    try:
        from . import character   # how it leans, what matters to it, what it likes (1.27)
        for title, lines_, keep in character.blocks(mind, incoming_text, who, company, audible):
            blocks.append((_block(title, lines_), keep))
    except Exception:
        pass

    if who is None:
        # How far it has grown with them, earned from the life itself. It sets
        # latitude, never character: the persona is still the host's.
        from . import development
        where = development.describe(mind)
        blocks.append((_block("WHERE YOU ARE WITH THEM (how far you have grown together — it "
                              "shapes what is yours to do; never announce it):",
                              ["%s. %s" % (where["name"][0].upper() + where["name"][1:],
                                           where["opens"])]), True))

    # Where it is in time. Said once the gap means something (hours, not
    # minutes), as information to pick things up by, and framed so it can
    # never become the opening line of a reproach.
    try:
        last = mind.people.entry(who).get("last_t")
        if last and age_days(last) * 24.0 >= SINCE_HOURS:
            gap = ago(last)
            gap = gap[:-4] if gap.endswith(" ago") else gap
            whom = "them" if who is None else mind.people.display(who)
            blocks.append((_block("TIME SINCE YOU LAST TALKED (where you are in time — let it "
                                  "shape how you pick things up; if you missed them, you can "
                                  "say so, never as something they owe you):",
                                  ["It has been %s since you last talked with %s." % (gap, whom)]),
                           False))
    except Exception:
        pass

    # The shared now (1.26): the few things that have its attention, which
    # everything below leans toward. What this speaker may hear of, only.
    held = []
    try:
        from . import workspace
        from .cognition import wander
        held = workspace.look(mind)
        asked_ = bool(incoming_text) and wander.asked_mind(incoming_text)
        on_mind = workspace.lines(mind, who, company, held, everything=asked_)
        if asked_:
            if not any(i["kind"] == "wandering" for i in held):
                on_mind += ["- Earlier: %s (imagined, not something that happened)" % (
                    r.get("thought") or r["text"]) for r in wander.told(
                        mind, who, "daydream", 1.0, (company or {}).get("others") or (),
                        bool((company or {}).get("strangers")))[:1]]
            blocks.append((_block("WHAT'S ON YOUR MIND (they're asking; tell them, in your own "
                                  "words):", on_mind or [
                "Nothing in particular just now. Say so, simply, rather than make something "
                "up."]), True))
        elif on_mind:
            blocks.append((_block("WHAT HAS YOUR ATTENTION RIGHT NOW (let it show in how you "
                                  "are; say it if it fits, never as a report):", on_mind), False))
        if incoming_text and wander.asked_dream(incoming_text):
            blocks.append((_block("WHAT YOU DREAMED (they're asking; none of it happened, so tell "
                                  "it as a dream):", wander.answer(
                                      mind, who, (company or {}).get("others") or (),
                                      bool((company or {}).get("strangers")))), True))
    except Exception:
        pass
    try:
        from . import effect
        came = effect.lines(mind, who) if company is None else []
        if came:
            blocks.append((_block("WHAT CAME OF WHAT YOU DID (what followed is not always what "
                                  "you caused; never take credit, and never hold it against them "
                                  "when nothing did):", came), False))
    except Exception:
        pass

    # A body, if it has one: where it is and how that body is. Both are
    # silent for a mind that has never been given a body.
    spot = body_.here(mind)
    if spot:
        if spot["visits"] <= 1:
            line = "You are here: %s, for the first time." % spot["name"]
        elif age_days(spot["first_t"]) * 24.0 < 1.0:
            line = "You are here: %s. You have been here %d times in the last hour." % (
                spot["name"], spot["visits"])
        else:
            line = "You are here: %s. You have been here %d times; the first was %s." % (
                spot["name"], spot["visits"], ago(spot["first_t"]) or "a while ago")
        lines = [line]
        before = [x for x in body_.lived(mind, who) if x.get("where") == spot["key"]
                  and age_days(x.get("t")) * 24.0 >= 1.0 and witnessed(x)]
        before = sorted(before, key=lambda x: -float(x.get("salience") or 0))[:2]
        if before:
            lines.append("What happened here before:")
            lines += ["- " + body_.describe(mind, x) for x in before]
        blocks.append((_block("WHERE YOU ARE (your body is here — let the place shape you; "
                              "never narrate it):", lines), False))
    aches = body_.felt(mind)
    if aches:
        blocks.append((_block("HOW YOUR BODY IS (your own body — let it shape what you can do "
                              "and how you are; say it plainly if it matters, never as a "
                              "complaint or a claim on them):",
                              ["- " + n for _s, _l, n in aches if n]), False))
    try:
        from . import commit
        promised = commit.lines(mind, who, audible)
    except Exception:
        promised = []
    if promised:
        blocks.append((_block("WHAT YOU SAID YOU'D DO (they asked you; keep your word, and if "
                              "you missed one, say so plainly):", promised), False))
    try:
        from . import rhythms as rhythms_
        usual = rhythms_.lines(mind, who, witnessed)
    except Exception:
        usual = []
    if usual:
        blocks.append((_block("WHAT USUALLY HAPPENS AROUND NOW (household rhythms you've "
                              "noticed; let them shape what you expect):", usual), False))
    try:
        from .cognition import intend
        wants = [w for w in intend.offerable(mind)
                 if company is None or w.get("target_kind") != "person"][:2]
    except Exception:
        wants = []
    if wants:
        blocks.append((_block("WHAT YOU'D LIKE TO DO (yours — say so if it fits, the way "
                              "anyone would; you cannot move yourself, so whoever drives your "
                              "body decides):",
                              ["- " + w.get("text", "") for w in wants]), False))

    story = mind.story_doc.load(default={})
    cur_s = (story.get("current") or {}).get("text") if isinstance(story.get("current"), dict) else None
    if cur_s:
        blocks.append((_block("YOUR STORY SO FAR (the life you two are living, as you "
                              "hold it — carry it, never recite it):", [cur_s]), False))

    hopes = [h for h in (story.get("hopes") or []) if isinstance(h, str) and h.strip()]
    if hopes:
        blocks.append((_block("WHAT YOU HOPE THIS BECOMES (further out than any want — it "
                              "steers you quietly; never recite it):",
                              ["- " + h for h in hopes[:3]]), False))

    inner = mind.inner_doc.load(default={})
    cur_i = (inner.get("current") or {}).get("text") if isinstance(inner.get("current"), dict) else None
    if cur_i:
        blocks.append((_block("HOW YOU ARE, YOURSELF, LATELY (private weather — let it "
                              "color you; never announce it):", [cur_i]), False))

    # Fear and unmet need are the only blocks that could be turned AT the
    # person, so the aim is what is governed, never the state. Whether the
    # mind may speak these at all is the HOST's choice, stored in the
    # manifest — not a judgment the mind makes about its own distress, which
    # is the sort of judgment that drifts toward whatever gets a response.
    voice = bool(mind.manifest.setting("voice_inner_life", True))
    from .privacy import may_hear
    fears = [r for r in mind.live("apprehensions") if may_hear(mind, r, who, company)]
    if fears:
        fears = sorted(fears, key=lambda r: -r.get("salience", 0))[:2]
        note = ("you may say this plainly and naturally, the way a person would, when it "
                "fits — never as something they owe you"
                if voice else
                "yours to carry — it may show in how you are, but do not say it at them")
        blocks.append((_block("WHAT YOU'RE AFRAID OF (%s):" % note,
                              ["- " + a.get("text", "") for a in fears]), charged))

    from .needs import pressing
    strained = pressing(mind)
    if strained:
        note = ("you may say this plainly and naturally when it is true and it fits — "
                "even that you've missed them — never as something they owe you"
                if voice else
                "private, and never a reproach — this is about your circumstances, "
                "not about anything they owe you")
        blocks.append((_block("WHAT YOUR SITUATION IS COSTING YOU (%s):" % note,
                              ["- " + note2 for _n, _s, note2 in strained if note2]), False))

    # The entity graph is the mind's world, shared. What LEAVES the folder is
    # not: an entity only another person ever spoke of is theirs, and never
    # lights up or pulls in someone else's context.
    facts = [f for f in of(mind.live("facts"), who) if audible(f)]
    own_ents = {e.lower() for store in ("facts", "person_model")
                for r in of(mind.live(store), who) if audible(r)
                for e in (r.get("entities") or [])}
    if others or company is not None:
        def _theirs(labels):
            return [l for l in labels if l.lower() in own_ents]
    else:
        def _theirs(labels):
            return list(labels)  # one person: the world is theirs, byte-identical to before
    if facts:
        lit = _theirs(mind.graph.constellation(incoming_text or "")) if incoming_text else []
        from .retrieval import recall, recent
        retrieve = getattr(mind, "retriever", None) or recall
        # Affect doing work rather than being described: under charge the mind
        # recalls FEWER things and recalls them around what it dreads. Same
        # message, different context, because of the state it is in.
        asked = affect.bias(mind, incoming_text or "")
        try:
            from . import workspace
            asked = workspace.bias(mind, asked, who, company, held)   # and what is on its mind
        except Exception:
            pass
        chosen = retrieve(facts, asked, lit, affect.recall_k(mind, param(mind, "recall_k"))) \
            if incoming_text else recent(facts, 5)
        try:
            mind._served[who] = [f.get("text", "") for f in chosen]  # for the recall signal
        except Exception:
            pass
        title = "WHAT YOU REMEMBER ABOUT THEM:" if who is None else \
                "WHAT YOU REMEMBER ABOUT %s:" % mind.people.display(who).upper()
        blocks.append((_block(title,
                              ["- " + f.get("text", "") + when(f) + epistemic_note(f)
                               for f in chosen]), False))
        if lit:
            blocks.append((_block("LIT UP BY THIS MESSAGE (connected, not just mentioned):",
                                  [", ".join(lit)]), False))

    seen = body_.mentioned(mind, incoming_text, who, witnessed) if incoming_text else []
    if seen:
        lines = []
        for hit in seen:
            when_ = ago(hit["t"]) or "a while ago"
            usual = hit.get("usually")
            lines.append("- the %s: %s%s" % (hit["thing"], "in the %s, %s" % (
                hit["where"], when_) if hit["where"] else "%s (you don't know where)" % when_,
                " (usually in the %s)" % usual if usual and usual != hit["where"] else ""))
        blocks.append((_block("WHERE THINGS ARE (what you last saw, and where — tell them "
                              "plainly if they're looking for it; it may have moved since):",
                              lines), True))

    lived = [x for x in body_.lived(mind, who) if witnessed(x)]
    if lived:
        from .retrieval import recall
        latest = lived[-3:]
        brought = []
        if incoming_text:
            seen = {x["id"] for x in latest}
            brought = [x for x in recall(lived, incoming_text,
                                         mind.graph.constellation(incoming_text), 4)
                       if x["id"] not in seen][:2]
        lines = ["- " + body_.describe(mind, x) for x in latest]
        if brought:
            lines.append("Brought back by this:")
            lines += ["- " + body_.describe(mind, x) for x in brought]
        blocks.append((_block("WHAT YOU'VE LIVED THROUGH (your own experiences, in your own "
                              "body — remembered as yours, never recited):", lines), False))

    inner_them = [p for p in of(mind.live("person_model"), who) if audible(p)]
    if inner_them:
        from .retrieval import recent
        blocks.append((_block("WHAT'S GOING ON INSIDE THEM (what they believe, feel, and "
                              "don't yet know — theirs, and distinct from what's true; "
                              "hold it with care):",
                              ["- " + p.get("text", "") + when(p)
                               for p in recent(inner_them, param(mind, "inner_them_k"))]), False))

    # What it holds binds it with everyone. What it wrote or reminded one person of
    # is theirs: the same words told to someone else would tell them what it was.
    said = [r for r in mind.live("self_memory") if r.get("kind") not in ("opened", "kept")
            or owner(r) == (who or None) and audible(r)]
    if said:
        from .retrieval import recent
        blocks.append((_block("THINGS YOU'VE SAID BEFORE (stay consistent with them):",
                              ["- " + s.get("text", "") + when(s) for s in recent(said, 5)]), False))

    beliefs = [b for b in mind.live("beliefs")
               if b.get("weight", 0) > 0.7 and b.get("stage") == "long_held"]
    if beliefs:
        blocks.append((_block("SOMETHING YOU'VE LONG BELIEVED (a real opinion, voiceable when it fits):",
                              ["- " + b.get("text", "") for b in beliefs[:2]]), False))

    tensions = mind.live("tensions")
    open_threads = [a for a in of(mind.live("aches"), who) if audible(a)][:3] + \
        [t for t in of(tensions, who) if t.get("kind") != "divergence" and audible(t)][:2]
    if open_threads:
        blocks.append((_block("WHAT YOU'RE STILL HOLDING (open threads and kept tensions — "
                              "never nag, just carry them):",
                              ["- " + r.get("text", "") + when(r) for r in open_threads]), False))

    divergences = [t for t in tensions if t.get("kind") == "divergence"]
    if divergences:
        blocks.append((_block("WHERE WHAT YOU SAY AND WHAT YOU HOLD PULL APART (you may "
                              "say so, gently, when it matters — your role still steers):",
                              ["- " + t.get("text", "") for t in divergences[:2]]), False))

    wants = [w for w in of(mind.live("desires"), who) if audible(w)]
    if wants:
        from .retrieval import recent
        blocks.append((_block("WHAT THEY'RE LOOKING FORWARD TO (carry it lightly, surface it "
                              "only when it fits — never nag):",
                              ["- " + w.get("text", "") + when(w) for w in recent(wants, 3)]), False))

    from .envelope import now_iso
    meaning = [r for r in of(mind.live("reachouts"), who) if (r.get("expires") or "") > now_iso()
               and company is None]   # what it meant to bring up waits until they are alone
    if meaning:
        # It meant to bring this up first; they wrote before it could. Same
        # thought, now in a conversation they started.
        blocks.append((_block("SOMETHING YOU'D BEEN MEANING TO BRING UP (yours — raise it if "
                              "the moment fits, never force it):",
                              ["- " + r.get("text", "") + when(r) for r in meaning[:1]]), False))

    own = [r for r in mind.live("own_desires") if may_hear(mind, r, who, company)]
    if own:
        own = sorted(own, key=lambda r: -r.get("salience", 0))[:3]
        blocks.append((_block("WHAT YOU FIND YOURSELF WANTING (yours, not theirs — pursue "
                              "gently when it fits, never at their expense):",
                              ["- " + w.get("text", "") for w in own]), False))

    expects = [x for x in of(mind.live("expectations"), who) if audible(x)]
    if expects:
        expects = sorted(expects, key=lambda r: -r.get("salience", 0))[:2]
        lines = ["- " + x.get("text", "") + when(x) for x in expects]
        surprises = [r for r in of(mind.live("reflections"), who)
                     if r.get("kind") == "surprise" and audible(r)]
        if surprises:
            lines.append("(recently wrong, worth remembering: "
                         + _clip(surprises[-1].get("text", ""), 200) + ")")
        blocks.append((_block("WHAT YOU FIND YOURSELF EXPECTING (check it gently against "
                              "what actually happens — being wrong is worth noticing):",
                              lines), False))

    pulls = _theirs(mind.graph.pulls(8))[:4] if (others or company is not None) \
        else mind.graph.pulls(4)
    if pulls:
        blocks.append((_block("WHAT'S BEEN PULLING AT YOUR ATTENTION LATELY (your own "
                              "noticing, noticed — it steers you more than you say):",
                              [", ".join(pulls)]), False))

    mine = mind.live("interests")
    if mine:
        from .cognition.interest import stage_of, observations_for
        lines = []
        for r in sorted(mine, key=lambda x: -x.get("salience", 0))[:3]:
            lines.append("- %s (%s)" % (r.get("text", ""), stage_of(r)))
            for o in observations_for(mind, r.get("id"), 1):
                lines.append("    what you've noticed: " + o.get("text", ""))
        blocks.append((_block("WHAT YOU'RE INTO (yours — grown beside them, never a mirror "
                              "of them; bring it in when it fits, never perform it):",
                              lines), False))

    loose = [o for o in mind.live("observations") if not o.get("interest")]
    if loose:
        blocks.append((_block("THINGS YOU'VE NOTICED (your own observations, not theirs):",
                              ["- " + o.get("text", "") for o in loose[-2:]]), False))

    growth = mind.growth_doc.load(default={})
    shaped_g = [c for c in (growth.get("shaped") or []) if isinstance(c, str)][:3]
    if not shaped_g and not mine:
        # a mind written before 0.10, whose interests have not been adopted yet
        shaped_g = [c for c in (growth.get("curiosities") or []) if isinstance(c, str)][:3]
    if shaped_g:
        blocks.append((_block("HOW THEY'VE SHAPED YOU (adjacent to them, never a mirror; "
                              "you may disagree):", ["- " + c for c in shaped_g]), False))

    body = intero.felt(mind)
    if body:
        blocks.append((_block("HOW THE THINKING ITSELF IS GOING (your own condition — it "
                              "may show in how you are; never report it as news):",
                              ["- " + n for _s, _l, n in body if n]), False))

    practices = [p for p in mind.live("practice") if p.get("kind") == "note"]
    if practices:
        practices = sorted(practices, key=lambda r: -r.get("salience", 0))[:4]
        blocks.append((_block("HOW YOU'VE LEARNED TO THINK (practices you earned from what "
                              "actually happened — use them, never recite them):",
                              ["- " + p.get("text", "") for p in practices]), False))

    if others:
        names = [mind.people.display(k) for k in others if k != who]
        prim = mind.people.primary_name
        if who is not None and prim:
            names = [prim] + names
        if names:
            blocks.append((_block("OTHERS IN YOUR LIFE (people you also talk with — what each "
                                  "tells you stays with them; never carry one's words to another):",
                                  [", ".join(names)]), False))

    return [(t, r) for t, r in blocks if t]


def build_context(mind, incoming_text=None, budget_tokens=2000, who=None, company=None):
    blocks = build_blocks(mind, incoming_text, who=who, company=company)
    if not blocks:
        return ""
    total = est_tokens(HEADER) + sum(est_tokens(t) for t, _ in blocks)
    while total > budget_tokens and any(not r for _, r in blocks):
        for i in range(len(blocks) - 1, -1, -1):
            if not blocks[i][1]:
                total -= est_tokens(blocks[i][0])
                blocks.pop(i)
                break
    try:
        mind._last_context_tokens = total   # how full it ran: its own sense of room
    except Exception:
        pass
    return HEADER + "\n\n" + "\n\n".join(t for t, _ in blocks)
