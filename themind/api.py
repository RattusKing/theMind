"""The web API: the mind over plain HTTP and JSON, for any language on any device (v1.11).

    python3 -m themind.api --mind ./my-mind     # http://127.0.0.1:6464/api

Anything that can send a web request can have a mind now: a JavaScript app,
a game engine, a robot's control loop, a ChatGPT custom GPT (point its
Actions at /api/openapi.json). It is the same server as the MCP door, on
the same port with the same secret, so one process serves an AI platform at
/mcp and everything else at /api, both on one mind.

BORROWED COGNITION, as over MCP. This server holds no model and no key. When
the mind needs to think, the API hands you a TASK: a system prompt, a user
prompt and a token limit. Run it on whatever model you use, then POST the
reply to /api/submit. Every guard still runs here on what comes back, so the
mind stays honest whatever model did the thinking. A mind that was given a
model of its own (mounted by the proxy) thinks for itself and hands you
nothing to do.

Every route answers JSON. Reading the mind never writes to it; nothing here
ever moves a body. See GETTING_STARTED.md for the walk-through.
"""
import threading
import time

from . import __version__
from .cognition import extract
from .envelope import new_id
from .manifest import FORMAT

TASK_TTL = 3600       # a task nobody answered within the hour is let go
MAX_TASKS = 64        # pending extraction tasks held at once; the oldest go first
MAX_EVENTS = 100      # experiences in one request


class APIError(Exception):
    def __init__(self, status, message):
        Exception.__init__(self, message)
        self.status, self.message = status, message


def _text(body, key, limit=4000):
    v = body.get(key)
    return v.strip()[:limit] if isinstance(v, str) else ""


def _names(body, key="present"):
    v = body.get(key)
    if v is None:
        return None
    if not isinstance(v, list):
        raise APIError(400, "%s must be a list of names" % key)
    return [n.strip()[:80] for n in v if isinstance(n, str) and n.strip()][:20]


def _n(body, default, most=50):
    try:
        return max(1, min(most, int(body.get("n") or default)))
    except (TypeError, ValueError):
        return default


