"""Looking back: what if (v1.27, FORMAT.md 0.24, `hindsight.jsonl`).

"I could have waited until Sam finished talking." Knowing what happened is
memory. Seeing, beside it, what could have happened instead is how a person
does better, and it is where being sorry, or being glad of something, comes
from. When it sleeps on a day, and at the moment it is talked over, this
looks at what went badly, or well, and holds the other way it could have gone:

- **Marked imagined.** The other way never happened, and is never told as if
  it had.
- **It ends.** At most four at once, none longer than two weeks, and each
  ends the first time it does better: "I did it differently this time." Being
  sorry is for doing better, not for carrying.
- **On itself, never on anyone.** It is about what *it* could have done. It
  is never held up to someone, never a reason they should feel anything.
- **Glad, too.** "I'm glad I checked on Sam." "I'm glad I tried the garden
  again."
- **When it goes against what it holds** (values.py), it knows: "that wasn't
  like me."

What it could have done differently with someone is theirs: told only to
them, and gone when they ask it to forget. Mechanical: what happened comes
from its own records.
"""
import re

from .envelope import age_days, ago, make_record, norm_key, now_iso, to_local
from .people import of, owner

MAX_OPEN = 4
DAYS = 14.0
A_DAY = 2

# why -> (the other way it could have gone, what it goes against)
WISHES = {
    "missed": ("I could have said it the moment it was due, even in the middle of something.",
               "word"),
    "worse": ("I could have said less, and just stayed near.", "care"),
    "wrong": ("I could have asked, instead of being so sure.", "honesty"),
    "too soon": ("I could have waited until {n} finished talking.", None),
    "talked over": ("I could have kept it shorter, and left {n} room to talk.", None),
    "failed": ("I could have looked at what was in the way first, or asked for help.", None),
    "couldn't": ("I could have said sooner that I might not manage it.", "word"),
}


def _name(mind, who, no_name="them"):
    return mind.people.display(who) if who or mind.people.primary_name else no_name


def _open(mind):
    return [h for h in mind.live("hindsight") if h.get("feel") == "wish"]


def _keep(mind, feel, why, of_, text, root, who=None, value=None, about=None, heard_by=None):
    key = norm_key(of_, 120)
    from .privacy import _everything
    if why == "missed" and any(root in (h.get("roots") or []) and h.get("why") == why
                               for h in _everything(mind, "hindsight")):
        return None   # the same miss, seen again
    recs = mind.stores["hindsight"].load()
    for h in recs:
        if h.get("feel") == feel and norm_key(h.get("of"), 120) == key and \
                owner(h) == (who or None):   # it happened again: still the one thing
            h.update(last_t=now_iso(), times=int(h.get("times") or 1) + 1)
            mind.stores["hindsight"].rewrite(recs)
            return None
    if feel == "wish" and len(_open(mind)) >= MAX_OPEN:
        oldest = _open(mind)[0]
        mind.stores["hindsight"].retire(oldest["id"], "let go")   # it doesn't carry them all
    fields = {"text": text, "of": of_, "feel": feel, "why": why, "roots": [root] if root else []}
    if feel == "wish":
        fields["imagined"] = True
    if about:
        fields["own"] = True   # its own trying, nobody's words
    for k, v in (("who", who), ("value", value), ("about", about), ("heard_by", heard_by)):
        if v:
            fields[k] = v
    rec = make_record("hs", {"kind": "record", "ref": root or "self"},
                      salience=0.55 if feel == "wish" else 0.45, **fields)
    return rec["id"] if mind.stores["hindsight"].append(rec) else None


def _wish(mind, why, of_, root, who=None, about=None, heard_by=None):
    from . import values
    text, value = WISHES[why]
    if value and not values.holds_kind(mind, value):
        value = None
    return _keep(mind, "wish", why, of_, text.replace("{n}", _name(mind, who)), root, who, value,
                 about, heard_by)


