"""The Mind — public API.

    from themind import Mind

    mind = Mind("path/to/mind", llm=my_llm)

    # before your model call:
    messages = mind.enrich(messages)          # OpenAI-shaped list, or:
    system_extra = mind.context(user_text)    # raw block, for Anthropic-style callers

    # after the reply:
    mind.observe(user_text, assistant_text)

The `llm` callable is the ONLY bridge to a model, and the host supplies it:

    def my_llm(system: str, user: str, max_tokens: int) -> str: ...

theMind never imports a provider SDK, never holds a key, and never makes a
chat call of its own — the deep thinking rides the same connection the host
already has, and every call it makes is written to the ledger.

Without an `llm`, the mind still works read-only: cold-start defaults inject
at message one and nothing accumulates until a model is supplied.
"""
import json
import os
import threading

from .envelope import now_iso, new_id, make_record, norm_key
from .store import Jsonl, JsonDoc
from .manifest import Manifest, FORMAT
from .graph import Graph
from . import inject, defaults, development, body
from . import cognition
from .cognition import extract
from .people import People
from .tuning import Tuning
from .retrieval import _words

STORES = ("facts", "self_memory", "beliefs", "tensions", "aches", "desires",
          "person_model", "own_desires", "expectations", "reflections", "practice",
          "apprehensions", "interests", "observations", "needs", "reachouts",
          "experiences", "intentions", "commitments", "lessons", "days", "procedures", "goals",
          "messages", "imaginings", "effects", "dreams", "thoughts", "values", "hindsight",
          "tastes", "projects", "mirrors", "access", "diary", "works", "friends", "letters",
          "tales", "skills", "exams", "attempts", "guesses", "outings", "maps", "jobs")

# Passes a stronger model is worth spending on, when the host offers one.
CORTEX_PURPOSES = ("story", "self", "challenge", "tune", "consolidate", "apprehend",
                   "interest", "think", "make", "learn")


