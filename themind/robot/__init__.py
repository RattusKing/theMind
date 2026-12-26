"""theMind for a robot without ROS: one object, fed from any SDK, any loop.

    from themind.robot import RobotMind, openai_chat

    robot = RobotMind("~/pip-mind", chat=openai_chat("http://localhost:11434/v1", "llama3.2"),
                      persona="You are Pip, a small, curious house robot.",
                      zones="zones.json")

    # whenever your robot's SDK reports something:
    robot.battery(0.42)
    robot.pose(x, y)                          # with zones: which room it is in
    robot.seen([("cup", 0.91)])               # one frame from a detector
    robot.faces(["Sam"])                      # one frame from face recognition
    reply = robot.heard("I start at the bakery today", who="Sam")
    if reply:
        your_robot.speak(reply)

    # about once a second:
    for event in robot.tick():
        if event["type"] == "say":            # it is bringing something up first
            your_robot.speak(event["text"])
        elif event["type"] == "mood":         # for its eyes, lights, posture
            your_robot.show(event["mood"]["label"])
        elif event["type"] == "intention":    # something it would like to do
            ...                               # yours to decide; then:
            robot.acted(event["intention"]["id"], "done")

It is the same code the ROS 2 package runs (`Senses`, the perception
filters, the talking loop), so a detector repeating itself is one moment, a
face nobody recognized is nobody, its own voice is never heard as someone
else's, and nothing here ever moves anything. Everything is optional: give
it no `chat` and `heard` hands back the mind's context for your own dialogue,
then tell it what was said with `said`. Pure standard library.
"""
import json
import time

from .. import Mind
from .adapters import (Zones, Sightings, Presence, Speech, Sounds, Expressions, VoiceTone,
                       Activities, label_name)
from .senses import Senses
from .talking import Talk, Turns, openai_chat, openai_chat_stream, for_voice

__all__ = ["RobotMind", "Senses", "Zones", "Sightings", "Presence", "Speech", "Sounds",
           "Expressions", "VoiceTone", "Activities", "Talk", "Turns", "openai_chat", "openai_chat_stream",
           "for_voice", "label_name", "mind_llm"]


def mind_llm(chat):
    """The same model for the mind's own thinking: `chat(messages, max_tokens)`
    as the `llm(system, user, max_tokens)` callable a Mind takes."""
    def llm(system, user, max_tokens):
        return chat([{"role": "system", "content": system},
                     {"role": "user", "content": user}], max_tokens)
    return llm


