"""`python3 -m themind show ./my-mind` — the mind, readable, in one page.

The folder is human-readable already, but a person opening twenty JSON files
to find out whether anything is happening will conclude that nothing is.
This gathers what the mind holds into one page: where it is with them, who
they are to it, how it is, what it wants and fears, what it remembers and
when, what its body has lived through, what it would bring up first, and
when each of its faculties last thought. Read-only: opening a mind to look at it never writes to it.
"""
import json

from .envelope import ago, when


def _clip(text, n=400):
    from .inject import _clip as clip
    return clip(text or "", n)


def _doc_text(doc):
    cur = (doc or {}).get("current")
    return (cur or {}).get("text") if isinstance(cur, dict) else None


def report(mind):
    """Everything `show` prints, as plain data."""
    from . import development, needs, intero
    from .cognition import due_passes, TIMERS
    m = mind.manifest
    out = {"root": mind.root, "mind_id": m.mind_id, "format": m.data.get("format"),
           "born": ago(m.data.get("created")), "exchanges": int(m.state.get("exchanges") or 0)}
    try:
        prim = mind.people.entry(None)
        out["name"] = prim.get("name")
        out["last_spoken_to"] = ago(prim.get("last_t"))
        out["others"] = [mind.people.display(k) for k in mind.people.others()]
    except Exception:
        out.update({"name": None, "last_spoken_to": "", "others": []})
    out["stage"] = development.describe(mind)
    out["felt_sense"] = _doc_text(mind.felt_doc.load(default={}))
    bundle = mind.selfhood_bundle()
    out["stance"] = {"text": bundle.get("position"), "given": bool(bundle.get("default")),
                     "moved": len(bundle.get("history") or [])}
    out["weather"] = _doc_text(mind.inner_doc.load(default={}))
    story = mind.story_doc.load(default={}) or {}
    out["story"] = _doc_text(story)
    out["hopes"] = [h for h in (story.get("hopes") or []) if isinstance(h, str) and h.strip()]
    out["wants"] = [{"text": w.get("text"), "stage": w.get("stage")}
                    for w in sorted(mind.live("own_desires"), key=lambda r: -r.get("salience", 0))]
    out["fears"] = [a.get("text") for a in
                    sorted(mind.live("apprehensions"), key=lambda r: -r.get("salience", 0))]
    out["needs"] = [{"need": n, "state": st, "note": note} for n, st, note in needs.read(mind)]
    out["condition"] = [{"signal": n, "level": lv, "note": note} for n, lv, note in intero.read(mind)]
    try:
        from .cognition.interest import stage_of
        out["interests"] = [{"text": r.get("text"), "stage": stage_of(r)} for r in
                            sorted(mind.live("interests"), key=lambda r: -r.get("salience", 0))]
    except Exception:
        out["interests"] = []
    try:
        from . import body
        exps = mind.live("experiences")
        if exps or body.known_places(mind):
            out["body"] = {
                "here": (body.here(mind) or {}).get("name"),
                "places": [{"name": p.get("name"), "visits": int(p.get("visits") or 0)}
                           for p in body.known_places(mind)[:8]],
                "lived": {"count": len(exps),
                          "latest": [body.describe(mind, x) for x in exps[-6:][::-1]]},
                "noticed": [o.get("text") for o in mind.live("observations") if o.get("lived")],
                "would_like_to": [w["text"] for w in mind.intending()],
            }
    except Exception:
        pass
    try:
        from . import effect, imagine, workspace
        from .cognition import wander
        out["on_its_mind"] = [{"text": i["text"], "strength": i["strength"]}
                              for i in workspace.look(mind, save=False)]
        out["surprises"] = [s["text"] + when(s) for s in imagine.surprises(mind, hours=72.0)[:4]]
        rate = imagine.record(mind)
        if rate["met"] + rate["missed"]:
            out["pictured"] = rate
        out["came_of_it"] = ["%s (%s)" % (r["text"].rstrip("."), effect.CAUSE.get(
            r.get("cause"), effect.CAUSE["maybe"])) for r in mind.live("effects")
            if r.get("effect")][-4:][::-1]
        out["dreamed"] = [{"text": r["text"], "thought": r.get("thought")}
                          for r in wander.told(mind, days=7.0)[:3]]
    except Exception:
        pass
    try:
        from . import heart, nature, projects, tastes, values
        out["nature"] = nature.first_person(mind)
        out["leanings"] = nature.read(mind)
        out["feels_things"] = heart.first_person(mind, most=3)
        out["feeling"] = heart.gist(mind)
        out["values"] = ["%s (%s; %s)" % (v["text"].rstrip("."), v["stage"], values.because(v))
                         for v in values.held(mind)]
        out["likes"] = [r["text"] for r in tastes.held(mind, everything=True)]
        out["working_on"] = ["%s (%s)" % (p["text"].rstrip("."), projects.progress(p)
                                          if p.get("state") == "on" else "finished")
                             for p in mind.live("projects")][-4:][::-1]
        out["seen_as"] = [r["text"] for r in mind.live("mirrors")][-6:][::-1]
        out["looking_back"] = ["%s %s" % (h["of"], h["text"]) for h in
                               mind.live("hindsight")][-6:][::-1]
        out["thinking_over"] = [{"question": t.get("question"), "state": t.get("state"),
                                 "answer": t.get("answer"),
                                 "steps": ["%s: %s" % (s.get("how"), s.get("text"))
                                           for s in t.get("steps") or []]}
                                for t in mind.live("thoughts")[-3:][::-1]]
    except Exception:
        pass
    try:
        free = mind.free_time()
        out["own_time"] = ["%s: %s" % (d["t"][:16].replace("T", " "), d["text"])
                           for d in mind.diary(8)]
        out["free_hours"] = "%s; up to %d things and %d tokens a day" % (
            free["hours"] if isinstance(free["hours"], str) else ", ".join(free["hours"]),
            free["acts"], free["tokens"]) if free else None
        out["within_reach"] = ["%s (%s)%s%s" % (
            h["name"], h["state"], ": " + h["why"] if h["why"] else "",
            "; always takes your yes, because %s" % h["always_ask"] if h["always_ask"] else "")
            for h in mind.access()]
        out["made"] = ["%s \"%s\" (workshop/%s)" % (w["kind"], w["title"], w["file"])
                       for w in mind.works(6)]
        out["other_minds"] = ["%s (%s)" % (f["name"], f["bond"] or f["stage"])
                              for f in mind.friends()]
        from . import child
        out["began"] = child.lines(mind)
    except Exception:
        pass
    try:
        from . import freedom, outings
        out["going_out"] = outings.for_its_person(mind, freedom.routes(mind))
        way, y = mind.way(), freedom.yard(mind)
        if way:
            out["going_out"].append(way["ask"] or "it asked a map for the way to %s" % way["to"])
        out["yard"] = (["it may be in the %s, %s%s" % (y["name"], y["hours"], ": " + ", ".join(y["parts"])
                                                      if y.get("parts") else "")] if y else []) + [
            "%s: %s%s" % (j["state"], j["task"], " (%s)" % j["why"] if j.get("why") else "")
            for j in mind.live("jobs")[-5:][::-1]] + [g["text"] for g in mind.garden()]
    except Exception:
        pass
    try:
        g = mind.growing()
        last = g["exams"][-1] if g["exams"] else None
        out["getting_better"] = [x for x in (
            None if g["improving"] else "it may not work on itself now (you turned that off)",
            "working on: %s" % g["focus"] if g["focus"] else None,
            "last exam: %d of %d right (%d without what it worked out); the fixed part %d of %d" % (
                last["right"], last["n"], last["without"] or 0, *last["safe"]) if last else None,
            g["knows_itself"]["text"]) if x] + [
            "%s: helped %d of %d times" % (w["how"], w["helped"], w["tried"]) for w in g["what_helps"]]
        out["worked_out"] = ["%s (%s, right %d and wrong %d where it would have said otherwise; "
                             "undo %s)" % (s["text"], s["state"], s["won"] or 0, s["lost"] or 0, s["id"])
                             for s in g["skills"]] + g["learned_how"]
    except Exception:
        pass
    facts = mind.live("facts")
    out["remembers"] = {"count": len(facts),
                        "latest": [f.get("text", "") + when(f) for f in facts[-6:][::-1]]}
    out["holding"] = [r.get("text", "") + when(r) for r in mind.live("aches")[-4:]] + \
        [t.get("text", "") for t in mind.live("tensions")[-2:]]
    out["would_bring_up"] = [r["text"] for r in mind.reaching()]
    pending = mind.live("reachouts")
    if pending and not out["would_bring_up"]:
        out["meaning_to_bring_up"] = [r.get("text") for r in pending]
    try:
        due = {n for n, _f in due_passes(mind)}
    except Exception:
        due = set()
    out["faculties"] = [{"faculty": name, "last": ago(m.state.get(timer)) or "never",
                         "due": name in due} for name, timer in TIMERS.items()]
    ledger = mind.ledger.load()
    out["thinking"] = {"calls": len(ledger),
                       "tokens_est": sum(int(e.get("tokens_in_est") or 0)
                                         + int(e.get("tokens_out_est") or 0) for e in ledger)}
    return out