class MindAPI:
    """Routes in, (status, JSON-able dict) out. `core` is the MCP door's
    core, whose borrowed-cognition machinery (and open thought) this shares,
    so a thought begun over one door can never be begun twice over the other."""

    def __init__(self, mind, core):
        self.mind = mind
        self.core = core
        self._tasks = {}
        self._lock = threading.Lock()

    # ── dispatch ─────────────────────────────────────────────────────────────
    def handle(self, method, route, body, base_url=""):
        route = "/" + route.strip("/") if route.strip("/") else ""
        body = body if isinstance(body, dict) else {}
        fn = ROUTES.get((method, route))
        if fn is None:
            if any(r == route for _m, r in ROUTES):
                return 405, {"error": "use %s for %s" % (
                    " or ".join(m for m, r in ROUTES if r == route), "/api" + route)}
            return 404, {"error": "no such route: /api%s (GET /api lists them)" % route}
        try:
            return 200, fn(self, body, base_url)
        except APIError as e:
            return e.status, {"error": e.message}
        except Exception as e:
            return 500, {"error": "the mind could not do that: %s" % e}

    # ── reading ──────────────────────────────────────────────────────────────
    def index(self, body, base_url):
        return {"themind": __version__, "format": FORMAT,
                "docs": "https://github.com/RattusKing/theMind/blob/main/GETTING_STARTED.md",
                "openapi": base_url + "/api/openapi.json",
                "routes": ["%s /api%s" % (m, r) for m, r in sorted(ROUTES, key=lambda k: k[1])]}

    def openapi(self, body, base_url):
        return spec(base_url)

    def context(self, body, base_url):
        return {"context": self.mind.context(_text(body, "message") or None,
                                             who=_text(body, "who", 80) or None,
                                             present=_names(body),
                                             strangers=body.get("strangers") is True)}

    def enrich(self, body, base_url):
        msgs = body.get("messages")
        if not isinstance(msgs, list):
            raise APIError(400, "messages must be a list of {role, content}")
        return {"messages": self.mind.enrich(msgs, who=_text(body, "who", 80) or None,
                                             present=_names(body),
                                             strangers=body.get("strangers") is True)}

    def remember(self, body, base_url):
        from .retrieval import recall, recent
        from .people import of
        from .envelope import confidence, ago
        query = _text(body, "query")
        facts = of(self.mind.live("facts"), self.mind.people.resolve(_text(body, "who", 80) or None))
        lit = self.mind.graph.constellation(query) if query else []
        retrieve = self.mind.retriever or recall
        chosen = retrieve(facts, query, lit, 8) if query else recent(facts, 5)
        return {"memories": [{"text": f.get("text", ""), "how": confidence(f),
                              "when": ago(f.get("t"))} for f in chosen]}

    def stage(self, body, base_url):
        return self.mind.stage()

    def show(self, body, base_url):
        from .show import report
        return report(self.mind)

    # ── learning: the exchange, and the thinking it owes ─────────────────────
    def observe(self, body, base_url):
        user_text, reply = _text(body, "user_text"), _text(body, "reply")
        if not user_text:
            raise APIError(400, "user_text is required: what the person said")
        who = _text(body, "who", 80) or None
        present = _names(body)
        own = self.mind.llm is not None
        self.mind.observe(user_text, reply, who=who, present=present)   # whoever does the thinking
        if own:
            return {"task": None, "thinking": "its own model is learning from this"}
        key = self.mind.people.resolve(who)
        heard_by = (self.mind.company(who, present) or {}).get("others") or None
        need = self.core._capture(lambda m: extract.run(m, user_text, reply, who=key,
                                                        heard_by=heard_by))
        if need is None:
            return {"task": None, "thinking": "nothing to remember from this"}
        task = self._task("extract", need, {"user_text": user_text, "reply": reply, "who": key,
                                            "heard_by": heard_by})
        return {"task": task, "thinking": "yours: run the task on your model, then POST "
                                          "the reply to /api/submit"}

    def think(self, body, base_url):
        if self.mind.llm is not None:
            name = self.mind.step()
            return {"task": None, "thought": name}
        from .cognition import due_passes
        did = self.mind.own_time()   # its own hours are its own through this door too (1.28)
        with self.core._lock:
            if self.core._pending is not None:
                name, _fn, need = self.core._pending
                tid = getattr(self.core, "_pending_id", None)
                if tid is None:
                    tid = self.core._pending_id = new_id("t")
                return {"task": self._shape(tid, name, need), "open": True}
            due = due_passes(self.mind)
            if not due:
                return {"task": None, "thought": "free" if did else None,
                        "rest": did or "nothing owed right now"}
            name, fn = due[0]
            need = self.core._capture(fn)
            if need is None:
                return {"task": None, "thought": None,
                        "rest": "the %s pass found nothing to work with yet" % name}
            self.core._pending = (name, fn, need)
            tid = self.core._pending_id = new_id("t")
        return {"task": self._shape(tid, name, need), "open": False}

    def submit(self, body, base_url):
        tid, output = _text(body, "task", 80), _text(body, "output", 20000)
        if not tid:
            raise APIError(400, "task is required: the id of the task you ran")
        with self._lock:
            self._expire()
            held = self._tasks.pop(tid, None)
        if held is not None:
            if not output:
                return {"ok": False, "message": "empty output: nothing changed"}
            d = held["data"]
            stored = self.core._one_shot_run(
                "extract", output,
                lambda: extract.run(self.mind, d["user_text"], d["reply"], who=d["who"],
                                    heard_by=d.get("heard_by")))
            self._grew()
            return {"ok": True, "held": stored or 0,
                    "message": "remembered what held; anything ungrounded was dropped"}
        with self.core._lock:
            if self.core._pending is None or getattr(self.core, "_pending_id", None) != tid:
                raise APIError(404, "no open task %s (it was answered, or it expired)" % tid)
            name, fn, need = self.core._pending
            self.core._pending = None
            self.core._pending_id = None
        if not output:
            return {"ok": False, "message": "empty output: the thought was let go"}
        self.core._one_shot_run(need.purpose, output, lambda: fn(self.mind))
        self._grew()
        return {"ok": True, "thought": name,
                "message": "the %s thinking is part of it now; whatever failed its guards "
                           "was dropped" % name}

    # ── speaking first ───────────────────────────────────────────────────────
    def reach(self, body, base_url):
        msgs = body.get("messages") if isinstance(body.get("messages"), list) else None
        return {"reach": self.mind.reach(msgs, who=_text(body, "who", 80) or None)}

    def reached(self, body, base_url):
        return {"ok": bool(self.mind.reached(_text(body, "id", 80), _text(body, "text")))}

    # ── a body ───────────────────────────────────────────────────────────────
    def experience(self, body, base_url):
        events = body.get("events")
        if isinstance(events, list):
            if len(events) > MAX_EVENTS:
                raise APIError(413, "at most %d events per request" % MAX_EVENTS)
            return {"ids": [self._one(e) if isinstance(e, dict) else None for e in events]}
        return {"id": self._one(body)}

    def _one(self, e):
        what = e.get("text") if isinstance(e.get("text"), str) else e.get("what")
        if not isinstance(what, str) or not what.strip():
            raise APIError(400, "an experience needs text: what happened")
        present = e.get("with", e.get("present"))
        if isinstance(present, str):
            present = [present]
        ents = e.get("entities") if isinstance(e.get("entities"), list) else None
        return self.mind.experience(
            what, kind=e.get("kind"), where=e.get("where") if isinstance(e.get("where"), str)
            else None, present=present if isinstance(present, list) else None,
            source=e.get("source") if isinstance(e.get("source"), str) else None,
            intensity=e.get("intensity"), entities=ents,
            at=e.get("at") if isinstance(e.get("at"), str) else None)

    def body_get(self, body, base_url):
        from . import body as body_
        return {"body": _rows(body_.read(self.mind))}

    def body_post(self, body, base_url):
        readings = body.get("readings") if isinstance(body.get("readings"), dict) else body
        readings = {k: v for k, v in readings.items() if k != "at"}
        return {"body": _rows(self.mind.sense_body(
            readings, at=body.get("at") if isinstance(body.get("at"), str) else None))}

    def intend(self, body, base_url):
        return {"intend": self.mind.intend(), "all": self.mind.intending()}

    def acted(self, body, base_url):
        outcome = _text(body, "outcome", 20).lower()
        if outcome not in ("done", "declined", "failed"):
            raise APIError(400, "outcome must be done, declined or failed")
        return {"ok": bool(self.mind.acted(_text(body, "id", 80), outcome,
                                           _text(body, "note", 400) or None))}

    def mood(self, body, base_url):
        return self.mind.mood()

    def forget(self, body, base_url):
        return {"forgot": self.mind.forget(_text(body, "topic", 200) or None,
                                           who=_text(body, "who", 80) or None)}

    def off_record(self, body, base_url):
        off = body.get("off", True) is not False
        hours = body.get("hours") if isinstance(body.get("hours"), (int, float)) else 2.0
        return {"off_record": self.mind.off_record(off, hours)}

    def private(self, body, base_url):
        place = _text(body, "place", 60)
        if not place:
            raise APIError(400, "place is required")
        return {"private_places": self.mind.set_private(place, body.get("private", True)
                                                        is not False)}

    def where(self, body, base_url):
        thing = _text(body, "thing", 80)
        if not thing:
            raise APIError(400, "thing is required: what to look for")
        return {"where": self.mind.where_is(thing, who=_text(body, "who", 80) or None)}

    def seems(self, body, base_url):
        who, feeling = _text(body, "who", 80), _text(body, "feeling", 40)
        if not who or not feeling:
            raise APIError(400, "who and feeling are required (feeling: a recognizer's label, "
                                "such as sad or happy)")
        source = _text(body, "source", 10) or "face"
        score = body.get("score") if isinstance(body.get("score"), (int, float)) else None
        return {"id": self.mind.seems(who, feeling, source if source in ("face", "voice")
                                      else "face", score)}

    def care(self, body, base_url):
        present = [p for p in (body.get("present") or []) if isinstance(p, str)][:20]
        return {"care": self.mind.care(present, bool(body.get("strangers")))}

    def curious(self, body, base_url):
        present = [p for p in (body.get("present") or []) if isinstance(p, str)][:20]
        return {"question": self.mind.curious(present, bool(body.get("strangers")))}

    def lessons(self, body, base_url):
        return {"lessons": self.mind.lessons(_text(body, "who", 80) or None)}

    def teach(self, body, base_url):
        task = _text(body, "task", 80)
        steps = [" ".join(x.split())[:160] for x in (body.get("steps") or [])
                 if isinstance(x, str) and x.strip()][:10]
        if not task or not steps:
            raise APIError(400, "task and steps (a list of strings) are required")
        return {"id": self.mind.teach(task, steps, _text(body, "who", 80) or None)}

    def procedures(self, body, base_url):
        return {"procedures": self.mind.procedures()}

    def thing(self, body, base_url):
        name, state = _text(body, "thing", 60), _text(body, "state", 20)
        if not name or not state:
            raise APIError(400, "thing and state are required (state: on, off, open, closed, "
                                "locked or unlocked)")
        return {"kept": self.mind.thing(name, state, _text(body, "where", 60) or None)}

    def home(self, body, base_url):
        return self.mind.home()

    def house_notice(self, body, base_url):
        present = [p for p in (body.get("present") or []) if isinstance(p, str)][:20]
        return {"notice": self.mind.house_notice(present, bool(body.get("strangers")))}

    def goals(self, body, base_url):
        return {"goals": self.mind.goals(_text(body, "who", 80) or None)}

    def goal(self, body, base_url):
        g = _text(body, "goal", 100)
        if not g:
            raise APIError(400, "goal is required")
        return {"id": self.mind.set_goal(g, _text(body, "who", 80) or None)}

    def encourage(self, body, base_url):
        present = [p for p in (body.get("present") or []) if isinstance(p, str)][:20]
        return {"encourage": self.mind.encourage(present, bool(body.get("strangers")))}

    def message_for(self, body, base_url):
        present = [p for p in (body.get("present") or []) if isinstance(p, str)][:20]
        return {"message": self.mind.message_for(present, bool(body.get("strangers")))}

    def messages(self, body, base_url):
        return {"messages": self.mind.messages()}

    def likes(self, body, base_url):
        return {"likes": self.mind.likes(_text(body, "who", 80) or None)}

    def days(self, body, base_url):
        try:
            n = max(1, min(60, int(body.get("n") or 7)))
        except (TypeError, ValueError):
            n = 7
        return {"days": self.mind.days(n)}

    def now(self, body, base_url):
        return {"now": self.mind.now(_text(body, "who", 80), _names(body),
                                     bool(body.get("strangers")))}

    def imagine(self, body, base_url):
        who = _text(body, "who", 80)
        return {"pictured": self.mind.imagine(_text(body, "place", 80),
                                              _text(body, "person", 80), who=who),
                "surprises": self.mind.surprises(who)}

    def effects(self, body, base_url):
        return self.mind.effects(_text(body, "who", 80))

    def dreams(self, body, base_url):
        try:
            n = max(1, min(30, int(body.get("n") or 7)))
        except (TypeError, ValueError):
            n = 7
        return {"dreams": self.mind.dreams(n, _text(body, "who", 80))}

    def self_(self, body, base_url):
        return self.mind.who_am_i(_text(body, "who", 80), _names(body),
                                  bool(body.get("strangers")))

    def heart_get(self, body, base_url):
        return self.mind.heart(_text(body, "who", 80), _names(body), bool(body.get("strangers")))

    def heart_post(self, body, base_url):
        if "ways" not in body:
            raise APIError(400, "ways is required: an object of feelings, each with strong and long (0 to "
                                "1), false for the same as any other mind, or null for its own")
        try:
            self.mind.set_heart(body.get("ways"))
        except ValueError as e:
            raise APIError(400, str(e))
        return self.mind.heart()

    def nature_get(self, body, base_url):
        return self.mind.nature()

    def nature_post(self, body, base_url):
        if "leanings" not in body:
            raise APIError(400, "leanings is required: an object of leanings (0 to 1), false for "
                                "none, or null for the ones it was born with")
        try:
            self.mind.set_nature(body.get("leanings"))
        except ValueError as e:
            raise APIError(400, str(e))
        return self.mind.nature()

    def access_get(self, body, base_url):
        return {"access": self.mind.access()}

    def access_post(self, body, base_url):
        name, why = _text(body, "name", 60), _text(body, "why", 200)
        if not name or not why:
            raise APIError(400, "name and why are required")
        return {"access": self.mind.open_access(name, why)}

    def outing_get(self, body, base_url):
        return {"outing": self.mind.outing()}

    def outing_post(self, body, base_url):
        place = _text(body, "place", 60)
        if not place:
            raise APIError(400, "place is required")
        items = body.get("items") if isinstance(body.get("items"), list) else None
        bring = body.get("bring") if isinstance(body.get("bring"), list) else None
        return {"outing": self.mind.outing(place, _text(body, "errand", 120) or "", items,
                                           _text(body, "who", 80) or None,
                                           whom=_text(body, "for", 80) or None, bring=bring)}

    def way_get(self, body, base_url):
        return {"way": self.mind.way()}

    def way_post(self, body, base_url):
        place = _text(body, "place", 60)
        if not place:
            raise APIError(400, "place is required")
        return {"way": self.mind.find_way(place, _text(body, "who", 80) or None,
                                          _text(body, "near", 80) or None)}

    def garden(self, body, base_url):
        return {"garden": self.mind.garden()}

    def job_get(self, body, base_url):
        return {"job": self.mind.job()}

    def job_post(self, body, base_url):
        task = _text(body, "task", 120)
        if not task:
            raise APIError(400, "task is required")
        return {"job": self.mind.job(task, _text(body, "who", 80) or None)}

    def diary(self, body, base_url):
        return {"diary": self.mind.diary(_n(body, 20)), "free_time": self.mind.free_time()}

    def growing(self, body, base_url):
        return self.mind.growing(_text(body, "who", 80), _names(body), bool(body.get("strangers")))

    def works(self, body, base_url):
        return {"works": self.mind.works(_n(body, 10))}

    def friends(self, body, base_url):
        return {"me": self.mind.card(), "friends": self.mind.friends()}

    def letters_get(self, body, base_url):
        return {"letters": self.mind.letters_out()}

    def letters_post(self, body, base_url):
        if not isinstance(body.get("letter"), dict):
            raise APIError(400, "letter is required: one from the other mind's /api/letters")
        return {"kept": self.mind.letter_in(body["letter"])}

    def think_about(self, body, base_url):
        q = _text(body, "question", 240)
        if not q:
            raise APIError(400, "question is required")
        return {"id": self.mind.think_about(q, _text(body, "who", 80), _names(body))}

    def thoughts(self, body, base_url):
        try:
            n = max(1, min(30, int(body.get("n") or 10)))
        except (TypeError, ValueError):
            n = 10
        return {"thoughts": self.mind.thoughts(_text(body, "who", 80), n)}

    def talked_over(self, body, base_url):
        return {"kept": self.mind.talked_over(_text(body, "who", 80), bool(body.get("too_soon")))}

    def skills(self, body, base_url):
        return {"skills": self.mind.skills()}

    def sleep(self, body, base_url):
        rec = self.mind.sleep()
        return {"slept": bool(rec), "date": rec.get("date") if rec else None,
                "review": rec.get("review") if rec else None}

    def hush(self, body, base_url):
        if body.get("stop", True) is False:
            from . import conduct
            conduct.unhush(self.mind)
            return {"hushed": self.mind.hushed()}
        minutes = body.get("minutes") if isinstance(body.get("minutes"), (int, float)) else 10.0
        self.mind.hush(max(0.5, min(240.0, float(minutes))))
        return {"hushed": self.mind.hushed()}

    def why(self, body, base_url):
        return {"why": self.mind.why(_text(body, "id", 80) or None,
                                     who=_text(body, "who", 80) or None)}

    def activity(self, body, base_url):
        who, what = _text(body, "who", 80), _text(body, "activity", 40)
        if not who or not what:
            raise APIError(400, "who and activity are required (eating, lying down, fell, ...)")
        return {"id": self.mind.activity(who, what, where=_text(body, "where", 60) or None)}

    def urgent(self, body, base_url):
        what = _text(body, "what", 200)
        if not what:
            raise APIError(400, "what is required: what is wrong, in plain words")
        return {"id": self.mind.urgent(what, who=_text(body, "who", 80) or None,
                                       where=_text(body, "where", 60) or None, source="api")}

    def wellbeing(self, body, base_url):
        return {"wellbeing": self.mind.wellbeing(_text(body, "who", 80) or None)}

    def person(self, body, base_url):
        name = _text(body, "name", 80)
        if not name:
            raise APIError(400, "name is required")
        age = body.get("age") if isinstance(body.get("age"), int) else None
        child = body.get("child") if isinstance(body.get("child"), bool) else None
        home = body.get("household") if isinstance(body.get("household"), bool) else None
        guardians = [g for g in body.get("guardians") or [] if isinstance(g, str)][:4] \
            if isinstance(body.get("guardians"), list) else None
        self.mind.set_person(name, relation=_text(body, "relation", 30) or None,
                             of=_text(body, "of", 80) or None, child=child, age=age,
                             guardians=guardians, household=home)
        return {"household": self.mind.household()}

    def household(self, body, base_url):
        return {"household": self.mind.household()}

    def abilities(self, body, base_url):
        can = body.get("can") if isinstance(body.get("can"), list) else None
        cannot = body.get("cannot") if isinstance(body.get("cannot"), list) else None
        if can is None and cannot is None:
            return {"abilities": self.mind.abilities()}
        return {"abilities": self.mind.abilities(
            can=[c for c in can if isinstance(c, str)] if can is not None else None,
            cannot=[c for c in cannot if isinstance(c, str)] if cannot is not None else None)}

    def quiet_hours_get(self, body, base_url):
        return {"quiet_hours": self.mind.quiet_hours(), "asleep": self.mind.asleep()}

    def quiet_hours(self, body, base_url):
        if "hours" in body:
            v = body.get("hours")
            self.mind.quiet_hours(v if isinstance(v, str) and v.strip() else None)
        return self.quiet_hours_get(body, base_url)

    def style(self, body, base_url):
        return {"style": self.mind.style(_text(body, "who", 80) or None)}

    def pet(self, body, base_url):
        name = _text(body, "name", 40)
        if not name:
            raise APIError(400, "name is required (and kind: dog, cat, ...)")
        return {"pets": self.mind.add_pet(name, _text(body, "kind", 20) or "dog")}

    def pets(self, body, base_url):
        return {"pets": self.mind.pets()}

    def rhythms(self, body, base_url):
        return {"rhythms": self.mind.rhythms()}

    def commitments(self, body, base_url):
        return {"commitments": self.mind.commitments(_text(body, "who", 80) or None)}

    def promise(self, body, base_url):
        task, due = _text(body, "task", 200), _text(body, "due", 40)
        kind = _text(body, "kind", 10) or "remind"
        every, at = _text(body, "every", 20) or None, _text(body, "at", 10) or None
        if not task or not (due or every) or kind not in ("remind", "do"):
            raise APIError(400, "task and due (ISO time) or every (day, weekday, friday...) are "
                                "required; kind is remind or do")
        rid = self.mind.promise(task, due or None, who=_text(body, "who", 80) or None, kind=kind,
                                every=every, at=at)
        if not rid:
            raise APIError(400, "due must be an ISO time like 2026-12-05T18:00:00Z, or every a "
                                "day, weekday, weekend, morning, evening, night or a weekday "
                                "name, with at like 08:00")
        return {"id": rid}

    def cancel(self, body, base_url):
        rid = _text(body, "id", 40)
        if not rid:
            raise APIError(400, "id (a commitment's) is required")
        return {"cancelled": self.mind.cancel(rid)}

    def place(self, body, base_url):
        from . import body as body_
        return {"place": self.mind.place(),
                "known": [{"name": p.get("name"), "visits": int(p.get("visits") or 0),
                           "first": p.get("first_t")} for p in body_.known_places(self.mind)]}

    # ── tasks ────────────────────────────────────────────────────────────────
    def _task(self, kind, need, data):
        tid = new_id("t")
        with self._lock:
            self._expire()
            while len(self._tasks) >= MAX_TASKS:
                oldest = min(self._tasks, key=lambda k: self._tasks[k]["made"])
                self._tasks.pop(oldest, None)
            self._tasks[tid] = {"kind": kind, "made": time.time(), "data": data}
        return self._shape(tid, kind, need)

    def _shape(self, tid, name, need):
        return {"id": tid, "purpose": name, "system": need.system, "user": need.user,
                "max_tokens": need.max_tokens}

    def _expire(self):
        now = time.time()
        for k in [k for k, v in self._tasks.items() if now - v["made"] > TASK_TTL]:
            self._tasks.pop(k, None)

    def _grew(self):
        try:
            from . import development
            development.check(self.mind)
        except Exception:
            pass