class RobotMind:
    """A robot's senses in, a mind beside it, and (with a model) its voice.

    `folder` is where the mind lives. `chat(messages, max_tokens) -> str` is
    your model, used both to talk and for the mind's own thinking (see
    `think`); `openai_chat(base_url, model)` makes one for any OpenAI-style
    endpoint, or pass any function. `persona` is who the robot is: yours.
    `zones` (a file or dict, see `Zones`) names the rooms on its map, for
    `pose`. Every time argument `t` is in seconds and defaults to now."""

    def __init__(self, folder, chat=None, persona="", zones=None, source="robot",
                 history_turns=6, history_seconds=600.0, max_tokens=200,
                 min_score=0.5, min_frames=3, seen_cooldown=1800.0, present_seconds=1.0,
                 gone_seconds=15.0, speak_first=True, mind=None, clock=time.monotonic,
                 reach_every=30.0, intend_every=10.0, mood_every=5.0, private_places=None,
                 timezone=None, name=None, can=None, cannot=None, emergency_contact=None,
                 quiet_hours=None, pets=None):
        self.mind = mind or Mind(folder, llm=mind_llm(chat) if chat else None)
        if timezone:
            self.mind.manifest.set_setting("timezone", timezone)
        if can is not None or cannot is not None:
            self.mind.abilities(can=can, cannot=cannot)
        if emergency_contact:
            self.mind.manifest.set_setting("emergency_contact", emergency_contact)
        if quiet_hours:
            self.mind.quiet_hours(quiet_hours)   # "22:00-07:00": the household's night
        for pet in pets or []:
            name, _sep, kind = str(pet).partition(":")
            self.mind.add_pet(name.strip(), (kind or "dog").strip())
        self.senses = Senses(self.mind, prefix=source)
        self.talk = Talk(chat, persona=persona, history_turns=history_turns,
                         history_seconds=history_seconds, max_tokens=max_tokens) if chat else None
        self.zones = Zones(zones) if zones else None
        self.senses.beyond = {n.lower() for n in self.zones.outside} if self.zones else set()
        for place in list(private_places or []) + (self.zones.private if self.zones else []):
            self.mind.set_private(place, True)
        self.sightings = Sightings(min_score=min_score, min_frames=min_frames,
                                   cooldown=seen_cooldown)
        self.presence = Presence(settle=present_seconds, gone=gone_seconds)
        self.speech = Speech()
        self.sounds_ = Sounds(min_score=min_score)
        self.expressions = Expressions(min_score=min_score)
        self.tones = VoiceTone(min_score=min_score)
        self.activities = Activities(min_score=min_score)
        self.turns = Turns(name=name or Turns.name_from(persona))
        self.speak_first = bool(speak_first)
        self.clock = clock
        self.pending = []   # events that happened between ticks
        self.last_style = None
        self.every = {"reach": float(reach_every), "intend": float(intend_every),
                      "mood": float(mood_every), "sleep": 60.0}
        self._last = {}

    def _t(self, t):
        return self.clock() if t is None else float(t)

    # ── the body ─────────────────────────────────────────────────────────────
    def battery(self, level, charge=None, capacity=None):
        """Its battery: 0..1 (or a percentage), or charge and capacity."""
        return self.senses.battery(level, charge, capacity)

    def body(self, **readings):
        """Other readings, each 0..1: heat, strain, damage (energy too)."""
        return self.mind.sense_body(readings)

    # ── where, what, who ─────────────────────────────────────────────────────
    def place(self, name):
        """Where it is, by name, if your robot already knows its rooms."""
        return self._arrived(name)

    def _arrived(self, name):
        """Somewhere new: what it pictures there, it looks for (1.26)."""
        before = self.senses.where
        out = self.senses.place(name, topic=None)
        if self.senses.where != before:
            self.sightings.expect(self.mind.expecting(self.senses.where))
        return out

    def pose(self, x, y, t=None):
        """Where it is on its map. With zones, settling in a room is arriving
        there. Returns the room's name when it arrives somewhere, else None."""
        if self.zones is None:
            return None
        name = self.zones.feed(x, y, self._t(t))
        if name:
            self._arrived(name)
        return name

    # ── outside (1.30) ───────────────────────────────────────────────────────
    def outside(self, event, **said):
        """What your robot reports on a trip outside, answered with what to
        do: outside("leave"), outside("step", text="past the school"),
        outside("crossing", name="Elm Street", clear=False), outside("lost"),
        outside("got", item="milk"), outside("pay", amount=3.2,
        what="milk") (the answer is "pay" or "don't pay"), outside("heading home"),
        outside("home")... The answer's `do` is "go on", "cross", "wait",
        "come home", "stay put", "stay" or "home". Your robot's own safety
        always has the last word; `clear=True` is that word, for a road."""
        return self.senses.outside(dict(said, event=event))

    def fix(self, lat, lon, accuracy=None):
        """Where it is on the earth, from its own receiver (GPS)."""
        return self.senses.outside({"lat": lat, "lon": lon, "accuracy": accuracy})

    def conditions(self, weather=None, dark=None):
        """What it's like outside: conditions("light rain", dark=False)."""
        return self.mind.conditions(weather, dark)

    # ── the way there, and jobs in the yard (1.31) ───────────────────────────
    def map_answer(self, map_id, **way):
        """What your map said about a "map" event: map_answer(id, minutes=9,
        steps=[...], crossings=["Elm Street"], path=[[lat, lon], ...],
        found="Mill Road Bakery"), or map_answer(id, problem="no way found").
        A grown-up still has to say yes to it."""
        return self.senses.map_answer(dict(way, id=map_id))

    def on_job(self, event, **said):
        """What your robot reports on a job outside, answered with what to do:
        on_job("start"), on_job("step") when a step is done, on_job("near",
        who="a child") when anyone comes close, on_job("clear"),
        on_job("stuck", why="the rake broke"), on_job("done"). The answer's
        `do` is "go on", "wait", "stop", "come home" or "done"."""
        return self.senses.on_job(dict(said, event=event))

    def seen(self, detections, t=None, source="camera"):
        """One frame from an object detector: [(label, score), ...]. Returns
        what it saw, once each, as words."""
        names = self.sightings.feed(detections, self._t(t), self.senses.where)
        for name in names:
            self.senses.experience(json.dumps({"text": "I saw the %s." % name, "kind": "saw",
                                               "source": source, "entities": [name]}),
                                   topic=None)
        return names

    def faces(self, names, t=None):
        """One frame from face (or person) recognition: the names it
        recognized. A name it did not recognize is nobody."""
        now = self.presence.feed(names, self._t(t))
        if now is not None:
            self._people(now)
        return now

    def _people(self, names):
        self.senses.people({"names": names, "strangers": self.presence.strangers}, topic=None)

    def sound(self, label, score=None, t=None, source="microphone"):
        """A sound classifier's label: 'doorbell', 'dog bark'."""
        name = self.sounds_.feed(label, score, self._t(t), self.senses.where)
        if name:
            self.senses.experience(json.dumps(dict(Sounds.moment(name), source=source)),
                                   topic=None)
        return name

    def touched(self, kind="touch", part=None, by=None, force=None):
        """Something touched it: kind "pat", "hold", "stroke", "hug",
        "handshake", "bump", or "lifted" / "set down" when it is picked up
        and put back. Returns the moment's id, or None (the same touch again
        within seconds is one moment)."""
        return self.senses.touched(json.dumps({"kind": kind, "part": part, "by": by,
                                               "force": force}), topic=None)

    # ── how people seem ──────────────────────────────────────────────────────
    def expression(self, who, label=None, score=None, t=None):
        """One frame from a facial-expression recognizer: `expression("Sam",
        "sad", 0.8)`, or a list of (who, label, score) for every face in
        view. A feeling that holds for a moment is how they seemed."""
        faces = who if isinstance(who, (list, tuple)) else [(who, label, score)]
        got = []
        for name, feeling, s in self.expressions.feed(faces, self._t(t)):
            if self.senses.seems(json.dumps({"who": name, "feeling": feeling, "score": s,
                                             "source": "face"})):
                got.append((name, feeling))
        return got

    def tone(self, label, score=None, who=None, t=None):
        """A voice-emotion recognizer's label for what was just said ("shaky",
        "happy"); `who` defaults to whoever speaker recognition last named."""
        t = self._t(t)
        if who is None and self.speech._speaker and \
                t - self.speech._speaker[1] <= self.speech.speaker_window:
            who = self.speech._speaker[0]
        got = self.tones.feed(who, label, score, t)
        if got and self.senses.seems(json.dumps({"who": got[0], "feeling": got[1],
                                                 "score": got[2], "source": "voice"})):
            return got[1]
        return None

    def activity(self, who, label=None, score=None, t=None):
        """One frame from an activity recognizer: activity("Sam", "eating"),
        or a list of (who, label, score). Held for a moment, it is what they
        were doing; a fall is urgent at once (see the "urgent" event)."""
        people = who if isinstance(who, (list, tuple)) else [(who, label, score)]
        got = []
        for name, act in self.activities.feed(people, self._t(t)):
            if self.senses.activity(json.dumps({"who": name, "activity": act})):
                got.append((name, act))
        return got

    def style(self):
        """How to say the next thing: {"volume", "pace", "tone", "why"}."""
        return self.mind.style(None, self.senses.present, self.senses.strangers)

    def voice(self, active, t=None):
        """Voice activity from the microphone: someone is (or stopped)
        talking. Returns a small acknowledgement to say now ("Mm-hm."), or
        None: only to the one person it has been talking with."""
        return self.turns.listening(bool(active), self._t(t),
                                    alone=len(self.senses.present) <= 1
                                    and not self.senses.strangers)

    def where_is(self, thing):
        return self.mind.where_is(thing)

    def happened(self, text, kind=None, **kw):
        """Anything else it lived through, in plain words."""
        return self.mind.experience(text, kind=kind, where=kw.pop("where", self.senses.where),
                                    present=kw.pop("present", self.senses.present or None), **kw)

    # ── talking ──────────────────────────────────────────────────────────────
    def speaker(self, name, t=None):
        """Who speaker recognition says is talking."""
        self.speech.speaker(name, self._t(t))

    def heard(self, text, who=None, t=None):
        """Someone said something to it. With a model, returns the words to
        say (already remembered as said), or None. Without one, returns
        {"who", "heard", "context"} for your own dialogue; then call `said`.
        Its own voice coming back through the microphone returns None.
        Someone it did not recognize saying who they are is met, and the
        next `tick` says so ("introduced"), for your face recognition."""
        t = self._t(t)
        if who:
            self.speech.speaker(who, t)
        line = self.speech.feed(text, t)
        if not line:
            return None
        over = self.turns.interrupt(t)
        if over:
            self.pending.append({"type": "stop", "reason": "interrupted"})
        out = self.senses.hear(json.dumps(line))
        if over and out and not out.get("stop") and (out.get("who") or not out.get("strangers")):
            self.mind.talked_over(out.get("who"), self.turns.too_soon)   # it learns to wait (1.27)
        if out and out.get("stop"):
            self.pending.append({"type": "stop", "reason": "asked",
                                 "withdrawn": out.get("withdrawn")})
            return None if self.talk is not None else out
        if out and out.get("introduced"):
            met = out["introduced"]
            self.pending.append({"type": "introduced", "name": met["name"], "by": met["by"]})
            now = self.presence.introduce(met["name"], t)
            if now is not None:
                self._people(now)
        if out is None or self.talk is None:
            return out
        if not out.get("introduced") and not self.turns.addressed(
                out["heard"], out.get("who"), out.get("present"), out.get("strangers"), t,
                outside=bool(out.get("outside"))):
            return None   # people talking to each other, not to it
        reply = self.talk.reply(out, t)
        self.last_style = out.get("style")   # how to say it: soft at night, gentle if upset
        if reply:
            self.turns.speaking(reply, t, out.get("who"))
            self.said(reply, t=t)
        return reply

    def said(self, text, reach_id=None, t=None):
        """What it said out loud, if your own dialogue did the talking."""
        self.speech.saying(text, self._t(t))
        return self.senses.said(json.dumps({"text": text, "reach_id": reach_id} if reach_id
                                           else {"text": text}))

    # ── its own side ─────────────────────────────────────────────────────────
    def tick(self, t=None):
        """Call about once a second. Returns a list of events: someone it
        just met ("introduced", with the name, for your face recognition),
        someone came or left ("present"), something it brings up first
        ("say", with a model), something it would like to do ("intention"),
        a trip outside ("outing", with what to `do`), something to send home
        from one ("home", with the words and whether it's urgent), a job in the
        yard ("job", with what to `do`; answer with `on_job`), a way to look
        up on a map ("map"; answer with `map_answer`), how it is
        ("mood"), whom to look at and why ("look"), something wrong ("urgent": a fall, a call for help, an alarm; first in the
        list, raised again every two minutes until `acted`), and "stop"
        (told to stop, or interrupted: cut the voice off now, and drop
        whatever it had offered, `withdrawn`)."""
        t = self._t(t)
        events, self.pending = self.pending, []
        if self.zones is not None:   # parked: the last pose still says where it is (1.25.1)
            room = self.zones.poll(t)
            if room:
                self._arrived(room)
        now = self.presence.tick(t)
        if now is not None:
            self._people(now)
            events.append({"type": "present", "present": now,
                           "strangers": self.presence.strangers})
        if self._due("reach", t) and self.talk is not None and self.speak_first:
            offer = self.senses.reach()
            if offer:
                text = self.talk.opener(offer, t)
                if text:
                    self.turns.speaking(text, t, offer.get("who"))
                    self.speech.saying(text, t)
                    self.senses.said(json.dumps({"text": text, "reach_id": offer["id"]}))
                    events.append({"type": "say", "text": text, "who": offer.get("who"),
                                   "style": offer.get("style")})
        if self._due("intend", t):
            w = self.senses.intention()
            if w:
                events.append({"type": "intention", "intention": w})
        way = self.senses.way_now()   # a trip that could start, or what to do on one (1.30)
        if way:
            events.append({"type": "outing", "outing": way})
        for n in self.senses.news_home():
            events.append(dict(n, type="home"))
        job = self.senses.job_now()   # a job outside it could start, or what to do on one (1.31)
        if job:
            events.append({"type": "job", "job": job})
        look_up = self.senses.map_request()   # a way to look up on whatever map you use
        if look_up:
            events.append({"type": "map", "map": look_up})
        if self._due("mood", t):
            m = self.senses.mood()
            if m:
                events.append({"type": "mood", "mood": m})
        look = self.senses.attention()
        if look:
            events.append({"type": "look", "at": look["look_at"], "why": look["why"]})
        alarm = self.senses.urgent()
        if alarm:
            events.insert(0, dict(alarm, type="urgent"))   # before anything else
        if self._due("sleep", t):
            self.mind.sleep()   # sleeps on the day when it's due: no model needed (1.24)
            self.mind.wander()   # and drifts, in a quiet stretch (1.26)
            if self.mind.llm is None:
                self.mind.own_time()   # its own time (1.28); with a model, in `think`
        return events

    def _due(self, what, t):
        last = self._last.get(what)
        if last is not None and t - last < self.every[what]:
            return False
        self._last[what] = t
        return True

    def acted(self, intention_id, outcome, note=None):
        """What came of something it wanted: done, declined or failed."""
        payload = {"id": intention_id, "outcome": outcome}
        if note:
            payload["note"] = note
        return self.senses.acted(json.dumps(payload))

    def mood(self):
        return self.mind.mood()

    def think(self):
        """One owed thought, with your model: run it now and then on its own
        thread (every few minutes is plenty). Returns what it thought about,
        or None when nothing is owed."""
        return self.mind.step()

    def state(self):
        return self.senses.state()