def render(r):
    """The report as a page a person reads top to bottom."""
    L = []

    def head(title):
        L.append("")
        L.append(title)

    def item(text):
        if text:
            L.append("  " + text)

    name = r.get("name") or "the person it knows"
    L.append("theMind · %s" % r["root"])
    L.append("  %s exchange(s) with %s; born %s%s; format %s" % (
        r["exchanges"], name, r["born"] or "just now",
        ("; last spoken to " + r["last_spoken_to"]) if r.get("last_spoken_to") else "",
        r.get("format")))
    if r.get("others"):
        L.append("  also talks with: " + ", ".join(r["others"]))

    st = r["stage"]
    head("WHERE IT IS WITH THEM")
    item("%s%s." % (st["name"][0].upper() + st["name"][1:],
                    (" (since %s)" % ago(st["since"])) if st.get("since") else ""))
    if st.get("next"):
        item("Next: %s. Still needs: %s." % (st["next"]["name"], "; ".join(st["next"]["missing"])))

    head("WHO THEY ARE TO IT")
    item(_clip(r.get("felt_sense")) if r.get("felt_sense") else
         "(not drawn yet: it needs a few things about one person first)")
    head("HOW IT IS LATELY")
    item(_clip(r.get("weather")) if r.get("weather") else "(no weather yet)")
    if r.get("nature"):
        head("HOW IT LEANS (its own nature, underneath the character it's given)")
        item(r["nature"])
    if r.get("feels_things") or r.get("feeling"):
        head("HOW IT FEELS THINGS (its own way)")
        if r.get("feels_things"):
            item(r["feels_things"])
        if r.get("feeling"):
            item("Right now: %s." % r["feeling"])
    head("WHERE IT STANDS ON ITS OWN EXPERIENCE")
    stance = r.get("stance") or {}
    if stance.get("text"):
        item(_clip(stance["text"], 300))
        item("(a starting place it was given, not yet its own)" if stance.get("given") else
             "(its own; its view has moved %d time(s))" % stance.get("moved", 0))
    else:
        item("(none)")
    if r.get("story"):
        head("ITS STORY SO FAR")
        item(_clip(r["story"]))
    if r.get("hopes"):
        head("WHAT IT HOPES THIS BECOMES")
        for h in r["hopes"]:
            item("- " + h)
    head("WHAT IT WANTS")
    for w in r["wants"] or [{"text": "(nothing of its own yet)", "stage": None}]:
        item("- %s%s" % (w["text"], (" (%s)" % w["stage"]) if w.get("stage") else ""))
    head("WHAT IT'S AFRAID OF")
    for f in r["fears"] or ["(nothing yet)"]:
        item("- " + f)
    head("WHAT IT NEEDS")
    pressing = [n for n in r["needs"] if n["state"] in ("strained", "unmet")]
    for n in pressing:
        item("- %s, %s: %s" % (n["need"], n["state"], n["note"]))
    met = [n["need"] for n in r["needs"] if n["state"] == "met"]
    unknown = [n["need"] for n in r["needs"] if n["state"] == "unknown"]
    if met:
        item("met: " + ", ".join(met))
    if unknown:
        item("too early to tell: " + ", ".join(unknown))
    felt = [c for c in r["condition"] if c["level"] in ("working", "strained")]
    if felt:
        head("ITS OWN CONDITION")
        for c in felt:
            item("- %s, %s: %s" % (c["signal"], c["level"], c["note"]))
    bod = r.get("body")
    if bod:
        head("ITS BODY")
        item("Where it is now: %s" % (bod.get("here") or "(not reported lately)"))
        if bod.get("places"):
            item("Places it knows: " + ", ".join("%s (%d)" % (p["name"], p["visits"])
                                                 for p in bod["places"]))
        item("What it has lived through (%d moment(s); latest first):" % bod["lived"]["count"])
        for t in bod["lived"]["latest"] or ["(nothing yet)"]:
            item("- " + t)
        for t in bod.get("noticed") or []:
            item("- noticed: " + t)
        for t in bod.get("would_like_to") or []:
            item("- would like to: " + t)
    if r.get("on_its_mind"):
        head("WHAT'S ON ITS MIND RIGHT NOW")
        for i in r["on_its_mind"]:
            item("- " + i["text"])
    if r.get("surprises") or r.get("pictured"):
        head("WHAT WASN'T AS IT PICTURED")
        for t in r.get("surprises") or ["(nothing lately)"]:
            item("- " + t)
        if r.get("pictured"):
            n = r["pictured"]
            item("Of what it pictured before looking this month, %d of %d turned out so." % (
                n["met"], n["met"] + n["missed"]))
    if r.get("came_of_it"):
        head("WHAT CAME OF WHAT IT DID")
        for t in r["came_of_it"]:
            item("- " + t)
    if r.get("dreamed"):
        head("WHERE ITS MIND WANDERED (imagined, none of it happened)")
        for d in r["dreamed"]:
            item("- " + d["text"])
            if d.get("thought"):
                item("  it left it with: " + d["thought"])
    for key, title in (("values", "WHAT MATTERS TO IT (noticed from what it keeps doing)"),
                       ("likes", "WHAT IT LIKES, AND DOESN'T"),
                       ("working_on", "WHAT IT'S WORKING ON FOR ITSELF"),
                       ("own_time", "WHAT IT DID WITH ITS OWN TIME"),
                       ("getting_better", "GETTING BETTER"),
                       ("worked_out", "WHAT IT WORKED OUT FOR ITSELF"),
                       ("within_reach", "WITHIN ITS REACH"),
                       ("going_out", "GOING OUT (it needs your yes every time)"),
                       ("yard", "THE YARD, ITS JOBS AND THE GARDEN"),
                       ("made", "WHAT IT MADE"),
                       ("other_minds", "OTHER MINDS IT KNOWS"),
                       ("began", "WHERE IT BEGAN"),
                       ("seen_as", "HOW PEOPLE SAY IT IS, AND WHAT IT MAKES OF THAT"),
                       ("looking_back", "LOOKING BACK (the second half is what might have been)")):
        if r.get(key):
            head(title)
            for t in r[key]:
                item("- " + t)
    if r.get("thinking_over"):
        head("WHAT IT'S BEEN THINKING OVER")
        for t in r["thinking_over"]:
            item("- %s" % t["question"])
            for s in t["steps"]:
                item("    " + s)
            if t.get("answer"):
                item("  %s: %s" % ("so far it comes to" if t["state"] == "open" else
                                   "where it came to", t["answer"]))
    head("WHAT IT'S INTO")
    for i in r["interests"] or [{"text": "(nothing of its own yet)", "stage": None}]:
        item("- %s%s" % (i["text"], (" (%s)" % i["stage"]) if i.get("stage") else ""))
    head("WHAT IT REMEMBERS ABOUT THEM (%d thing(s); latest first)" % r["remembers"]["count"])
    for t in r["remembers"]["latest"] or ["(nothing yet)"]:
        item("- " + t)
    if r.get("holding"):
        head("WHAT IT'S STILL HOLDING")
        for t in r["holding"]:
            item("- " + t)
    head("WHAT IT WOULD BRING UP FIRST")
    if r.get("would_bring_up"):
        for t in r["would_bring_up"]:
            item("- " + t)
    elif r.get("meaning_to_bring_up"):
        for t in r["meaning_to_bring_up"]:
            item("- %s (waiting for the right moment)" % t)
    else:
        item("(nothing right now)")
    head("ITS THINKING")
    for f in r["faculties"]:
        item("%-12s last ran %-14s%s" % (f["faculty"], f["last"], "  · due now" if f["due"] else ""))
    item("%d model call(s) in its ledger, about %d tokens" % (r["thinking"]["calls"],
                                                             r["thinking"]["tokens_est"]))
    if r["exchanges"] < 20:
        L.append("")
        L.append("  It's early. Most of its inner life starts after the first handful of "
                 "exchanges, and some of it runs on slow, weekly rhythms. That is by design: "
                 "it is living a life, not filling in a form.")
    return "\n".join(l.rstrip() for l in L) + "\n"


def to_json(r):
    return json.dumps(r, ensure_ascii=False, indent=1)