def _rows(rows):
    return [{"signal": n.replace("body ", "", 1), "level": lv, "note": note}
            for n, lv, note in rows]


ROUTES = {
    ("GET", ""): MindAPI.index,
    ("GET", "/openapi.json"): MindAPI.openapi,
    ("POST", "/context"): MindAPI.context,
    ("POST", "/enrich"): MindAPI.enrich,
    ("POST", "/remember"): MindAPI.remember,
    ("GET", "/stage"): MindAPI.stage,
    ("GET", "/show"): MindAPI.show,
    ("POST", "/observe"): MindAPI.observe,
    ("POST", "/think"): MindAPI.think,
    ("POST", "/submit"): MindAPI.submit,
    ("POST", "/reach"): MindAPI.reach,
    ("POST", "/reached"): MindAPI.reached,
    ("POST", "/experience"): MindAPI.experience,
    ("GET", "/body"): MindAPI.body_get,
    ("POST", "/body"): MindAPI.body_post,
    ("GET", "/place"): MindAPI.place,
    ("GET", "/intend"): MindAPI.intend,
    ("GET", "/mood"): MindAPI.mood,
    ("POST", "/forget"): MindAPI.forget,
    ("POST", "/off_record"): MindAPI.off_record,
    ("POST", "/private"): MindAPI.private,
    ("POST", "/where"): MindAPI.where,
    ("GET", "/rhythms"): MindAPI.rhythms,
    ("GET", "/commitments"): MindAPI.commitments,
    ("POST", "/promise"): MindAPI.promise,
    ("POST", "/cancel"): MindAPI.cancel,
    ("POST", "/curious"): MindAPI.curious,
    ("GET", "/lessons"): MindAPI.lessons,
    ("GET", "/days"): MindAPI.days,
    ("GET", "/now"): MindAPI.now,
    ("GET", "/imagine"): MindAPI.imagine,
    ("GET", "/effects"): MindAPI.effects,
    ("GET", "/dreams"): MindAPI.dreams,
    ("GET", "/self"): MindAPI.self_,
    ("GET", "/nature"): MindAPI.nature_get,
    ("POST", "/nature"): MindAPI.nature_post,
    ("GET", "/heart"): MindAPI.heart_get,
    ("POST", "/heart"): MindAPI.heart_post,
    ("POST", "/think_about"): MindAPI.think_about,
    ("GET", "/access"): MindAPI.access_get,
    ("POST", "/access"): MindAPI.access_post,
    ("GET", "/outing"): MindAPI.outing_get,
    ("POST", "/outing"): MindAPI.outing_post,
    ("GET", "/way"): MindAPI.way_get,
    ("POST", "/way"): MindAPI.way_post,
    ("GET", "/garden"): MindAPI.garden,
    ("GET", "/job"): MindAPI.job_get,
    ("POST", "/job"): MindAPI.job_post,
    ("GET", "/diary"): MindAPI.diary,
    ("GET", "/growing"): MindAPI.growing,
    ("GET", "/works"): MindAPI.works,
    ("GET", "/friends"): MindAPI.friends,
    ("GET", "/letters"): MindAPI.letters_get,
    ("POST", "/letters"): MindAPI.letters_post,
    ("GET", "/thoughts"): MindAPI.thoughts,
    ("POST", "/talked_over"): MindAPI.talked_over,
    ("GET", "/skills"): MindAPI.skills,
    ("POST", "/sleep"): MindAPI.sleep,
    ("POST", "/teach"): MindAPI.teach,
    ("GET", "/procedures"): MindAPI.procedures,
    ("POST", "/thing"): MindAPI.thing,
    ("GET", "/home"): MindAPI.home,
    ("POST", "/house_notice"): MindAPI.house_notice,
    ("GET", "/goals"): MindAPI.goals,
    ("POST", "/goal"): MindAPI.goal,
    ("POST", "/encourage"): MindAPI.encourage,
    ("POST", "/message_for"): MindAPI.message_for,
    ("GET", "/messages"): MindAPI.messages,
    ("GET", "/likes"): MindAPI.likes,
    ("POST", "/seems"): MindAPI.seems,
    ("POST", "/care"): MindAPI.care,
    ("POST", "/hush"): MindAPI.hush,
    ("POST", "/why"): MindAPI.why,
    ("POST", "/activity"): MindAPI.activity,
    ("POST", "/urgent"): MindAPI.urgent,
    ("GET", "/wellbeing"): MindAPI.wellbeing,
    ("POST", "/person"): MindAPI.person,
    ("GET", "/household"): MindAPI.household,
    ("POST", "/abilities"): MindAPI.abilities,
    ("POST", "/quiet_hours"): MindAPI.quiet_hours,
    ("GET", "/quiet_hours"): MindAPI.quiet_hours_get,
    ("GET", "/style"): MindAPI.style,
    ("POST", "/pet"): MindAPI.pet,
    ("GET", "/pets"): MindAPI.pets,
    ("GET", "/abilities"): MindAPI.abilities,
    ("POST", "/acted"): MindAPI.acted,
}