def talked_over(mind, who=None, too_soon=False):
    """Someone was talking while it was. `too_soon`: it had only just
    started, so they hadn't finished; otherwise it went on too long. Once a
    day with each person at most."""
    from . import privacy
    from .body import here
    spot = here(mind)
    if getattr(mind, "readonly", False) or privacy.off_record(mind) or \
            privacy.is_private(mind, spot["name"] if spot else None):
        return None
    if any(h.get("why") in _OVER and age_days(h.get("last_t") or h.get("t")) < 0.5
           for h in of(mind.live("hindsight"), who)):
        return None
    return _wish(mind, "too soon" if too_soon else "talked over",
                 "I started talking before %s had finished." % _name(mind, who, "they") if too_soon
                 else "I was still talking when %s wanted to say something." %
                 _name(mind, who, "they"), None, who)


_OVER = ("too soon", "talked over")


# ── when it sleeps on the day ────────────────────────────────────────────────
def _went(mind, day):
    """What went badly and what went well that day:
    ([(why, of, root, who, about, heard_by)], [(of, text, root, who)])."""
    from .commit import _theirs
    from .lessons import _about
    from .privacy import _everything

    def on(t):
        dt = to_local(t, mind) if t else None
        return bool(dt) and dt.date() == day
    bad, good, asked_by = [], [], {}
    for r in _everything(mind, "commitments"):
        asked_by[r.get("id")] = owner(r)
        missed = r.get("retired") == "missed" and on(r.get("archived_t"))
        if missed or (not r.get("retired") and on(r.get("missed_t"))):
            bad.append(("missed", "I didn't get to \"%s\" in time." % _theirs(r.get("task", "")),
                        r["id"], owner(r), None, r.get("heard_by")))
    failed = {}
    for r in sorted(_everything(mind, "intentions"), key=lambda r: r.get("archived_t") or ""):
        how = r.get("retired")
        if how not in ("done", "failed") or r.get("urgent") or r.get("need"):
            continue
        about = _about(r)
        if how == "failed" and on(r.get("archived_t")):
            if r.get("commitment"):   # what it was asked to do is whoever's asked it
                bad.append(("couldn't", "I couldn't do what I'd said I would: %s." % re.sub(
                    r"^I said I'd ", "", r.get("text", "")).rstrip("."), r["id"],
                    asked_by.get(r["commitment"]), None, None))
            elif r.get("target_kind") != "person":
                bad.append(("failed", "I tried to %s, and couldn't." % about, r["id"], None,
                            about, None))
        elif how == "done" and on(r.get("archived_t")) and failed.get(about.lower()) and \
                r.get("target_kind") != "person" and not r.get("commitment"):
            good.append(("I tried to %s again, and it worked." % about,
                         "I'm glad I tried again.", r["id"], None))
        failed[about.lower()] = how == "failed"
    for r in _everything(mind, "effects"):
        if not on(r.get("followed_t")):
            continue
        if r.get("effect") == "worse" and r.get("act") in ("check", "encourage", "say", "tell"):
            bad.append(("worse", r["text"], r["id"], owner(r), None, None))
        elif r.get("effect") == "better" and r.get("act") == "check":
            good.append((r["text"], "I'm glad I checked on %s." % _name(mind, owner(r)), r["id"],
                         owner(r)))
        elif r.get("effect") == "laughed":
            good.append((r["text"], "I'm glad I said it.", r["id"], owner(r)))
    for r in mind.live("lessons"):
        if r.get("kind") == "correction" and on(r.get("last_t") or r.get("t")):
            bad.append(("wrong", r["text"], r["id"], owner(r), None, r.get("heard_by")))
    return bad, good