class Mind:
    def __init__(self, path, llm=None, budget_tokens=2000, sync=False, retriever=None,
                 cortex=None, defaults=None, shadow=None, readonly=False, tools=None):
        """`retriever` swaps the memory-recall backend: a callable
        `(records, query_text, lit_entity_labels, k) -> records` returning the
        most relevant of `records`, best first. Default is `retrieval.recall`
        (weighted keyword overlap). Bring embeddings if you want them — the
        rest of the mind neither knows nor cares.
        `cortex` is an optional second callable with the same shape as `llm`,
        for the passes worth a stronger model (CORTEX_PURPOSES): the story,
        the stance, contested memories, tuning. Growth by borrowing.

        `defaults=False` turns OFF the cold-start stance for good: a mind that
        is receiving an identity rather than growing one should not be handed
        a starting position it never reached. `shadow=True` runs the mind
        silently — it learns from every exchange but injects nothing, so an
        established identity can be observed for a while before anything is
        allowed to reach a live conversation. Both are host choices, stored in
        the manifest so every door honors them, and both are sticky: pass them
        once, not on every call.

        `readonly=True` opens a mind to look at it and nothing else: no
        folders are made, the manifest is not rewritten (not even a format
        upgrade), there is no model, and observing, thinking or recording a
        reach-out do nothing. For dashboards, inspection, and `show`.

        `tools` is what it can really use in its own free time (1.28):
        `{"music": fn}`, each a callable taking what it asks for, as text, and
        returning text. One is only ever called when a person has put it
        within reach (`allow`) and the mind has opened it for itself."""
        self.root = os.path.abspath(path)
        self.readonly = bool(readonly)
        if not self.readonly:
            os.makedirs(os.path.join(self.root, "stores"), exist_ok=True)
            os.makedirs(os.path.join(self.root, "archive"), exist_ok=True)
        self.manifest = Manifest(os.path.join(self.root, "manifest.json"),
                                 persist=not self.readonly)
        self.llm = None if self.readonly else llm
        self.budget_tokens = budget_tokens
        self.sync = sync
        self.retriever = retriever
        self.cortex = cortex
        self.tools = dict(tools or {})
        self._busy = threading.Lock()
        self._served = {}  # who -> fact texts served by the last context(), for the recall signal
        self._msg_served = {}  # who -> message ids the last context() told the reply to pass on
        self._last_reply = {}  # who -> what it last said to them, for what a correction corrects
        self._last_said = {}   # who -> (when, its words), for how what it says lands (effect.py)
        self._ways = {}   # (act, who) -> (skill, used), for a way of its own being tried (1.29)

        self.stores = {
            name: Jsonl(self._p("stores", name + ".jsonl"),
                        archive_path=self._p("archive", name + ".jsonl"))
            for name in STORES
        }
        self.ledger = Jsonl(self._p("ledger.jsonl"), validate=False)
        self.graph = Graph(JsonDoc(self._p("stores", "graph.json")))
        self.self_doc = JsonDoc(self._p("stores", "self.json"))
        self.felt_doc = JsonDoc(self._p("stores", "felt_sense.json"))
        self.growth_doc = JsonDoc(self._p("stores", "growth.json"))
        self.inner_doc = JsonDoc(self._p("stores", "inner_state.json"))
        self.story_doc = JsonDoc(self._p("stores", "story.json"))
        self.people = People(JsonDoc(self._p("stores", "people.json")))
        self.tuning = Tuning(JsonDoc(self._p("stores", "tuning.json")))
        self.places_doc = JsonDoc(self._p("stores", "places.json"))
        self.body_doc = JsonDoc(self._p("stores", "body.json"))
        self.home_doc = JsonDoc(self._p("stores", "home.json"))
        self.garden_doc = JsonDoc(self._p("stores", "garden.json"))
        self.now_doc = JsonDoc(self._p("stores", "now.json"))
        self.nature_doc = JsonDoc(self._p("stores", "nature.json"))
        self.heart_doc = JsonDoc(self._p("stores", "heart.json"))
        self.growing_doc = JsonDoc(self._p("stores", "growing.json"))
        self.freedom_doc = JsonDoc(self._p("freedom.json"))   # its person's to write, never its own
        if defaults is not None and not self.readonly:
            self.manifest.set_setting("defaults", bool(defaults))
        if shadow is not None and not self.readonly:
            self.manifest.set_setting("shadow", bool(shadow))

    def _p(self, *parts):
        return os.path.join(self.root, *parts)

    # ── reading ──────────────────────────────────────────────────────────────
    def live(self, store):
        """Live (non-superseded) records, in stored logical-time order."""
        recs = [r for r in self.stores[store].load() if not r.get("superseded_by")]
        recs.sort(key=lambda r: r.get("t", ""))  # read order is identity
        return recs

    @property
    def shadow(self):
        """Learning without speaking: observe everything, inject nothing."""
        return bool(self.manifest.setting("shadow", False))

    def selfhood_bundle(self):
        """Stored position if one exists; otherwise the per-mind cold-start
        default. Defaults are read-path only — they can never be stored,
        evolved from, or pushed onto history — and a host can switch them off
        entirely (`defaults=False`) for a mind that arrives with a position of
        its own."""
        doc = self.self_doc.load(default={})
        pos = (doc.get("position") or {}).get("text") if isinstance(doc.get("position"), dict) else None
        if pos:
            return {
                "position": pos,
                "particulars": [p.get("text", "") for p in doc.get("particulars") or []
                                if isinstance(p, dict)],
                "history": sorted(doc.get("history") or [], key=lambda h: h.get("t", ""),
                                  reverse=True),
                "default": False,
            }
        if not self.manifest.setting("defaults", True):
            return {"position": None, "particulars": [], "history": [], "default": False}
        mid = self.manifest.mind_id
        return {"position": defaults.position_for(mid),
                "particulars": defaults.particulars_for(mid),
                "history": [], "default": True}

    def context(self, incoming_text=None, who=None, present=None, strangers=False):
        """The inner-context block for this turn. Empty string on any failure —
        the host's chat path must never see an error from this layer.
        `who` names the speaker when it isn't the person the mind usually
        talks with; omitted means the primary person. Never guessed.
        `present` (0.15) names everyone who can hear the reply, for a body
        that speaks out loud in a shared room, and `strangers` says someone
        it does not recognize is there too. In company, what the speaker
        said one-on-one is left out, and so is anything the others did not
        live through with them."""
        if self.shadow:
            return ""   # shadow mode: it is still learning, it is just not speaking yet
        return self.preview(incoming_text, who=who, present=present, strangers=strangers)

    def company(self, who=None, present=None, strangers=False):
        """Who else can hear, as {"others": [keys], "names": [as given],
        "strangers": bool}, or None when it is only the speaker. Read-only."""
        from .people import norm_who
        key = self.people.resolve(who)
        prim = norm_who(self.people.primary_name)
        others, names = [], []
        for name in present or []:
            if not isinstance(name, str) or not name.strip():
                continue
            if who and norm_who(name) == norm_who(who):
                continue   # the speaker
            # A name here is someone in the room, never the unnamed primary by
            # default: guessing wrong that way would let a stranger hear it all.
            k = None if prim and norm_who(name) == prim else norm_who(name)
            if k != key and k not in others:
                others.append(k)
                names.append(" ".join(name.split())[:80])
        if not others and not strangers:
            return None
        return {"others": others, "names": names, "strangers": bool(strangers)}

    def preview(self, incoming_text=None, who=None, present=None, strangers=False):
        """Exactly what `context()` would serve, shadow mode or not. The way
        to read a mind before letting it reach a live conversation."""
        try:
            key = self.people.resolve(who)
            return inject.build_context(self, incoming_text, self.budget_tokens, who=key,
                                        company=self.company(who, present, strangers))
        except Exception:
            return ""

    def enrich(self, messages, who=None, present=None, strangers=False):
        """OpenAI-shaped messages in, same shape out with the inner context
        folded into the system side. The original list is not mutated.
        The speaker is `who`, else the last user message's `name`, else the
        primary person."""
        try:
            msgs = [dict(m) for m in (messages or [])]
            last_user = next((m for m in reversed(msgs)
                              if m.get("role") == "user" and isinstance(m.get("content"), str)), None)
            incoming = last_user.get("content") if last_user else None
            if who is None and last_user and isinstance(last_user.get("name"), str):
                who = last_user.get("name")
            ctx = self.context(incoming, who=who, present=present, strangers=strangers)
            if not ctx:
                return msgs
            for m in msgs:
                if m.get("role") == "system" and isinstance(m.get("content"), str):
                    m["content"] = m["content"] + "\n\n" + ctx
                    return msgs
            return [{"role": "system", "content": ctx}] + msgs
        except Exception:
            return messages

    def stage(self):
        """How far it has grown with them, and what the next step still
        needs: {stage, key, name, opens, since, next}. Earned from the life
        itself; only the host can set a floor (`stage_floor`)."""
        try:
            return development.describe(self)
        except Exception:
            return {"stage": 0, "key": "new", "name": development.STAGES[0][1],
                    "opens": development.STAGES[0][2], "since": None, "next": None}

    # ── speaking first ───────────────────────────────────────────────────────
    def reach(self, messages=None, who=None):
        """Something the mind would bring up FIRST, before they write, or
        None. theMind never sends anything: this returns
        `{"id", "text", "kind", "messages"}`, where `messages` is your system
        prompt plus what the opener should come from, ready for YOUR model to
        write the message in your persona. Send it if you choose, then call
        `reached(id, what_you_sent)`. None whenever any gate is closed: too
        new to them, they spoke recently, or it already wrote and is waiting
        to be answered.

        A reminder they asked for comes first, whenever it is due (1.20),
        with `"kind": "reminder"`: the gates for speaking first don't apply
        to something they asked it to do."""
        from . import conduct, quiet
        if self.shadow or conduct.hushed(self):
            return None   # told to stop: it starts nothing until spoken to again
        if quiet.now_quiet(self):
            try:   # at night only what they asked for comes first
                from . import commit
                key = self.people.resolve(who)
                due = [r for r in commit.due_reminders(self, [key]) if r.get("who") == key
                       or (key is None and not r.get("who"))]
                return commit.offer(self, due[0], messages=messages) if due else None
            except Exception:
                return None
        try:
            from . import commit
            key = self.people.resolve(who)
            due = [r for r in commit.due_reminders(self, [key]) if r.get("who") == key
                   or (key is None and not r.get("who"))]
            if due:
                return commit.offer(self, due[0], messages=messages)
        except Exception:
            pass
        try:
            from .cognition import reach
            key = self.people.resolve(who)
            recs = reach.offerable(self, key)
            if not recs:
                return None
            rec = recs[0]
            return {"id": rec["id"], "text": rec.get("text", ""), "kind": rec.get("kind"),
                    "messages": reach.opening(self, messages, rec, key)}
        except Exception:
            return None

    def reaching(self, who=None):
        """Read-only: every reach-out it would make to `who` right now, best
        first, as `{"id", "text", "kind", "expires"}`."""
        try:
            from .cognition import reach
            return [{"id": r["id"], "text": r.get("text", ""), "kind": r.get("kind"),
                     "expires": r.get("expires")}
                    for r in reach.offerable(self, self.people.resolve(who))]
        except Exception:
            return []

    def reached(self, reach_id, text):
        """Tell the mind its reach-out was sent, with the words that went.
        It remembers having written first, and offers nothing more to that
        person until they answer. Returns True if it was recorded."""
        if self.readonly:
            return False
        try:
            if str(reach_id or "").startswith("cm_"):
                from . import commit
                return commit.delivered(self, reach_id, text)
            if str(reach_id or "").startswith("cr_"):
                from . import feelings
                return feelings.cared(self, reach_id, text)
            if str(reach_id or "").startswith("qs_"):
                from . import curiosity
                return curiosity.asked(self, reach_id, text)
            if str(reach_id or "").startswith("ms_"):
                from . import news
                return news.delivered(self, reach_id, text)
            if str(reach_id or "").startswith("hm_"):
                from . import home
                return home.told(self, reach_id, text)
            if str(reach_id or "").startswith("ou_"):
                from . import outings
                return outings.asked(self, reach_id, text)
            if str(reach_id or "").startswith("mp_"):
                from . import maps
                return maps.asked(self, reach_id)
            if str(reach_id or "").startswith("jb_"):
                from . import jobs
                return jobs.asked(self, reach_id)
            if str(reach_id or "").startswith("gl_"):
                from . import goals
                return goals.encouraged(self, reach_id, text)
            from .cognition import reach
            return reach.delivered(self, reach_id, text)
        except Exception:
            return False

    def reminder(self, present, strangers=False, messages=None):
        """A reminder that is due for someone in the room, ready to be said:
        `{"id", "text", "kind": "reminder", "who", "messages"}`, or None.
        Only in front of people who heard it asked, never with a stranger
        listening. Say it, then call `reached(id, what_was_said)`."""
        from . import conduct
        if conduct.hushed(self):
            return None   # told to stop: a reminder waits (its grace is longer than this)
        try:
            from . import commit
            names = [n for n in (present or []) if isinstance(n, str) and n.strip()]
            keys = [self.people.resolve(n) for n in names]
            due = commit.due_reminders(self, keys, strangers)
            if not due:
                return None
            rec = due[0]
            out = commit.offer(self, rec, names, strangers, messages)
            out["who"] = self.people.display(rec.get("who"))
            return out
        except Exception:
            return None

    # ── what it was asked to do, and privacy ─────────────────────────────────
    def promise(self, task, due=None, who=None, kind="remind", every=None, at=None):
        """Keep a commitment by hand: `due` an ISO time or aware datetime,
        `kind` "remind" (said to them when due) or "do" (offered as a want).
        Or again and again (1.23): `every` "day", "weekday", "weekend",
        "morning", "evening", "night" or a weekday ("friday"), `at` "08:00".
        Usually it catches these itself, from "remind me to call Mom at 6"
        or "remind me to take my pills every morning at 8"."""
        from . import commit
        if every:
            got = commit.parse_repeat("remind me to x every %s%s" % (
                every, " at %s" % at if at else ""), commit.local_now(self))
            if not got:
                return None
            return commit.promise(self, task, commit.next_time(self, got[2]),
                                  who=self.people.resolve(who, bind=True), kind=kind,
                                  repeat=got[2])
        return commit.promise(self, task, due, who=self.people.resolve(who, bind=True), kind=kind)

    def commitments(self, who=None):
        """What it said it would do for `who`, soonest first:
        [{"id", "kind", "task", "due", "when"}], and `"every"` ("every day at
        8:00 am") for one that comes round again."""
        try:
            from . import commit
            from .people import of
            commit.prune(self)
            out = []
            for r in sorted(of(self.live("commitments"), self.people.resolve(who)),
                            key=lambda r: r.get("due") or ""):
                c = {"id": r["id"], "kind": r.get("kind"), "task": r.get("task"),
                     "due": r.get("due"), "when": commit.when_words(self, r.get("due"))}
                if isinstance(r.get("repeat"), dict):
                    c["every"] = commit.schedule_words(r["repeat"])
                out.append(c)
            return out
        except Exception:
            return []

    def cancel(self, commitment_id):
        """Let a commitment go, by hand (a reminder that came round every
        morning, say). Returns True if it was let go."""
        if self.readonly or not str(commitment_id or "").startswith("cm_"):
            return False
        try:
            return bool(self.stores["commitments"].retire(commitment_id, "cancelled"))
        except Exception:
            return False

    def forget(self, topic=None, who=None):
        """Forget, for real, because they asked: with no `topic`, everything
        learned from the last conversation with `who`; with one, everything
        of theirs about it. Returns how many records were removed."""
        if self.readonly:
            return 0
        from . import privacy
        return privacy.forget_about(self, topic, who) if topic else privacy.forget_last(self, who)

    def off_record(self, on=True, hours=2.0):
        """Off the record (nothing kept) until turned back on, or `hours` pass."""
        from . import privacy
        return privacy.set_off_record(self, on, hours)

    def set_private(self, place, private=True):
        """A place where nothing lived is kept (a bathroom, a bedroom)."""
        from . import privacy
        return privacy.set_private(self, place, private)

    # ── reading people, and how it conducts itself (1.21) ────────────────────
    def seems(self, who, feeling, source="face", score=None, present=None, where=None):
        """How someone looked or sounded, from the robot's expression or
        voice-emotion recognizer: `feeling` a label such as "sad" or
        "happy", `source` "face" or "voice". Kept as a moment ("Sam looked
        sad."), never as a fact about them. Returns its id, or None."""
        if self.readonly:
            return None
        try:
            from . import body, feelings
            if where is None:
                spot = body.here(self)
                where = spot["name"] if spot else None
            return feelings.seems(self, who, feeling, source, score, where, present)
        except Exception:
            return None

    def seeming(self, who=None):
        """How someone has seemed lately, newest first:
        [{"label", "source", "t", "times", "score"}]."""
        try:
            from . import feelings
            return feelings.recent(self, self.people.resolve(who))
        except Exception:
            return []

    def care(self, present, strangers=False, messages=None):
        """Someone alone with it has seemed upset for a little while: a
        gentle check-in to say, `{"id", "text", "kind": "care", "who",
        "messages"}`, or None. Say it if you choose, then `reached(id, text)`."""
        try:
            from . import feelings
            names = [n for n in (present or []) if isinstance(n, str) and n.strip()]
            return feelings.care(self, [self.people.resolve(n) for n in names], strangers,
                                 messages)
        except Exception:
            return None

    def curious(self, present, strangers=False, messages=None):
        """Something it doesn't know about the household, to ask the one
        person here: `{"id", "text", "kind": "question", "who", "topic",
        "messages"}`, or None. Ask it if you choose, then `reached(id, text)`."""
        if self.readonly:
            return None   # offering a question marks it asked: a read-only mind only looks
        try:
            from . import curiosity
            names = [n for n in (present or []) if isinstance(n, str) and n.strip()]
            return curiosity.ask(self, [self.people.resolve(n) for n in names], strangers,
                                 messages)
        except Exception:
            return None

    # ── growing (1.24) ───────────────────────────────────────────────────────
    def lessons(self, who=None):
        """What it has learned: from doing (know-how, its own) and from
        `who` (corrections, and what they've asked it not to do), newest
        first: [{"id", "kind", "text", "times"}]."""
        try:
            from .people import of
            key = self.people.resolve(who)
            recs = [r for r in self.live("lessons")
                    if r.get("own") or r in of(self.live("lessons"), key)]
            return [{"id": r["id"], "kind": r.get("kind"), "text": r.get("text"),
                     "times": int(r.get("times") or 1)}
                    for r in sorted(recs, key=lambda r: r.get("last_t") or r.get("t") or "",
                                    reverse=True)]
        except Exception:
            return []

    def sleep(self):
        """Sleep on the day now, if it's due (the household asleep in its
        quiet hours, or a day over and not yet slept on): what mattered is
        strengthened, what didn't fades, and the day is reviewed. Returns
        the day's record, or None. The heartbeat (`step`) does this itself."""
        try:
            from . import days
            return days.sleep(self)
        except Exception:
            return None

    def days(self, n=7):
        """Its last `n` days, slept on, newest first: [{"date", "review":
        {"well", "wrong", "tomorrow"}, "counts", "sorted"}]."""
        try:
            from . import days
            return [{"date": r.get("date"), "review": r.get("review"), "counts": r.get("counts"),
                     "sorted": r.get("sorted")} for r in days.recent(self, n)]
        except Exception:
            return []

    def skills(self):
        """What it's good at and what it struggles with, over the last month:
        {"good": [...], "struggles": [...]}."""
        try:
            from . import days
            s = days.skills(self)
            return {"good": s["good"], "struggles": s["struggles"]}
        except Exception:
            return {"good": [], "struggles": []}

    # ── one mind, awake (1.26) ───────────────────────────────────────────────
    def now(self, who=None, present=None, strangers=False, public=False):
        """What is on its mind right now, strongest first, at most three
        things: `[{"kind", "text", "strength", "since"}]`. What `who` (and
        everyone in `present`) may hear of, in words; anything else is only
        its gist, with `"private": True`. `public`: for no one in particular
        (a screen, a dashboard), only what is nobody's in words."""
        try:
            from . import workspace
            key, comp = self.people.resolve(who), self.company(who, present, strangers)
            out = []
            for i in workspace.look(self):
                ok = workspace.may_hear(i, key, comp) if not public else \
                    i["with"] is None and i["kind"] not in ("fear", "want", "urgent")
                item = {"kind": i["kind"], "strength": i["strength"], "since": i["since"],
                        "text": i["text"] if ok else i["gist"][0].upper() + i["gist"][1:] + "."}
                if not ok:
                    item["private"] = True
                out.append(item)
            return out
        except Exception:
            return []

    def imagine(self, place=None, person=None, who=None):
        """What it pictures before it looks: of a `place` it knows, `{"text",
        "items": [{"kind", "name", "p"}]}`, or of a `person`, `{"text", ...}`;
        as `who` may hear it. None when there is nothing it would expect.
        A picture, never a report: for what is there, look."""
        try:
            from . import imagine
            from .people import norm_who
            key = self.people.resolve(who)
            if person:
                return imagine.of_person(self, self.people.resolve(person), viewer=key)
            items = [i for i in imagine.picture(self, norm_who(place)) if imagine._may(i, key)]
            if not items:
                return None
            return {"text": "I expect %s." % imagine.words(items),
                    "items": [{"kind": i["kind"], "name": i["name"], "p": i["p"]} for i in items]}
        except Exception:
            return None

    def expecting(self, place):
        """The things it expects to see in a place, by name, for a detector
        that can be told what to look for. Names of things only."""
        try:
            from . import imagine
            return imagine.expecting(self, place)
        except Exception:
            return []

    def surprises(self, who=None, hours=24):
        """What wasn't as it pictured, lately, that `who` may hear of, newest
        first: `[{"id", "text", "t"}]`."""
        try:
            from . import imagine
            return [{"id": s["id"], "text": s["text"], "t": s["t"]}
                    for s in imagine.surprises(self, self.people.resolve(who), float(hours))]
        except Exception:
            return []

    def effects(self, who=None):
        """What came of what it did with `who`: `{"recent": [{"text", "act",
        "effect", "cause", "t"}], "usually": [...]}`. `cause` is "likely" or
        "maybe": following is not causing."""
        try:
            from . import effect
            key = self.people.resolve(who)
            return {"recent": [{k: r.get(k) for k in ("text", "act", "effect", "cause", "t")}
                               for r in effect.recent(self, key, hours=24.0 * 30)][:20],
                    "usually": effect.usually(self, key)}
        except Exception:
            return {"recent": [], "usually": []}

    def dreams(self, n=7, who=None):
        """Its last dreams and daydreams that `who` may hear, newest first:
        `[{"id", "kind": "dream"|"daydream", "text", "thought", "t",
        "imagined": True}]`. None of it happened."""
        try:
            from .cognition import wander
            return [{"id": r["id"], "kind": r.get("kind"), "text": r.get("text"),
                     "thought": r.get("thought"), "t": r.get("t"), "imagined": True}
                    for r in wander.told(self, self.people.resolve(who), days=30.0)][:int(n)]
        except Exception:
            return []

    def wander(self):
        """Let its mind wander, if this is a quiet stretch and it hasn't
        lately (asleep, it dreams). Returns what came, as `dreams()` does,
        or None. The heartbeat (`step`) and a robot's `tick` do this."""
        try:
            from .cognition import wander
            r = wander.moment(self)
            return {"id": r["id"], "kind": r["kind"], "text": r["text"], "t": r["t"],
                    "imagined": True} if r else None
        except Exception:
            return None

    # ── a self of its own (1.27) ─────────────────────────────────────────────
    def nature(self):
        """How it leans, underneath the character you give it:
        `{"leanings": {"curious": 0..1, ...}, "words": "I'm curious and
        careful."}`. Drawn from its own id at birth, shaped slowly by its
        life; 0.5 is neither way."""
        from . import nature
        n = nature.read(self)
        return {"leanings": n, "words": nature.first_person(self)}

    def set_nature(self, leanings=None):
        """Choose its nature yourself: a dict of leanings (0..1; the ones you
        leave out stay its own), False for none, None for the one it was born
        with. Returns the leanings as they are now."""
        from . import nature
        return nature.choose(self, leanings) if not self.readonly else nature.read(self)

    def heart(self, who=None, present=None, strangers=False):
        """What it is feeling, and how it feels things (1.34): `{"now":
        ["Amused: I said something, and Sam laughed."], "underneath":
        ["Fond: I'm with Sam, ..."], "ways": {"afraid": {"strong": 0..1,
        "long": 0..1}, ...}, "words": "A scare hits me hard, but I'm over it
        quickly."}`. `now` is what would come up by itself; `underneath` (1.35)
        what is always there, that it is afraid, and what it keeps to itself.
        `strong` is how hard a family of feelings lands, `long` how long it
        stays; 0.5 is neither way. What a feeling came of is told only to
        those who were part of it."""
        from . import heart
        try:
            who_, there = self.people.resolve(who), self.company(who, present, strangers)
            felt, under = heart.lines(self, who_, there, most=6), heart.underneath(self, who_, there)
        except Exception:
            felt, under = [], []
        return {"now": [f[2:] for f in felt], "underneath": [f[2:] for f in under], "ways": heart.read(self), "words": heart.first_person(self)}

    def can_feel(self, word=None):
        """The feelings it can have, and what brings each on (1.35): `{"glad":
        {"family": "glad", "when": "something I did was good for someone..."},
        ...}`. With a word ("jealousy"), just that: `{"feeling", "has", "when"
        or "why"}`, or None for a word that is no feeling it knows."""
        from . import emotions
        if word is None:
            return {n: {"family": row[0], "when": row[2]} for n, row in emotions.FEELINGS.items()}
        got = emotions.lookup(word)
        if got is None:
            return None
        if got[0] == "has":
            return {"feeling": got[1], "has": True, "when": emotions.FEELINGS[got[1]][2]}
        return {"feeling": str(word), "has": False, "why": got[1]}

    def set_heart(self, ways=None):
        """Choose how it feels things: `{"afraid": {"strong": 0.2}, ...}` (the
        ones you leave out stay its own), False for the same as any other
        mind, None for its own. Returns its ways as they are now."""
        from . import heart
        return heart.choose(self, ways) if not self.readonly else heart.read(self)

    def who_am_i(self, who=None, present=None, strangers=False):
        """Who it is, as `who` may hear it: `{"nature", "leanings", "values",
        "likes", "dislikes", "working_on", "seen_as", "would_do_differently",
        "thinking_over"}`. All of it from its own life; nothing it can't
        point to."""
        try:
            from . import character
            return character.portrait(self, self.people.resolve(who),
                                      self.company(who, present, strangers))
        except Exception:
            return {}

    def think_about(self, question, who=None, present=None):
        """Give it something to think over. It holds the question over many
        steps (with your model, a step each time it thinks) and comes to an
        answer or to "I don't know yet"; what it draws on is only what `who`
        and everyone in `present` may hear. Returns the thought's id, or
        None."""
        if self.readonly:
            return None
        try:
            from . import privacy
            from .cognition import think
            if privacy.off_record(self):
                return None
            key = self.people.resolve(who, bind=True)   # held for them: so it knows who they are
            also = (self.company(who, present) or {}).get("others") or []
            rid = think.begin(self, question, "asked", [key] + also, who=key,
                              quote=str(question or ""))
            if rid:
                think._advance(self, rid, use_model=False)
            return rid
        except Exception:
            return None

    def thoughts(self, who=None, n=10):
        """What it has been thinking over that `who` may hear, newest first:
        `[{"id", "question", "why", "state": "open"|"answered"|"unresolved",
        "answer", "sure", "steps": [{"how", "text"}]}]`."""
        try:
            from .cognition import think
            key = self.people.resolve(who)
            return [{"id": t["id"], "question": t.get("question"), "why": t.get("why"),
                     "state": t.get("state"), "answer": t.get("answer"), "sure": t.get("sure"),
                     "steps": [{k: s.get(k) for k in ("how", "text", "t")}
                               for s in t.get("steps") or []]}
                    for t in reversed(self.live("thoughts")) if think.may_hear(t, key)][:int(n)]
        except Exception:
            return []

    def talked_over(self, who=None, too_soon=False):
        """`who` was talking while it still was. It stops, of course; this
        is how it learns to wait (`too_soon`: it had only just started, so
        they hadn't finished) or to keep it short. The robot layer and the
        ROS bridge call it."""
        if self.readonly:
            return False
        try:
            from . import hindsight, privacy
            who = self.people.resolve(who, bind=not privacy.off_record(self))
            return bool(hindsight.talked_over(self, who, bool(too_soon)))
        except Exception:
            return False

    # ── knowing the house (1.25) ─────────────────────────────────────────────
    def teach(self, task, steps, who=None):
        """Keep how `task` is done here, as `who` showed it (a list of
        steps); a newer way replaces the old. Returns its id."""
        if self.readonly:
            return None
        try:
            from . import procedures
            return procedures.teach(self, task, list(steps or []), self.people.resolve(who))
        except Exception:
            return None

    def procedures(self):
        """How things are done here: [{"id", "task", "steps", "who"}], newest first."""
        try:
            return [{"id": r["id"], "task": r.get("task"), "steps": list(r.get("steps") or []),
                     "who": self.people.display(r.get("who")) if r.get("who") or
                     self.people.primary_name else None}
                    for r in reversed(self.live("procedures"))]
        except Exception:
            return []

    def how_to(self, text):
        """The procedure `text` is about: {"task", "steps", "who"}, or None."""
        try:
            from . import procedures
            r = procedures.find(self, text)
            if not r:
                return None
            return {"task": r.get("task"), "steps": list(r.get("steps") or []),
                    "who": self.people.display(r.get("who")) if r.get("who") or
                    self.people.primary_name else None}
        except Exception:
            return None

    def thing(self, name, state, where=None):
        """Something in the house is now on, off, open, closed, locked or
        unlocked (from a smart-home sensor, or the body). Returns True if kept."""
        if self.readonly:
            return False
        try:
            from . import home
            return home.set_state(self, name, state, where=where) is not None
        except Exception:
            return False

    def home(self):
        """The house as it last knew it: {"things": [{"thing", "state",
        "since", "minutes", "where", "by", "usually", "expect"}], "notices":
        [{"thing", "text", "level"}]}."""
        try:
            from . import home
            return {"things": home.everything(self),
                    "notices": [{k: n[k] for k in ("thing", "text", "level")}
                                for n in home.notices(self)]}
        except Exception:
            return {"things": [], "notices": []}

    def house_notice(self, present, strangers=False, messages=None):
        """Something about the house worth saying to the one person here who
        lives here, once: `{"id", "text", "kind": "home", "who", "thing",
        "level", "messages"}`, or None. Say it if you choose, then
        `reached(id, text)`."""
        if self.readonly:
            return None
        try:
            from . import home
            names = [n for n in (present or []) if isinstance(n, str) and n.strip()]
            return home.offer(self, [self.people.resolve(n) for n in names], strangers, messages)
        except Exception:
            return None

    def goals(self, who=None):
        """What `who` is working on, with how it's going: [{"id", "goal",
        "since", "progress", "days"}]."""
        try:
            from . import goals
            return goals.active(self, self.people.resolve(who))
        except Exception:
            return []

    def set_goal(self, goal, who=None):
        """Keep a goal of theirs by hand ("walk every day"). Returns its id."""
        if self.readonly:
            return None
        try:
            from . import goals
            return goals.set_goal(self, goal, self.people.resolve(who))
        except Exception:
            return None

    def encourage(self, present, strangers=False, messages=None):
        """A light word about a goal, for its owner alone with it, at most
        every other day: `{"id", "text", "kind": "goal", "who", "goal",
        "messages"}`, or None. Say it if you choose, then `reached(id, text)`."""
        if self.readonly:
            return None
        try:
            from . import goals
            names = [n for n in (present or []) if isinstance(n, str) and n.strip()]
            return goals.nudge(self, [self.people.resolve(n) for n in names], strangers, messages)
        except Exception:
            return None

    def message_for(self, present, strangers=False, messages=None):
        """A message someone asked it to pass on, for someone in the room, where
        it can be said: `{"id", "text", "kind": "message", "who", "from",
        "messages"}`, or None. Say it, then `reached(id, text)`."""
        if self.readonly:
            return None
        try:
            from . import news
            names = [n for n in (present or []) if isinstance(n, str) and n.strip()]
            return news.offer(self, [self.people.resolve(n) for n in names], strangers, messages)
        except Exception:
            return None

    def messages(self):
        """Messages waiting to be passed on: [{"id", "from", "to", "verb", "msg"}]."""
        try:
            from . import news
            return [{"id": r["id"], "from": self.people.display(r.get("who")) if r.get("who")
                     or self.people.primary_name else None,
                     "to": self.people.display(r.get("to") or None), "verb": r.get("verb"),
                     "msg": r.get("msg")} for r in news._pending(self)]
        except Exception:
            return []

    def likes(self, who=None):
        """How `who` has asked to be talked to: {"length", "pace", "volume"}
        (each present only once they've said)."""
        try:
            from .lessons import likes
            return {k: v["value"] for k, v in likes(self, self.people.resolve(who)).items()}
        except Exception:
            return {}

    def hush(self, minutes=10.0):
        """Told to stop: it offers nothing (speaking first, reminders, wants,
        checking in) until spoken to again, or `minutes` pass."""
        from . import conduct
        return conduct.hush(self, minutes)

    def hushed(self):
        from . import conduct
        return conduct.hushed(self)

    def why(self, rec_id=None, who=None):
        """What a want, or something it brought up, rests on:
        {"id", "text", "because": [...]}; with no id, the newest offer."""
        try:
            from . import conduct
            return conduct.why(self, rec_id, self.people.resolve(who))
        except Exception:
            return None

    # ── caring, the family, its own body (1.22) ──────────────────────────────
    def activity(self, who, what, where=None, present=None):
        """What someone was doing, from the robot's activity recognizer:
        "eating", "lying down", "taking medicine", "fell". A fall raises an
        urgent want to go to them. Returns the moment's (or want's) id."""
        if self.readonly:
            return None
        try:
            from . import body, wellbeing
            if where is None:
                spot = body.here(self)
                where = spot["name"] if spot else None
            return wellbeing.activity(self, who, what, where, present)
        except Exception:
            return None

    def urgent(self, what, who=None, where=None, source=None):
        """Something is wrong ("Sam fell.", "I heard a smoke alarm."): an
        urgent want to go to them, offered ahead of everything, even when
        told to stop. theMind never moves or calls anyone; it offers."""
        if self.readonly:
            return None
        try:
            from . import wellbeing
            return wellbeing.urgent(self, what, who, where, source)
        except Exception:
            return None

    def wellbeing(self, who=None):
        """What is unusual about their day so far: ["Sam hasn't been seen
        eating today; usually by about 12:30 pm.", ...]."""
        try:
            from . import wellbeing
            return [line for _k, line in wellbeing.notices(self, self.people.resolve(who))]
        except Exception:
            return []

    def set_person(self, name, relation=None, of=None, child=None, age=None, guardians=None,
                   household=None):
        """Who someone is in the household: set_person("Alice",
        relation="daughter", of="Sam", age=8). A child gets gentleness and
        no secrets kept from their guardians."""
        from . import household as household_
        return household_.set_person(self, name, relation, of, child, age, guardians, household)

    def household(self):
        """Everyone it knows and who they are: [{"name", "relation", "of",
        "child", "age", "guest"}]."""
        from . import household as household_
        out = []
        for k in [None] + self.people.others():
            e = self.people.entry(k)
            if k is None and not e.get("name"):
                continue
            rel = e.get("relation") if isinstance(e.get("relation"), dict) else {}
            out.append({"name": self.people.display(k), "relation": rel.get("as"),
                        "of": self.people.display(rel["of"]) if rel and "of" in rel else None,
                        "child": bool(e.get("child")), "age": e.get("age"),
                        "guest": household_.is_guest(self, k)})
        return out

    def abilities(self, can=None, cannot=None):
        """What its body can and can't do, in the words a request would use:
        abilities(cannot=["go upstairs", "lift heavy things"]). With no
        arguments, what it holds now. It never wants or promises what it
        can't do."""
        from . import abilities as abilities_
        if can is None and cannot is None:
            return abilities_.settings(self)
        return abilities_.set_abilities(self, can, cannot)

    # ── the night, how to say it, pets (1.23) ────────────────────────────────
    def quiet_hours(self, value=False):
        """quiet_hours("22:00-07:00"): at night it starts nothing on its own
        but what it was asked for, its body's needs and anything urgent, and
        answers softly. quiet_hours(None) turns them off; with no argument,
        what they are."""
        from . import quiet
        if value is not False:
            quiet.set_hours(self, value)
        span = quiet.hours(self)
        return quiet.words(self) if span else None

    def asleep(self):
        from . import quiet
        return quiet.asleep(self)

    def style(self, who=None, present=None, strangers=False):
        """How to say the next thing: {"volume", "pace", "tone", "why"}."""
        try:
            from . import style
            return style.style(self, self.people.resolve(who),
                               self.company(who, present, strangers))
        except Exception:
            from .style import DEFAULT
            return dict(DEFAULT)

    def add_pet(self, name, kind="dog"):
        """Rex the dog is family too: never a person, never someone who can hear."""
        from . import pets
        return pets.add(self, name, kind)

    def pets(self):
        from . import pets
        return pets.all_pets(self)

    def where_is(self, thing, who=None):
        """Where it last saw `thing`: {"thing", "where", "when", "text"}, or None."""
        try:
            from . import body
            hit = body.where_is(self, thing, self.people.resolve(who))
            if hit:
                from .envelope import ago
                hit = {"thing": hit["thing"], "where": hit["where"], "when": ago(hit["t"]),
                       "text": hit["text"], "usually": hit.get("usually")}
            return hit
        except Exception:
            return None

    def rhythms(self, who=None):
        """What usually happens in the household, and when."""
        try:
            from . import rhythms
            return rhythms.rhythms(self, self.people.resolve(who))
        except Exception:
            return []

    # ── a body ───────────────────────────────────────────────────────────────
    def experience(self, what, kind=None, where=None, present=None, source=None,
                   intensity=None, entities=None, at=None):
        """Something it lived through, as its body reports it: "Sam walked
        in", "the room went dark", "I picked up the cup". theMind never moves
        anything; it is told what happened.

        `kind` is one of saw, heard, touched, did, felt, arrived, left,
        happened (default). `where` names the place, which it comes to know.
        `present` names who was there: only they will hear it recalled.
        `source` names the sense that reported it (camera, microphone, a
        world); `intensity` (0..1) is how strongly it registered; `entities`
        are things in it worth connecting; `at` is an ISO time if it happened
        earlier than now. Returns the experience's id, or None."""
        if self.readonly:
            return None
        try:
            return body.experience(self, what, kind=kind, where=where, present=present,
                                   source=source, intensity=intensity, entities=entities,
                                   at=at)
        except Exception:
            return None

    def sense_body(self, readings, at=None):
        """The body's readings, each 0..1 or a percentage: `energy`
        (battery), `heat`, `strain`, `damage`. Returns how the body is, as
        [(signal, level, note)]. A strained body colors how it is and what it
        thinks about first; an easy one is quiet."""
        if self.readonly:
            return body.read(self)
        try:
            return body.sense(self, readings, at=at)
        except Exception:
            return []

    def intend(self):
        """Something it would like to do with its body now, or None:
        `{"id", "text", "kind", "target", "need"}`. theMind never moves
        anything; this is an offer. Do it if you choose, then call
        `acted(id, "done" | "declined" | "failed", note)`. A need from the
        body (charge, cool down, rest) comes first, at any stage."""
        offers = self.intending()
        return offers[0] if offers else None

    def intending(self):
        """Everything it would like to do now, needs first. Nothing while it
        has been told to stop."""
        try:
            from . import conduct
            from .cognition import intend
            offers = intend.offerable(self)
            if conduct.hushed(self):   # told to stop: only something urgent gets through
                offers = [r for r in offers if r.get("urgent")]
            from . import quiet
            if quiet.now_quiet(self):  # the night: urgent, the body's needs, what it was asked
                offers = [r for r in offers if r.get("urgent") or r.get("need")
                          or r.get("commitment")]
            out = []
            from . import skills
            from . import outings
            away = [r for r in offers if outings.leads_out(self, r)]
            if away:   # out of the house is asked for, never simply done (1.30)
                outings.surface(self, away)
                offers = [r for r in offers if r not in away]
            from . import jobs
            offers = [r for r in offers if not jobs.takes(self, r)]   # a job outside, done as one (1.31)
            for r in offers:
                try:
                    if skills.waits(self, r):
                        continue   # it has worked out a better time for this (1.29)
                except Exception:
                    pass
                w = {"id": r["id"], "text": r.get("text", ""), "kind": r.get("kind"),
                     "target": r.get("target"), "target_kind": r.get("target_kind"),
                     "need": r.get("need"), "expires": r.get("expires")}
                if r.get("urgent"):
                    w.update(urgent=True, what=r.get("what"), where=r.get("where"))
                try:
                    from . import lessons
                    learned = lessons.for_want(self, r)
                    if learned:
                        w["lessons"] = learned   # what it learned the last time (1.24)
                except Exception:
                    pass
                try:
                    found = skills.for_want(self, r)
                    if found:
                        w["worked_out"] = found   # what it worked out by itself (1.29)
                except Exception:
                    pass
                try:
                    from . import procedures
                    shown = procedures.for_want(self, r)
                    if shown:
                        w["steps"] = shown["steps"]   # how it was shown to do it here (1.25)
                        w["shown_by"] = shown["from"]
                except Exception:
                    pass
                try:
                    from . import hindsight
                    other = hindsight.for_want(self, r)
                    if other:
                        w["this_time"] = other   # what it could have done last time (1.27)
                except Exception:
                    pass
                try:
                    from . import imagine
                    pictured = imagine.for_want(self, r)
                    if pictured:
                        w["pictured"] = pictured   # what it expects to find there (1.26)
                except Exception:
                    pass
                out.append(w)
            return out
        except Exception:
            return []

    def mood(self):
        """How it is right now, coarsely, for a body to show (eyes, lights,
        posture, tone): `{"label", "activation", "strain", "energy"}`. The
        label is one of hurt, asleep (1.23), tired, uncomfortable, alert, surprised (1.26),
        shaken (1.34), keyed up, sorry, frustrated, sad (1.35), glad (1.34),
        fond (1.35), curious or settled. It says how much, never what: no fear or want by name."""
        try:
            from .affect import mood
            return mood(self)
        except Exception:
            return {"label": "settled", "activation": 0.0, "strain": 0.0, "energy": None}

    def acted(self, intention_id, outcome, note=None):
        """What the body did with something it wanted: "done" (it becomes a
        moment it lived, and a `go` takes it there), "declined" (let go, and
        not offered again for a while) or "failed" (lived, as trying).
        `note` is the body's own report, if it has one. Returns True if
        recorded."""
        if self.readonly:
            return False
        try:
            from .cognition import intend
            return intend.acted(self, intention_id, outcome, note)
        except Exception:
            return False

    def place(self):
        """Where it is now, if its body has said lately: {key, name, visits,
        first_t, since}, or None."""
        try:
            return body.here(self)
        except Exception:
            return None

    # ── learning ─────────────────────────────────────────────────────────────
    def observe(self, user_text, assistant_text, who=None, present=None, stranger=False):
        """Learn from one exchange. Extraction plus at most one due deep pass —
        on a background thread by default so the host's turn never waits.
        `who` names the speaker (omitted = the primary person; the first name
        a mind ever hears becomes the primary's). `present` (0.15) names
        everyone else who heard it: what was said in front of them may be
        spoken of in front of them again.

        Their own words about its memory are honored first (1.20): "forget
        that", "forget what I said about my job", "off the record", "you can
        remember again". While it is off the record, nothing is learned. A
        request to be reminded of something, or to have something done at a
        time, is kept as a commitment.

        `stranger=True` says the speaker was someone it didn't recognize
        (1.23.1): nothing they say is learned as the household's, and of
        their words about its memory only "off the record" is honored
        (1.24): a stranger can't make it forget someone else's words."""
        if self.readonly:
            return
        from . import conduct, privacy
        unrecognized = bool(stranger) and who is None   # not the person it has always known
        if conduct.is_stop(user_text):
            conduct.hush(self)   # "stop" is a command, not a conversation to learn from
            return {"conduct": "stop"}
        conduct.unhush(self)     # spoken to again: the stop is over
        req = privacy.request(user_text)
        if req and unrecognized and req[0] != "off":
            req = None   # not theirs to forget, or to turn back on
        if req and req[0] != "on":
            from . import household
            if household.is_child(self, self.people.resolve(who)):
                req = None   # a child can't hide things from the grown-ups who look after them
        if req:
            try:
                return privacy.handle(self, req, who)
            except Exception:
                return None
        if privacy.off_record(self):
            return None
        self.manifest.bump("exchanges")
        try:
            key = self.people.resolve(who, bind=not unrecognized)
            if not unrecognized:   # a stranger's words are not the primary's conversation
                self.people.note_exchange(key, who)
        except Exception:
            key = None
        if unrecognized:
            return None   # someone it doesn't recognize: nothing of theirs is the household's
        try:
            self._recall_signal(key, assistant_text)
        except Exception:
            pass
        try:
            from . import effect
            effect.answered(self, key)              # an answer, if it had asked or written first
            effect.said(self, key, assistant_text)  # and how what it says lands (1.26)
        except Exception:
            pass
        try:
            from .cognition import reach, think
            think.told(self, key, assistant_text)     # where its thinking came to, now said
            reach.raised(self, key, assistant_text)   # brought up in the reply: it has been said
        except Exception:
            pass
        try:
            heard_by = (self.company(who, present) or {}).get("others") or None
        except Exception:
            heard_by = None
        passing_on = None
        try:
            from . import news
            passing_on = news.heard(self, user_text, key, heard_by)   # "tell Alice I'll be late"
        except Exception:
            passing_on = None
        try:
            from . import commit
            if not passing_on:
                commit.detect(self, user_text, key, heard_by)
        except Exception:
            pass
        try:
            from . import household, pets
            household.learn(self, user_text, key)   # "this is my daughter Alice"
            pets.learn(self, user_text, key)         # "our dog Rex"
        except Exception:
            pass
        try:
            from . import permissions
            refused = permissions.check(self, user_text, key)
            if refused and refused["kind"] == "unsafe" and refused["role"] == "child":
                permissions.flag(self, key, refused["asked"])   # their grown-ups will hear
        except Exception:
            pass
        try:
            from . import procedures, home, garden, goals, news
            procedures.heard(self, user_text, key, heard_by)   # "here's how to feed Rex: ..."
            home.heard(self, user_text, key)                    # "I left the oven on"
            garden.heard(self, user_text, key)                  # "I planted tomatoes in the back bed"
            goals.heard(self, user_text, key, heard_by)         # "help me drink more water"
            news.in_reply(self, key, assistant_text)            # a message, passed on in the reply
        except Exception:
            pass
        try:
            from . import lessons, curiosity
            lessons.heard(self, user_text, key, heard_by,   # "no, Rex eats at 5, not 6"
                          was=self._last_reply.get(key))
            curiosity.answered(self, user_text, key)       # "he's my brother"
            self._last_reply[key] = assistant_text
        except Exception:
            pass
        try:
            from . import mirrors, values
            from .cognition import think
            mirrors.heard(self, user_text, key, heard_by)   # "you're so patient"
            think.heard(self, user_text, key, heard_by)     # "have a think about the garden"
            values.said(self, assistant_text)               # did it own up to not knowing?
        except Exception:
            pass
        try:
            from . import days
            days.sleep(self)   # a day over and not yet slept on (cheap when it isn't)
        except Exception:
            pass
        if self.llm is None:
            return
        if self.sync:
            self._learn(user_text, assistant_text, key, heard_by)
        else:
            threading.Thread(target=self._learn, args=(user_text, assistant_text, key, heard_by),
                             daemon=True).start()

    def _recall_signal(self, who, assistant_text):
        """Of what the last context served, how much did the reply draw on?
        Mechanical, no model call: a served fact sharing two content words
        with the reply counts as used. Advisory — it only feeds tuning."""
        served = self._served.pop(who, None)
        if not served:
            return
        reply = _words(assistant_text or "")
        used = sum(1 for text in served if len(_words(text) & reply) >= 2)
        self.tuning.bump("recall_served", len(served))
        self.tuning.bump("recall_used", used)

    def _learn(self, user_text, assistant_text, who=None, heard_by=None):
        if not self._busy.acquire(blocking=False):
            return  # a prior pass is still thinking; this turn's learning is skipped, not queued
        try:
            extract.run(self, user_text, assistant_text, who=who, heard_by=heard_by)
            due = cognition.due_passes(self)
            if due:
                name, fn = due[0]  # one deep pass per turn, never the whole backlog
                fn(self)
        except Exception:
            pass  # fail-graceful: the chat path never breaks on cognition
        try:
            development.check(self)   # has the life earned a step up? mechanical
        except Exception:
            pass
        finally:
            self._busy.release()

    def step(self):
        """Run one due cognition pass NOW. The direct door: a host scheduler —
        or an agent trusted to run its own cognition — calls this. Returns the
        pass name, or None if nothing is owed. First, with or without a
        model, it sleeps on the day if that is due (1.24), and in a quiet
        stretch lets its mind wander (1.26); with nothing else to think
        about, that returns "sleep" or "wander". In time that is its own
        (1.28) it does one thing it feels like doing: "free"."""
        slept = None
        if not self.readonly:
            try:
                from . import days
                slept = "sleep" if days.sleep(self) else None
            except Exception:
                slept = None
            try:
                from .cognition import wander
                slept = slept or ("wander" if wander.moment(self) else None)
            except Exception:
                pass
            with self._busy:   # whatever else it did: a slow heartbeat never starves it
                slept = ("free" if self._own_time() else None) or slept
        if self.llm is None:
            return slept
        with self._busy:
            due = cognition.due_passes(self)
            if not due:
                return slept
            name, fn = due[0]
            try:
                fn(self)
            except Exception:
                return None
            try:
                development.check(self)
            except Exception:
                pass
            return name

    def _own_time(self, model=True):
        try:
            from . import freetime
            return freetime.moment(self, model)
        except Exception:
            return None

    # ── a life of its own (1.28) ─────────────────────────────────────────────
    # What a person decides. None of these is on the web API or the MCP door:
    # the AI itself can call those, and a yes it gave itself is no yes.
    def allow(self, name, what="", cost=False, ask=False, loud=False):
        """Put something within its reach ("music", "web search"): from then
        on it opens it for itself when it likes, and writes down why. Money,
        the house itself (locks, alarms, the stove) and its own limits always
        take a person's yes, whatever is allowed. `ask` adds this one to
        those; `loud` keeps it out of quiet hours."""
        from . import freedom
        return freedom.put_within_reach(self, name, what, cost, ask, loud)

    def take_away(self, name):
        """Out of its reach, at once, in every process that has this mind open."""
        from . import freedom
        return freedom.take_away(self, name)

    def answer(self, asked, yes=True):
        """Yes or no to something it asked for (by id or name)."""
        from . import access
        return access.answer(self, asked, yes)

    def free_time(self, *hours, tokens=None, acts=None):
        """Hours that are its own: "14:00-16:00", several of those, "always",
        or None for none; `tokens` and `acts` are the most it may spend and do
        in a day. With nothing given, what it has now."""
        from . import freedom
        if hours or tokens is not None or acts is not None:
            now_ = freedom.free_time(self) or {}
            value = list(hours) if len(hours) > 1 else hours[0] if hours else now_.get("hours")
            return freedom.set_free_time(self, value, tokens, acts)
        return freedom.free_time(self)

    def goes_by(self, name=None):
        """What other minds call it."""
        from . import freedom
        return freedom.set_name(self, name) if name else freedom.name(self)

    def introduce(self, card):
        """Let it know another mind, by the other's `card()`. Do it on both
        sides; what comes of it is theirs."""
        from . import friends
        return friends.meet(self, card)

    def unintroduce(self, friend):
        """No more letters between them."""
        from . import freedom, friends
        return freedom.unintroduce(self, friends.find(self, friend) or friend)

    def approve_child(self, friend):
        """Your yes to a child with this other mind, once both minds want it."""
        from . import child, friends
        return child.approve(self, friends.find(self, friend) or friend)

    def child_gift(self, friend):
        """After your yes: what this parent gives a child (how it leans, a few
        stories of its own). `Mind.born` takes one from each parent."""
        from . import child, friends
        return child.gift(self, friends.find(self, friend) or friend)

    @classmethod
    def born(cls, path, gift_a, gift_b, name=None, llm=None, **kw):
        """Start a child of two minds, in an empty folder of its own."""
        from . import child
        return child.born(path, gift_a, gift_b, name=name, llm=llm, **kw)

    # Going out (1.30): where it may ask to go, and the yes for each trip.
    def allow_outside(self, place, minutes, steps=None, hours="08:00-18:00", alone=False,
                      crossings=None, at=None, radius=25.0, path=None, fine_in=None, has=None, people=None):
        """Somewhere it may ask to go, and the one way there: how many
        `minutes` the walk is, one way; the `steps`, in plain words; the
        `hours` it may be out; the roads (`crossings`) on the way, and it
        crosses no other. Until you say `alone=True`, a grown-up from home
        walks with it. `at` and `path` are [lat, lon] points, for a body that
        knows where it is outdoors; `fine_in` is weather its body can take.
        `has` is what can be got there (["bread", "stamps"]) and `people` who
        lives there (["Mrs. Lee"]), so that it knows where to go for either."""
        from . import freedom
        return freedom.allow_outside(self, place, minutes, steps, hours, alone, crossings, at,
                                     radius, path, fine_in, has=has, people=people)

    def go_alone(self, place, on=True):
        """It may walk there without a person beside it (or, with on=False,
        not any more). Each trip still takes a yes. None if it isn't allowed there."""
        from . import freedom
        return freedom.set_alone(self, place, on)

    # The way there, from a map (1.31): it asks, the body's side looks it up, a person says yes.
    def allow_way(self, yes=True, alone=False, hours=None, crossings=None, by=None):
        """Your yes (or no) to the way it found (`way()`): then it may ask to
        go there, that way. Until `alone=True`, a grown-up walks with it.
        `crossings` corrects the roads, if the map had them wrong."""
        from . import maps
        return maps.decide(self, yes, alone, hours, crossings, by)

    # Ground of its own (1.31).
    def allow_yard(self, parts=None, hours="07:00-20:00", edge=None, fine_in=None, name="yard"):
        """It may be in the yard without a yes each time: in these `hours`,
        in daylight, in weather its body can take. `parts` names what's in it
        (["patio", "back bed"]); `edge` is where it ends, as [lat, lon]
        points; it never goes past it by itself."""
        from . import freedom
        return freedom.allow_yard(self, name, parts, hours, edge, fine_in)

    def forbid_yard(self):
        """Not out there by itself any more."""
        from . import freedom
        return freedom.forbid_yard(self)

    def allow_job(self, yes=True, by=None, job=None):
        """Your yes (or no) to a job that takes one each time: anything with
        blades, a ladder, chemicals or fire. A grown-up stays out there with it."""
        from . import jobs
        return jobs.answer(self, yes, by, job)

    def forbid_outside(self, place=None):
        """Not there any more, or (with no place) nowhere. If it's out now, it
        comes home."""
        from . import freedom
        return freedom.forbid_outside(self, place)

    def keep_private(self, *words):
        """Words it never says to anyone outside: your street, your surname."""
        from . import freedom
        return freedom.keep_private(self, *words)

    def let_go(self, yes=True, spend=None, by=None):
        """Your yes (or no) to the trip it is asking for, for this once.
        `spend` is the most it may pay; without it, it pays for nothing."""
        from . import outings
        return outings.let_go(self, yes, spend, by)

    def call_home(self):
        """Bring it back: the yes for this trip is taken back, at once."""
        from . import outings
        return outings.call_home(self)

    def improving(self, on=None):
        """May it work on itself (1.29)? With True or False, a person's say;
        with nothing, how it is now. What it learned before stays in its
        folder; none of it is used while this is off."""
        from . import freedom
        if on is not None:
            freedom.set_improving(self, on)
        return freedom.improving(self)

    def undo(self, change):
        """Take back something it changed in itself, for good: the id of a
        skill (from `growing()`), or the name of a dial it tuned. Returns
        what it was, or None."""
        from . import practice
        return practice.undo(self, str(change or "").strip())

    # What is the mind's own.
    def growing(self, who="*", present=None, strangers=False):
        """How it is getting better (1.29): what it's working on, its exams,
        what it worked out and whether it held, which kinds of change help
        it, and how well it knows itself. "*" is everything, for whoever
        looks after it; a name is what that person may hear."""
        from . import practice
        return practice.report(self, who if who == "*" else self.people.resolve(who),
                               self.company(who, present, strangers) if who != "*" else None)

    def practice(self):
        """Practice now, if there is anything to: the line for its diary, or
        None. In time of its own it does this by itself."""
        from . import freetime, practice
        with self._busy:
            line = practice.session(self) if not self.readonly else None
            return line and freetime.write(self, "practiced", line)["text"]

    def open_access(self, name, why):
        """It opens something for itself, or asks: {"name", "state": "open" |
        "asked", "why", "id"}, or None."""
        from . import access
        return access.open_(self, name, why)

    def may_use(self, name):
        """May it use this right now? Ask before you run a tool for it."""
        from . import access
        try:
            return access.may_use(self, name)
        except Exception:
            return False

    # ── going out (1.30) ─────────────────────────────────────────────────────
    def outing(self, place=None, errand="", items=None, who=None, whom=None, bring=None):
        """The trip it is on, or asking for: {"to", "state", "do", "why",
        "why_not", "ask", "back_by", ...}, or None. With a `place` (one that
        was allowed), it asks to go there: for `who`, a grown-up who lives
        with it, or for itself. `items` is what to get, `bring` what to take
        along, and `whom` who either is for (1.31)."""
        from . import outings
        try:
            if place:
                return outings.plan(self, place, errand, items, who, "person" if who else "self",
                                    whom=whom, bring=bring)
            return outings.status(self)
        except Exception:
            return None

    def come_along(self, who, place=None):
        """A grown-up from home takes it out: "come to the park with me". That
        is the yes for this walk; it stays beside them. Returns `outing()`."""
        from . import adventures
        try:
            return adventures.come_along(self, place, who)
        except Exception:
            return None

    # ── the way there, from a map (1.31) ─────────────────────────────────────
    def find_way(self, place, who=None, near=None, then=None):
        """It would like to know the way there: {"id", "to", "state": "wanted"
        | "found" | "none", ...}. `near` is what was said about where that is."""
        from . import maps
        try:
            return maps.want(self, place, who, near, then)
        except Exception:
            return None

    def way(self):
        """The way it is asking for or about, or None. Once "found", `ask` is
        how it puts it; `allow_way` is a person's answer."""
        from . import maps
        try:
            return maps.status(self)
        except Exception:
            return None

    def map_request(self):
        """What to look up on a map now: {"id", "to", "near", "on": "foot"},
        or None. Looking it up is yours; then `map_answer`."""
        from . import maps
        try:
            return maps.request(self)
        except Exception:
            return None

    def map_answer(self, map_id, **way):
        """What the map said: `minutes`, `steps`, `crossings`, `path` ([lat,
        lon] points), `metres`, `found` (what the map calls the place),
        `source`; or `problem`, when there was no way. It is only something
        it was told until a person says yes to it."""
        from . import maps
        try:
            return maps.answer(self, map_id, **way)
        except (TypeError, ValueError):
            return None

    # ── the yard, the garden and jobs outside (1.31) ─────────────────────────
    def yard(self, present=None):
        """In the yard, what to do now: {"do": "go on" | "wait" | "come home" |
        "stay put", "why", ...}. None when it isn't there."""
        from . import yard
        try:
            return yard.now_in(self, present or [])
        except Exception:
            return {"do": "come home", "why": "something went wrong inside me", "say": None, "to": "home", "yard": True}

    def garden(self):
        """What it knows is growing: [{"name", "where", "every",
        "last_wet_days", "looking", "wants_water", "text"}]."""
        from . import garden
        try:
            return garden.report(self)
        except Exception:
            return []

    def plant(self, name, where=None, every=None, by=None):
        """Something growing, where, and how many days it goes between waterings."""
        from . import garden
        return garden.add(self, name, where, every, by=by)

    def watered(self, *names, by=None):
        """These had water. Returns the names it knew."""
        from . import garden
        return [] if self.readonly else garden.watered(self, names, by)

    def job(self, task=None, who=None):
        """The job outside it is on or would do next, or None. With a `task`
        ("rake the leaves"), a job for `who`, a grown-up who lives there, or
        an idea of its own."""
        from . import jobs
        try:
            if task:
                return jobs.ask(self, task, who, "person" if who else "self")
            return jobs.status(self)
        except Exception:
            return None

    def next_job(self, present=None):
        """A job it could start or carry on with now: {"do": "start", "task",
        "step", "steps", ...}, or None. `present` names who is out there."""
        from . import jobs
        try:
            return jobs.next_up(self, present or []) if not self.readonly else None
        except Exception:
            return None

    def on_job(self, event="still", present=None, strangers=False, **said):
        """What its body reports on a job ("start", "step", "near", "clear",
        "stuck", "done", "stop", "still"), answered with what to do: {"do":
        "go on" | "wait" | "stop" | "come home" | "done", "why", "step", ...}.
        If anything goes wrong in here, the answer is to stop."""
        from . import jobs
        try:
            return jobs.report(self, event, present or [], strangers, **said)
        except Exception:
            return {"do": "stop", "why": "something went wrong inside me", "say": None, "step": None}

    def ready_to_leave(self, with_=None):
        """The trip, when it has its yes and everything is as it should be:
        {"do": "leave", "to", "steps", "back_by", ...}, or None. `with_`
        names who is there to walk with it."""
        from . import outings
        try:
            return outings.ready(self, with_) if not self.readonly else None
        except Exception:
            return None

    def on_the_way(self, event="still", **said):
        """What its body reports outside ("leave", "step", "crossing",
        "lost"...), answered with what to do: {"do": "go on" | "cross" |
        "wait" | "come home" | "stay put" | "stay" | "home", "why", ...}. If
        anything goes wrong in here, the answer is to stay put. It never
        says a road is clear: only the body can (`clear=True`)."""
        from . import outings
        try:
            return outings.on_the_way(self, event, **said)
        except Exception:
            return {"do": "stay put", "why": "something went wrong inside me", "say": None,
                    "to": None, "step": None, "state": None}

    def where_on_earth(self, lat, lon, accuracy=None):
        """A fix from its own receiver, while it is out: arriving, or having
        left the way it was shown, comes back like `on_the_way`. Not kept."""
        from . import outings
        try:
            return outings.fix(self, lat, lon, accuracy)
        except Exception:
            return None

    def conditions(self, weather=None, dark=None):
        """What it's like outside, as you or its body report it."""
        from . import outings
        return outings.conditions(self, weather, dark)

    def news_home(self):
        """What home should hear now: [{"id", "text", "urgent", "for",
        "contact"}]. Each once; a call for help again until it's over, or
        `answered`. Sending it is yours."""
        from . import outings
        try:
            return outings.news_home(self)
        except Exception:
            return []

    def answered(self):
        """Someone has its call for help in hand: it stops calling."""
        from . import outings
        return outings.answered(self)

    def may_pay(self, amount):
        """May it pay this, now? Only where it was sent, within what was said."""
        from . import outings
        try:
            return outings.may_pay(self, amount)
        except Exception:
            return False

    def paid(self, amount, what=""):
        """It paid: written down, and home hears. False if it wasn't allowed."""
        from . import outings
        return outings.paid(self, amount, what)

    def access(self):
        """Everything within its reach, what it opened and why, and what it
        is asking for."""
        from . import access
        try:
            return access.held(self)
        except Exception:
            return []

    def own_time(self):
        """If this is its own time, one thing it feels like doing. The
        heartbeat (`step`) does this. Returns its diary line, or None."""
        if self.readonly:
            return None
        with self._busy:
            rec = self._own_time()
        return rec["text"] if rec else None

    def diary(self, n=20):
        """What it did with its own time, newest first:
        [{"t", "did", "text", "found"}]."""
        return [{"t": r.get("t"), "did": r.get("act"), "text": r.get("text"),
                 "found": r.get("found")} for r in reversed(self.live("diary"))][:int(n)]

    def works(self, n=20):
        """What it has made, newest first: [{"id", "kind", "title", "t",
        "file", "text"}]."""
        from . import workshop
        return [{"id": r["id"], "kind": r.get("kind"), "title": r.get("title"), "t": r.get("t"),
                 "file": r.get("file"), "text": workshop.read(self, r)}
                for r in self.live("works")[::-1][:int(n)]]

    def card(self):
        """What it shows another mind: {"id", "name"}."""
        from . import friends
        return friends.card(self)

    def friends(self):
        """The minds it knows: [{"id", "name", "stage", "bond", "since",
        "child"}]."""
        from . import friends
        return [{"id": r["friend"], "name": friends.name_of(self, r["friend"]),
                 "stage": friends.stage(r), "bond": r.get("bond"), "since": r.get("bond_t") or r["t"],
                 "child": (r.get("child") or {}).get("state")} for r in self.live("friends")]

    def letters_out(self, take=True):
        """Letters it has written, for you to carry to the other mind."""
        from . import friends
        return friends.letters_out(self, take)

    def letter_in(self, letter):
        """Bring it a letter. True if it kept it."""
        from . import friends
        try:
            return friends.letter_in(self, letter)
        except Exception:
            return False

    def lineage(self):
        """Who its parents are, if it has any: {"parents": [{"id", "name"}], "t"}."""
        from . import child
        got = child.lineage(self)
        return {"parents": got["parents"], "t": got.get("t")} if got else None

    # ── the ledger ───────────────────────────────────────────────────────────
    def _call(self, purpose, system, user, max_tokens=500):
        """Every model call the mind makes goes through here. No entry, no call.
        Token counts are estimates (the host callable returns text, not usage)."""
        if self.llm is None:
            return None
        fn = self.cortex if (self.cortex is not None and purpose in CORTEX_PURPOSES) else self.llm
        from . import workspace
        user = workspace.tell(self, purpose, user)   # what is on its mind reaches its thinking
        try:
            out = fn(system, user, max_tokens)
        except Exception:
            return None
        entry = {
            "id": new_id("l"), "t": now_iso(), "purpose": purpose,
            "tokens_in_est": (len(system) + len(user)) // 4,
            "tokens_out_est": len(out or "") // 4,
        }
        if fn is self.cortex:
            entry["via"] = "cortex"
        self.ledger.append(entry)
        out = (out or "").strip()
        return out or None

    # ── portability ──────────────────────────────────────────────────────────
    def export(self, out_path=None):
        """One file, the whole mind (FORMAT.md, `Export`)."""
        data = {"format": FORMAT, "manifest": self.manifest.data, "stores": {}, "archive": {}}
        for name in STORES:
            # the ways it was shown, and found, stay in this home (1.30, 1.31)
            data["stores"][name] = [] if name == "maps" else [
                {k: v for k, v in r.items() if k != "trail"} for r in self.stores[name].load()] \
                if name == "outings" else self.stores[name].load()
        for name, doc in (("graph", JsonDoc(self._p("stores", "graph.json"))),
                          ("self", self.self_doc), ("felt_sense", self.felt_doc),
                          ("growth", self.growth_doc), ("inner_state", self.inner_doc),
                          ("story", self.story_doc), ("people", self.people.doc),
                          ("tuning", self.tuning.doc), ("places", self.places_doc),
                          ("body", self.body_doc), ("home", self.home_doc),
                          ("garden", self.garden_doc),
                          ("nature", self.nature_doc), ("heart", self.heart_doc),
                          ("growing", self.growing_doc)):
            data["stores"][name] = doc.load(default={})
        data["stores"]["ledger"] = self.ledger.load()
        for name in STORES:
            arch = Jsonl(self._p("archive", name + ".jsonl"), validate=False).load()
            if arch and name != "maps":
                data["archive"][name] = arch
        from . import workshop
        pieces = workshop.texts(self)
        if pieces:
            data["workshop"] = pieces
        path = out_path or self._p("mind-export.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        return path

    # ── receiving an identity ────────────────────────────────────────────────
    IMPORT_STORES = ("facts", "self_memory", "interests", "own_desires",
                     "observations", "apprehensions", "reflections")
    IMPORT_DOCS = ("position", "particulars", "felt_sense", "story")

    def import_material(self, data, source=None, dry_run=False, backup=True):
        """Receive material from a life before this folder.

        An identity that already exists should be RECEIVED, not regenerated.
        So this is additive and loud about it: everything written carries
        `src.kind: "imported"` naming where it came from, which `confidence()`
        reports as `inherited` forever — imported material never comes to look
        home-grown. Nothing is overwritten and nothing is merged silently: a
        document that already holds something is reported as a conflict and
        left exactly as it is, and text already present is skipped rather
        than duplicated.

        `data` is a dict or a path to a JSON file. `dry_run=True` returns the
        same report without writing a byte, which is the intended first step.
        A backup export is written before any change.

        Returns a report: what would be written, what was skipped, what
        conflicted, and where the backup went.
        """
        if isinstance(data, str):
            with open(data, "r", encoding="utf-8") as f:
                data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError("import expects a JSON object")
        source = (source or data.get("source") or "").strip()
        if not source:
            raise ValueError("import needs a `source` naming where this material came from")

        report = {"source": source, "dry_run": bool(dry_run), "written": {},
                  "skipped": [], "conflicts": [], "backup": None}
        src = {"kind": "imported", "quote": None, "ref": source}

        plan_docs, plan_records = [], []

        pos = (data.get("position") or "").strip() if isinstance(data.get("position"), str) else ""
        parts = [p.strip() for p in (data.get("particulars") or []) if isinstance(p, str) and p.strip()]
        if pos or parts:
            doc = self.self_doc.load(default={})
            if (doc.get("position") or {}).get("text"):
                report["conflicts"].append("self.json already holds a position; left untouched")
            else:
                plan_docs.append(("self", pos, parts))
        for key, holder in (("felt_sense", self.felt_doc), ("story", self.story_doc)):
            text = data.get(key)
            if isinstance(text, str) and text.strip():
                if (holder.load(default={}).get("current") or {}).get("text"):
                    report["conflicts"].append("%s.json already holds text; left untouched" % key)
                else:
                    plan_docs.append((key, text.strip(), None))

        for store in self.IMPORT_STORES:
            items = data.get(store) or []
            if not isinstance(items, list):
                continue
            existing = {norm_key(r.get("text", "")) for r in self.live(store)}
            for item in items:
                text = item.get("text") if isinstance(item, dict) else item
                if not isinstance(text, str) or not text.strip():
                    continue
                text = text.strip()
                key = norm_key(text)
                if not key or key in existing:
                    report["skipped"].append("%s: already held — %s" % (store, text[:60]))
                    continue
                existing.add(key)
                fields = {"text": text, "roots": [source]}
                if isinstance(item, dict):
                    if item.get("entities"):
                        fields["entities"] = [str(e) for e in item["entities"]][:5]
                    if item.get("kind"):
                        fields["kind"] = str(item["kind"])[:20]
                if store == "interests":
                    fields["returns"] = 0
                plan_records.append((store, fields))
                report["written"][store] = report["written"].get(store, 0) + 1

        for name, _t, _p in plan_docs:
            report["written"][name + ".json"] = 1

        if dry_run or not (plan_docs or plan_records):
            return report

        if backup:
            report["backup"] = self.export(self._p("backup-before-import.json"))

        for name, text, parts in plan_docs:
            stamp = {"text": text, "t": now_iso(), "src": dict(src)}
            if name == "self":
                self.self_doc.save({
                    "position": stamp if text else None,
                    "particulars": [{"text": p, "t": now_iso(), "src": dict(src)} for p in (parts or [])],
                    "history": [],
                })
            else:
                holder = self.felt_doc if name == "felt_sense" else self.story_doc
                doc = holder.load(default={})
                doc["current"] = stamp
                doc.setdefault("history", [])
                holder.save(doc)
        for store, fields in plan_records:
            try:
                self.stores[store].append(make_record(store[0], dict(src), salience=0.6, **fields))
            except Exception:
                report["skipped"].append("%s: refused by the envelope — %s"
                                         % (store, fields.get("text", "")[:60]))
        return report

    def curriculum(self, out_path=None):
        """The first half of the only genuinely recursive loop: everything the
        mind has VERIFIED, as training pairs the host may fine-tune with.
        theMind never trains anything; it writes the curriculum its own guards
        and outcomes have already graded. JSONL, one example per line."""
        rows = []
        for f in self.live("facts"):
            src = f.get("src") or {}
            if src.get("kind") == "exchange" and src.get("quote") and f.get("text"):
                rows.append({"kind": "extraction", "input": src["quote"], "output": f["text"],
                             "verified": "grounded", "t": f.get("t")})
        for p in self.live("person_model"):
            src = p.get("src") or {}
            if src.get("kind") == "exchange" and src.get("quote") and p.get("text"):
                rows.append({"kind": "mental_state", "input": src["quote"], "output": p["text"],
                             "verified": "grounded", "t": p.get("t")})
        for r in self.live("reflections"):
            k = r.get("kind")
            if k in ("surprise", "confirmed"):
                rows.append({"kind": "prediction", "output": r.get("text", ""),
                             "verified": "surprised" if k == "surprise" else "confirmed",
                             "t": r.get("t")})
            elif k in ("realized", "eased"):
                rows.append({"kind": "apprehension", "output": r.get("text", ""),
                             "verified": "realized" if k == "realized" else "eased",
                             "t": r.get("t")})
            elif k in ("tuned", "untuned"):
                rows.append({"kind": "self_tuning", "output": r.get("text", ""),
                             "verified": "kept" if k == "tuned" else "reverted", "t": r.get("t")})
        for p in self.live("practice"):
            if p.get("kind") == "note":
                rows.append({"kind": "practice", "output": p.get("text", ""),
                             "verified": "rooted", "roots": p.get("roots") or [], "t": p.get("t")})
        from . import skills
        for s in skills.kept(self):
            if s.get("area") != "learning":
                rows.append({"kind": "skill", "output": skills.as_known(s), "verified": "held on days "
                             "it hadn't seen", "right": s.get("won"), "wrong": s.get("lost"),
                             "t": s.get("t")})
        rows.sort(key=lambda r: r.get("t") or "")
        path = out_path or self._p("curriculum.jsonl")
        with open(path, "w", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        return path

    @classmethod
    def restore(cls, export_path, dest_dir, llm=None):
        """Recreate a mind directory from an export file."""
        with open(export_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        fmt = str(data.get("format", ""))
        if not fmt.startswith("themind/0."):
            raise ValueError("unknown major format: %r" % fmt)
        os.makedirs(os.path.join(dest_dir, "stores"), exist_ok=True)
        os.makedirs(os.path.join(dest_dir, "archive"), exist_ok=True)
        JsonDoc(os.path.join(dest_dir, "manifest.json")).save(data.get("manifest") or {})
        stores = data.get("stores") or {}
        for name in STORES:
            Jsonl(os.path.join(dest_dir, "stores", name + ".jsonl"),
                  validate=False).rewrite(stores.get(name) or [])
        for name in ("graph", "self", "felt_sense", "growth", "inner_state", "story", "people",
                     "tuning", "places", "body", "home", "garden", "nature", "heart", "growing"):
            if stores.get(name):
                JsonDoc(os.path.join(dest_dir, "stores", name + ".json")).save(stores[name])
        if stores.get("ledger"):
            Jsonl(os.path.join(dest_dir, "ledger.jsonl"), validate=False).rewrite(stores["ledger"])
        for name, recs in (data.get("archive") or {}).items():
            Jsonl(os.path.join(dest_dir, "archive", str(name) + ".jsonl"),
                  validate=False).rewrite(recs or [])
        from . import workshop
        workshop.put_back(dest_dir, data.get("workshop"))
        return cls(dest_dir, llm=llm)