PUBLIC = {("GET", "/openapi.json")}   # the description of the API holds nothing of the mind


# ── the description, for code generators and ChatGPT custom GPT Actions ──────
def _obj(props, required=()):
    out = {"type": "object", "properties": props}
    if required:
        out["required"] = list(required)
    return out


_S = {"type": "string"}
_WHO = {"type": "string", "description": "who is speaking, by name, only if it is not the "
                                         "person the mind usually talks with. Never guessed."}
_PRESENT = {"type": "array", "items": {"type": "string"},
            "description": "everyone who can hear, by name, when the reply is spoken out loud "
                           "in a shared room: what the speaker said one-on-one stays out"}
_STRANGERS = {"type": "boolean", "description": "someone it does not recognize can hear too"}
_TASK = _obj({"id": _S, "purpose": _S, "system": _S, "user": _S,
              "max_tokens": {"type": "integer"}})
_TASK_OUT = _obj({"task": {"anyOf": [_TASK, {"type": "null"}],
                           "description": "thinking for your model to do, or null"},
                  "thinking": _S, "thought": _S, "rest": _S, "open": {"type": "boolean"}})


def _op(op_id, summary, req=None, res=None, method="post", params=()):
    out = {"operationId": op_id, "summary": summary,
           "responses": {"200": {"description": "OK", "content": {
               "application/json": {"schema": res or {"type": "object"}}}}}}
    if req is not None and method == "post":
        out["requestBody"] = {"required": True, "content": {"application/json": {"schema": req}}}
    if params:
        out["parameters"] = [{"name": n, "in": "query", "required": False, "schema": schema}
                             for n, schema in params]
    return out