def _better(mind, day, bad, counts):
    """What it wished it had done differently and today did: that ends it."""
    today = {b[0] for b in bad}
    done = []
    for h in _open(mind):
        dt = to_local(h.get("t"), mind)
        if dt is None or dt.date() > day:
            continue
        why, ended = h.get("why"), None
        if why == "missed" and counts.get("kept") and "missed" not in today:
            ended = "I kept every reminder"
        elif why == "worse" and counts.get("helped") and "worse" not in today:
            ended = "what I did for them seemed to help"
        elif why in _OVER:   # they talked again, and it let them
            last = to_local(h.get("last_t") or h.get("t"), mind)
            spoke = to_local(mind.people.entry(owner(h)).get("last_t"), mind)
            if spoke is not None and last.date() < day <= spoke.date():
                ended = "we talked, and I let them finish"
        elif why == "couldn't" and counts.get("asked_done") and why not in today:
            ended = "I did what I was asked to"
        elif why == "failed" and h.get("about"):
            from .lessons import outcome_counts
            n = outcome_counts(mind, 1.5).get(h["about"].lower()) or {}
            if n.get("done") and not any(b[4] == h["about"] for b in bad):
                ended = "it worked this time"
        if ended:
            recs = mind.stores["hindsight"].load()
            for r in recs:
                if r["id"] == h["id"]:
                    r["better"] = ended
            mind.stores["hindsight"].rewrite(recs)
            mind.stores["hindsight"].retire(h["id"], "did better")
            done.append(h["id"])
    return done


def look_back(mind, day, counts=None):
    """It slept on a day: what could it have done differently, what is it
    glad of? Returns the ids kept."""
    if getattr(mind, "readonly", False) or not mind.manifest.setting("hindsight", True):
        return []
    from .nature import read
    tidy(mind)
    bad, good = _went(mind, day)
    _better(mind, day, bad, counts or {})
    order = list(WISHES)
    bad.sort(key=lambda b: order.index(b[0]))
    kept = []
    # one that is easily stirred looks longer at what went wrong
    for why, of_, root, who, about, heard_by in bad[:A_DAY if read(mind)["steady"] < 0.6 else 1]:
        kept.append(_wish(mind, why, of_, root, who, about, heard_by))
    for of_, text, root, who in good[-1:]:
        kept.append(_keep(mind, "glad", "well", of_, text, root, who))
    return [k for k in kept if k]


def tidy(mind):
    for h in mind.live("hindsight"):
        if age_days(h.get("t")) > DAYS:
            mind.stores["hindsight"].retire(h["id"], "let go")


# ── using it ─────────────────────────────────────────────────────────────────
def for_want(mind, rec):
    """What it means to do differently this time, for something it wants to
    do that didn't work before, or None."""
    from .lessons import _about
    about = _about(rec)
    return next((h["text"] for h in reversed(_open(mind)) if h.get("about") == about), None)


def lines(mind, who=None, audible=None, everything=False, company=None):
    """What it would do differently, for whom it was with. Asked, what it is
    glad of too. What it tried by itself is anyone's, unless wanting it came
    from what one person said."""
    from .privacy import may_hear
    mine = [h for h in mind.live("hindsight") if age_days(h.get("t")) <= DAYS and
            (may_hear(mind, h, who, company) if h.get("own") else
             owner(h) == (who or None) and (audible is None or audible(h)))]
    out = []
    for h in reversed(mine):
        if h.get("feel") == "wish":
            out.append("- %s (%s) %s%s" % (h["of"], ago(h.get("last_t") or h.get("t")) or "just now", h["text"],
                                           " That wasn't like me." if h.get("value") else ""))
        elif everything:
            out.append("- %s %s" % (h["of"].rstrip(".") + ".", h["text"]))
    return out[:4 if everything else 1]


def did_better(mind, who=None, days=7.0):
    """What it wished it had done differently, and then did."""
    from .privacy import _everything, may_hear
    return [h for h in _everything(mind, "hindsight") if h.get("retired") == "did better"
            and (may_hear(mind, h, who) if h.get("own") else owner(h) == (who or None))
            and age_days(h.get("archived_t")) <= days]