def spec(base_url=""):
    """OpenAPI 3.1 for this API. `base_url` becomes the server address."""
    exp = _obj({"text": _S, "kind": {"type": "string", "enum": [
        "saw", "heard", "touched", "did", "felt", "arrived", "left", "happened"]},
        "where": {"type": "string", "description": "the place it happened"},
        "with": {"type": "array", "items": _S, "description": "who was there"},
        "source": {"type": "string", "description": "the sense that reported it"},
        "intensity": {"type": "number", "minimum": 0, "maximum": 1},
        "entities": {"type": "array", "items": _S},
        "at": {"type": "string", "description": "ISO time, if earlier than now"}}, ["text"])
    readings = {k: {"type": "number", "description": d} for k, d in (
        ("energy", "battery or charge, 0..1 or a percentage"),
        ("heat", "how hot, 0..1 of its limit"),
        ("strain", "mechanical load, 0..1 of its limit"),
        ("damage", "how damaged, 0..1"))}
    body_out = _obj({"body": {"type": "array", "items": _obj(
        {"signal": _S, "level": _S, "note": _S})}})
    paths = {
        "/api": {"get": _op("index", "What this API offers", method="get")},
        "/api/context": {"post": _op(
            "getInnerContext", "The mind's inner context for this turn, to add to your "
            "system prompt", _obj({"message": _S, "who": _WHO, "present": _PRESENT,
                                   "strangers": _STRANGERS}), _obj({"context": _S}))},
        "/api/enrich": {"post": _op(
            "enrichMessages", "OpenAI-shaped messages in, the same with the inner context "
            "folded into the system side",
            _obj({"messages": {"type": "array", "items": {"type": "object"}}, "who": _WHO,
                  "present": _PRESENT, "strangers": _STRANGERS}, ["messages"]))},
        "/api/remember": {"post": _op(
            "remember", "What it remembers about the person, most relevant first",
            _obj({"query": _S, "who": _WHO}))},
        "/api/observe": {"post": _op(
            "observeExchange", "Tell the mind about an exchange. Returns a task for your "
            "model: the act of remembering it", _obj({"user_text": _S, "reply": _S,
                                                      "who": _WHO, "present": _PRESENT},
                                                     ["user_text"]),
            _TASK_OUT)},
        "/api/think": {"post": _op(
            "think", "A quiet moment: returns thinking the mind owes itself, as a task, or "
            "null", _obj({}), _TASK_OUT)},
        "/api/submit": {"post": _op(
            "submitTask", "Your model's reply to a task. Its guards run here",
            _obj({"task": _S, "output": _S}, ["task", "output"]))},
        "/api/reach": {"post": _op(
            "reachOut", "Something it would bring up first, before they write, or null",
            _obj({"messages": {"type": "array", "items": {"type": "object"}}, "who": _WHO}))},
        "/api/reached": {"post": _op(
            "reachedOut", "You sent what reach offered: record it",
            _obj({"id": _S, "text": _S}, ["id", "text"]))},
        "/api/experience": {"post": _op(
            "recordExperience", "Something it lived through, as its body or world reported "
            "it. One experience, or {events: [...]}", {"anyOf": [
                exp, _obj({"events": {"type": "array", "items": exp}}, ["events"])]})},
        "/api/body": {
            "get": _op("getBody", "How its body is", method="get", res=body_out),
            "post": _op("senseBody", "The body's readings", _obj(readings), body_out)},
        "/api/place": {"get": _op("getPlace", "Where it is, and every place it knows",
                                  method="get")},
        "/api/forget": {"post": _op(
            "forget", "Forget for real, because they asked: with no topic, what was learned "
            "from the last conversation with them; with one, everything of theirs about it",
            _obj({"topic": _S, "who": _WHO}))},
        "/api/off_record": {"post": _op(
            "offRecord", "Off the record (nothing kept) until turned back on or hours pass",
            _obj({"off": {"type": "boolean"}, "hours": {"type": "number"}}))},
        "/api/private": {"post": _op(
            "setPrivate", "Mark a place private: nothing lived there is kept",
            _obj({"place": _S, "private": {"type": "boolean"}}, ["place"]))},
        "/api/where": {"post": _op(
            "whereIs", "Where it last saw a thing, and when",
            _obj({"thing": _S, "who": _WHO}, ["thing"]))},
        "/api/rhythms": {"get": _op("getRhythms", "What usually happens in the household, "
                                    "and when", method="get")},
        "/api/commitments": {"get": _op("getCommitments", "What it said it would do, soonest "
                                        "first", method="get")},
        "/api/promise": {"post": _op(
            "promise", "Keep a commitment by hand: a reminder (said when due) or something to "
            "do (offered as a want when due); once at due, or again and again with every "
            "(day, weekday, weekend, morning, evening, night, friday...) and at (08:00)",
            _obj({"task": _S, "due": _S, "who": _WHO, "every": _S, "at": _S,
                  "kind": {"type": "string", "enum": ["remind", "do"]}}, ["task"]))},
        "/api/cancel": {"post": _op("cancel", "Let a commitment go, by its id",
                                    _obj({"id": _S}, ["id"]))},
        "/api/seems": {"post": _op(
            "seems", "How someone looked or sounded, from an expression or voice-emotion "
            "recognizer: kept as a moment, never as a fact about them",
            _obj({"who": _S, "feeling": _S, "score": {"type": "number"},
                  "source": {"type": "string", "enum": ["face", "voice"]}},
                 ["who", "feeling"]))},
        "/api/care": {"post": _op(
            "care", "A gentle check-in to say to the one person present who has seemed upset "
            "for a little while, or null",
            _obj({"present": {"type": "array", "items": _S}, "strangers": {"type": "boolean"}},
                 ["present"]))},
        "/api/curious": {"post": _op(
            "curious", "Something it doesn't know about the household, to ask the one person "
            "present who lives here, or null",
            _obj({"present": {"type": "array", "items": _S}, "strangers": {"type": "boolean"}},
                 ["present"]))},
        "/api/lessons": {"get": _op("getLessons", "What it has learned: know-how from doing, "
                                    "and corrections and preferences from who", method="get")},
        "/api/days": {"get": _op("getDays", "Its last days, slept on and reviewed: what went "
                                 "well, what it got wrong, one thing for tomorrow",
                                 method="get")},
        "/api/now": {"get": _op("getNow", "What is on its mind right now, at most three things, "
                                "as `who` may hear it", method="get",
                                params=(("who", _WHO), ("present", _PRESENT),
                                        ("strangers", _STRANGERS)))},
        "/api/imagine": {"get": _op("getImagine", "What it pictures of a `place` or a `person` "
                                    "before it looks, and what lately wasn't as it pictured",
                                    method="get", params=(("place", _S), ("person", _S),
                                                          ("who", _WHO)))},
        "/api/effects": {"get": _op("getEffects", "What came of what it did with `who`, and "
                                    "whether that was likely it or only maybe", method="get",
                                    params=(("who", _WHO),))},
        "/api/dreams": {"get": _op("getDreams", "Its last dreams and daydreams, newest first; "
                                   "none of it happened", method="get",
                                   params=(("n", {"type": "integer"}), ("who", _WHO)))},
        "/api/self": {"get": _op("getSelf", "Who it is, as `who` may hear it: how it leans, what "
                                 "matters to it, what it likes, what it is working on, how it is "
                                 "seen, what it would do differently, what it is thinking over",
                                 method="get", params=(("who", _WHO), ("present", _PRESENT),
                                                       ("strangers", _STRANGERS)))},
        "/api/heart": {
            "get": _op("getHeart", "What it is feeling, as `who` may hear it (`now`: what would come up; "
                       "`underneath`: the rest, which is only said when asked), and how it feels things: how "
                       "hard each family of feelings lands and how long it stays", method="get",
                       params=(("who", _WHO), ("present", _PRESENT), ("strangers", _STRANGERS))),
            "post": _op("setHeart", "Choose how it feels things: `ways` as an object of feelings (afraid, "
                        "shaken, sorry, frustrated, glad, sad, fond, interested, calm, averse), each with strong and long (0 to 1), false for "
                        "the same as any other mind, true or null for its own",
                        {"type": "object", "properties": {"ways": {
                            "type": ["object", "boolean", "null"],
                            "additionalProperties": {"type": "object"}}}, "required": ["ways"]})},
        "/api/nature": {
            "get": _op("getNature", "How it leans, underneath the character you give it",
                       method="get"),
            "post": _op("setNature", "Choose its nature: `leanings` as an object (0 to 1), false "
                        "for none, true or null for the one it was born with",
                        {"type": "object", "properties": {"leanings": {
                            "type": ["object", "boolean", "null"],
                            "additionalProperties": {"type": "number"}}},
                         "required": ["leanings"]})},
        "/api/access": {
            "get": _op("getAccess", "What is within its reach, what it opened for itself and why, "
                       "and what it is asking a person for", method="get"),
            "post": _op("openAccess", "Open something within your reach for yourself, or ask for "
                        "something new. Money, the house itself and your own limits always wait "
                        "for a person's yes, which can't be given here",
                        _obj({"name": _S, "why": _S}, ["name", "why"]))},
        "/api/outing": {
            "get": _op("getOuting", "The trip outside you are on or asking for, and what stands in "
                       "its way, or null", method="get"),
            "post": _op("askToGoOut", "Ask to go somewhere outside that a person has allowed. It "
                        "waits for a grown-up's yes, each time, which can't be given here",
                        _obj({"place": _S, "errand": _S, "items": {"type": "array", "items": _S},
                              "bring": {"type": "array", "items": _S}, "for": _S, "who": _S}, ["place"]))},
        "/api/way": {
            "get": _op("getWay", "The way somewhere you asked a map for, or are asking a person "
                       "about, or null", method="get"),
            "post": _op("askForTheWay", "Ask for the way to somewhere nobody has shown you. A map "
                        "is looked at on your body's side, and a grown-up says yes to the way "
                        "before you use it, which can't be given here",
                        _obj({"place": _S, "near": _S, "who": _S}, ["place"]))},
        "/api/garden": {"get": _op("getGarden", "What you know is growing, when it last had water, "
                                   "and what wants some", method="get")},
        "/api/job": {
            "get": _op("getJob", "The job outside you are on or would do next, or null", method="get"),
            "post": _op("takeOnJob", "Take on a job in the yard, for a grown-up who lives there "
                        "(`who`) or as your own idea. Anything with blades, a ladder, chemicals or "
                        "fire waits for a grown-up's yes, which can't be given here",
                        _obj({"task": _S, "who": _S}, ["task"]))},
        "/api/diary": {"get": _op("getDiary", "What it did with its own free time, newest first",
                                  method="get", params=(("n", {"type": "integer"}),))},
        "/api/growing": {"get": _op("getGrowing", "How it is getting better, as `who` may hear it: "
                                    "what it's working on, its exams, what it worked out and "
                                    "whether that held, and how well it knows itself", method="get",
                                    params=(("who", _WHO), ("present", _PRESENT),
                                            ("strangers", _STRANGERS)))},
        "/api/works": {"get": _op("getWorks", "What it has made in its workshop, newest first",
                                  method="get", params=(("n", {"type": "integer"}),))},
        "/api/friends": {"get": _op("getFriends", "The other minds it knows, and its own card",
                                    method="get")},
        "/api/letters": {
            "get": _op("takeLetters", "Letters it has written to other minds, to carry to them; "
                       "each is given once", method="get"),
            "post": _op("bringLetter", "Bring it a letter from a mind it has been introduced to",
                        _obj({"letter": {"type": "object"}}, ["letter"]))},
        "/api/think_about": {"post": _op("thinkAbout", "Give it a question to think over, over "
                                         "many steps", _obj({"question": _S, "who": _WHO,
                                                             "present": _PRESENT},
                                                            ["question"]))},
        "/api/thoughts": {"get": _op("getThoughts", "What it has been thinking over that `who` "
                                     "may hear, step by step, newest first", method="get",
                                     params=(("n", {"type": "integer"}), ("who", _WHO)))},
        "/api/talked_over": {"post": _op("talkedOver", "`who` was talking while it still was: it "
                                         "learns to wait", _obj({"who": _WHO, "too_soon": {
                                             "type": "boolean"}}))},
        "/api/skills": {"get": _op("getSkills", "What it is good at and what it struggles "
                                   "with, over the last month", method="get")},
        "/api/sleep": {"post": _op("sleep", "Sleep on the day now if it is due: sort it, review "
                                   "it, keep it", _obj({}))},
        "/api/teach": {"post": _op(
            "teach", "Keep how a task is done in this house, as someone showed it; a newer "
            "way replaces the old",
            _obj({"task": _S, "steps": {"type": "array", "items": _S}, "who": _WHO},
                 ["task", "steps"]))},
        "/api/procedures": {"get": _op("getProcedures", "How things are done here, newest "
                                       "first", method="get")},
        "/api/thing": {"post": _op(
            "thing", "Something in the house is now on, off, open, closed, locked or unlocked "
            "(a smart-home sensor, or the body)",
            _obj({"thing": _S, "state": {"type": "string", "enum": [
                "on", "off", "open", "closed", "locked", "unlocked"]}, "where": _S},
                ["thing", "state"]))},
        "/api/home": {"get": _op("getHome", "The house as it last knew it: what is on, open or "
                                 "running, for how long, and what's worth saying",
                                 method="get")},
        "/api/house_notice": {"post": _op(
            "houseNotice", "Something about the house worth saying once to the one person "
            "present who lives here, or null",
            _obj({"present": {"type": "array", "items": _S}, "strangers": {"type": "boolean"}},
                 ["present"]))},
        "/api/goals": {"get": _op("getGoals", "What who is working on, and how it's going",
                                  method="get")},
        "/api/goal": {"post": _op("setGoal", "Keep a goal of theirs by hand",
                                  _obj({"goal": _S, "who": _WHO}, ["goal"]))},
        "/api/encourage": {"post": _op(
            "encourage", "A light word about a goal, for its owner alone with it, at most "
            "every other day, or null",
            _obj({"present": {"type": "array", "items": _S}, "strangers": {"type": "boolean"}},
                 ["present"]))},
        "/api/message_for": {"post": _op(
            "messageFor", "A message someone asked it to pass on, for someone present, where "
            "it can be said, or null",
            _obj({"present": {"type": "array", "items": _S}, "strangers": {"type": "boolean"}},
                 ["present"]))},
        "/api/messages": {"get": _op("getMessages", "Messages waiting to be passed on",
                                     method="get")},
        "/api/likes": {"get": _op("getLikes", "How who has asked to be talked to: length, "
                                  "pace, volume", method="get")},
        "/api/hush": {"post": _op(
            "hush", "Told to stop: it offers nothing (speaking first, reminders, wants, "
            "check-ins) until spoken to again or the minutes pass; stop: false lifts it",
            _obj({"minutes": {"type": "number"}, "stop": {"type": "boolean"}}))},
        "/api/why": {"post": _op(
            "why", "What a want, or something it brought up, rests on; with no id, the newest",
            _obj({"id": _S, "who": _WHO}))},
        "/api/activity": {"post": _op(
            "activity", "What someone was doing, from an activity recognizer (eating, lying "
            "down, taking medicine; a fall is urgent)",
            _obj({"who": _S, "activity": _S, "where": _S}, ["who", "activity"]))},
        "/api/urgent": {"post": _op(
            "urgent", "Something is wrong (a fall, a call for help, an alarm): an urgent want "
            "to go to them, ahead of everything, even when told to stop",
            _obj({"what": _S, "who": _S, "where": _S}, ["what"]))},
        "/api/wellbeing": {"get": _op("getWellbeing", "What is unusual about their day so far",
                                      method="get")},
        "/api/person": {"post": _op(
            "setPerson", "Who someone is in the household: relation, of whom, a child, age, "
            "guardians, whether they live here",
            _obj({"name": _S, "relation": _S, "of": _S, "child": {"type": "boolean"},
                  "age": {"type": "integer"}, "guardians": {"type": "array", "items": _S},
                  "household": {"type": "boolean"}}, ["name"]))},
        "/api/household": {"get": _op("getHousehold", "Everyone it knows and who they are",
                                      method="get")},
        "/api/abilities": {
            "get": _op("getAbilities", "What its body can and can't do", method="get"),
            "post": _op("setAbilities", "Set what its body can and can't do, in the words a "
                        "request would use",
                        _obj({"can": {"type": "array", "items": _S},
                              "cannot": {"type": "array", "items": _S}}))},
        "/api/quiet_hours": {
            "get": _op("getQuietHours", "The household's night, and whether it is asleep",
                       method="get"),
            "post": _op("setQuietHours", "Set the household's night (\"22:00-07:00\"), or "
                        "null to turn it off", _obj({"hours": _S}))},
        "/api/style": {"get": _op("getStyle", "How to say the next thing: volume, pace, tone, "
                                  "and why", method="get")},
        "/api/pet": {"post": _op("addPet", "A pet of the household: never a person",
                                 _obj({"name": _S, "kind": _S}, ["name"]))},
        "/api/pets": {"get": _op("getPets", "The household's pets", method="get")},
        "/api/mood": {"get": _op(
            "getMood", "How it is right now, for a body to show (eyes, lights, posture, "
            "tone): label (hurt, asleep, tired, uncomfortable, alert, surprised, shaken, keyed up, sorry, "
            "frustrated, sad, glad, fond, curious, settled), "
            "activation, strain and energy. How much, never what", method="get")},
        "/api/intend": {"get": _op(
            "getIntention", "Something it would like to do with its body, or null. An offer "
            "only: nothing here moves anything", method="get")},
        "/api/acted": {"post": _op(
            "reportActed", "What the body did with what it wanted: done, declined or failed",
            _obj({"id": _S, "outcome": {"type": "string", "enum": ["done", "declined",
                                                                    "failed"]},
                  "note": {"type": "string", "description": "the body's own report"}},
                 ["id", "outcome"]))},
        "/api/stage": {"get": _op("getStage", "How far it has grown with them", method="get")},
        "/api/show": {"get": _op("showMind", "Everything it holds, as one report",
                                 method="get")},
    }
    return {"openapi": "3.1.0",
            "info": {"title": "theMind", "version": __version__,
                     "description": "A mind of its own for your AI. This server holds no "
                                    "model: when the mind needs to think, it returns a task "
                                    "for your model, and you submit the reply."},
            "servers": [{"url": base_url or "/"}],
            "components": {"securitySchemes": {"bearer": {"type": "http", "scheme": "bearer"}}},
            "security": [{"bearer": []}, {}],
            "paths": paths}


def main(argv=None):
    from .mcp import main as serve_main
    return serve_main(argv, banner="api")


if __name__ == "__main__":
    import sys
    sys.exit(main())
