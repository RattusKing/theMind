"""What the robot's senses report, turned into what the mind lives through.

This half of the bridge knows nothing about ROS. It takes plain values (a
battery percentage, a place name, a list of who is in the room, a line of
JSON) and turns them into calls on a `themind.Mind`, so it can be tested
anywhere and reused under any robot framework. The ROS 2 package's
`bridge.py` is the thin node around it; `themind.robot.RobotMind` is the
same for a robot without ROS.

The same contracts as the rest of theMind hold here:
- It is told, never guesses. A speaker nobody names is the person the mind
  usually talks with, and a reading it cannot read is ignored, not imagined.
- It never moves anything. Nothing here publishes a command to the body; what
  it would like to do is an offer, and the robot decides.
- What happened around someone stays with the people who were there: every
  moment carries who was in the room when it happened.
"""
import json
import re
import math

from ..envelope import now as _clock_now
from .adapters import introduction, Touch, LIFT, SET_DOWN, UNKNOWN_NAMES


def _as_pet(mind, what, ents, kind=None):
    """'I saw the dog.' is 'I saw Rex.' when the household has the one dog;
    'I heard a dog bark.' is 'I heard Rex barking.'."""
    from .. import pets
    for e in list(ents or []):
        name = pets.seen_as(mind, e) if kind != "heard" else None
        if name:
            return "I saw %s." % name, [name if x == e else x for x in ents]
        heard = pets.heard_as(mind, e)
        if heard:
            return heard[0], [heard[1] if x == e else x for x in ents]
    return what, ents


def _parse(t, default):
    from ..envelope import parse_iso
    return parse_iso(t) or default


def _whole(value):
    """What JSON gave, without half characters: a cut-off emoji ("\\ud83d")
    can be read, but never written down or passed on."""
    if isinstance(value, str):
        return value.encode("utf-8", "replace").decode("utf-8")
    if isinstance(value, list):
        return [_whole(v) for v in value]
    if isinstance(value, dict):
        return {_whole(k): _whole(v) for k, v in value.items()}
    return value


def _names(value):
    """A list of names from a JSON list, a comma-separated string, or a list."""
    if isinstance(value, str):
        text = value.strip()
        if text.startswith(("[", "{")):
            try:
                value = _whole(json.loads(text))   # an object, or broken JSON, is not a list of names
            except Exception:
                return None
        else:
            value = [n for n in text.split(",")]
    if not isinstance(value, (list, tuple)):
        return None
    out = []
    for n in value:
        if isinstance(n, str) and n.strip() and n.strip() not in out:
            out.append(n.strip()[:80])
    return out


def _finite(v):
    try:
        v = float(v)
    except Exception:
        return None
    return None if math.isnan(v) or math.isinf(v) else v


def _payload(text):
    """A message's text as a dict: JSON when it is a JSON object, else the
    plain words as {"text": ...}. Broken JSON is nothing, not words."""
    text = (text or "").strip()
    if not text:
        return None
    if text.startswith("{"):
        try:
            data = _whole(json.loads(text))
        except Exception:
            return None
        return data if isinstance(data, dict) else None
    return {"text": _whole(text)}


def _at_place(name):
    """'kitchen' -> 'the kitchen'; 'the porch' and 'Ana's room' stay as they are."""
    low = name.lower()
    if low.startswith(("the ", "a ", "an ")) or name[:1].isupper():
        return name
    return "the " + name


COME_BACK = re.compile(r"\b(?:come|go|head|get)\s+(?:back\s+)?home\b|\blet'?s\s+go\s+(?:back|home)\b|"
                       r"\bturn\s+(?:back|a?round)\b|\bcome\s+back\b", re.I)


class Senses:
    """One robot's senses, feeding one mind. Holds only what the senses last
    said: where it is, who is in the room, and what it was last told."""

    def __init__(self, mind, prefix="ros2"):
        self.mind = mind
        self.prefix = prefix
        self.where = None
        self.present = []
        self.strangers = False   # someone it does not recognize is here
        self.met = {}            # name -> when it just met them (their face may lag)
        self.lifted = False      # picked up, and not yet put down
        self.touch = Touch()
        self.came = {}           # name -> when they came in (to glance at them)
        self.speaking = None     # (who, when): the last person heard speaking
        self.attended = None     # where it last said to look
        self.alerted = {}        # urgent id -> when it was last raised
        self.heard = None      # (who, text, present, unrecognized): said to it, awaiting its reply
        self.offered = None    # the reach-out last offered, by id
        self.wanted = None     # the intention last offered
        self.shown = None      # the mood last published
        self.out_of_100 = False   # this battery counts its percentage to 100
        self.beyond = set()       # places beyond the home, by name (1.30)
        self.way = None           # what it was last told to do on a trip
        self.checked = None       # when it last looked whether it could leave
        self.lost_way = None      # outside, and never told it could be
        self.job = None           # what it was last told to do on a job outside (1.31)
        self.job_checked = None   # when it last looked whether it could start one

    def _source(self, topic):
        return "%s:%s" % (self.prefix, topic) if topic else self.prefix

    # ── the body ─────────────────────────────────────────────────────────────
    def battery(self, percentage, charge=None, capacity=None):
        """sensor_msgs/BatteryState. Charge over capacity first, whenever the
        battery gives both: physical units are never ambiguous. Otherwise its
        percentage, which the standard says runs 0..1 but some drivers and
        simulators count to 100. Once a battery has said anything above 1,
        every reading from it is read out of 100, so that 0.8% is never
        taken for 80%. Neither, and it says nothing rather than guess."""
        c, cap = _finite(charge), _finite(capacity)
        if c is not None and cap is not None and c >= 0 and cap > 0:
            value = min(1.0, c / cap)
        else:
            value = _finite(percentage)
            if value is None or value < 0:
                return None
            if value > 1.0:
                self.out_of_100 = True
            if self.out_of_100:
                value = min(1.0, value / 100.0)
        return self.mind.sense_body({"energy": value})

    def body(self, text):
        """A JSON object of readings: {"energy", "heat", "strain", "damage"}."""
        data = _payload(text)
        if not data or "text" in data and len(data) == 1:
            return None
        return self.mind.sense_body(data)

    # ── the world ────────────────────────────────────────────────────────────
    def place(self, name, topic="/themind/place"):
        """Where the robot is now. Arriving somewhere new is a moment of its
        own; being told the same place again is not."""
        name = " ".join(_whole(str(name or "")).split())[:60]
        if not name or name == self.where:
            return None
        from .. import outings, yard
        own = yard.is_yard(self.mind, name)   # outside, and home (1.31)
        if not own and (name.lower() in self.beyond or outings.is_outside(self.mind, name)):
            return self._out_at(name)
        trip = outings.out(self.mind)
        if outings.been_out(self.mind) and not (own and trip and trip["state"] != "back"):
            self.outside({"event": "home"}, told=False)   # a room of the house, after the street
        elif own and trip:   # through its yard, on the way out
            self.where = name
            return None
        elif not own:
            yard.left(self.mind)
            if (self.way or {}).get("yard"):
                self.way = None
            if not trip:
                outings.back_inside(self.mind)
        self.where = name
        moved = "I was carried to %s." if self.lifted else "I arrived at %s."
        return self.mind.experience(moved % _at_place(name), kind="arrived",
                                    where=name, present=self.present or None,
                                    source=self._source(topic))

    # ── outside (1.30) ───────────────────────────────────────────────────────
    def _out_at(self, name):
        """Somewhere beyond the home: part of the trip it's on, or somewhere
        it was never told it could be."""
        from .. import outings
        first = self.where != name
        self.where = name
        if outings.out(self.mind):
            self.outside({"event": "place", "name": name}, told=False)
            return None
        if first:
            self.lost_way = self.mind.on_the_way("place", name=name, outside=True,
                                                 names=self.present)
        return None

    def out(self):
        """Is it out right now?"""
        from .. import outings
        try:
            return outings.out(self.mind) is not None
        except Exception:
            return False

    def outside(self, text, told=True):
        """What the body reports on a trip, from /themind/outside: {"event",
        ...} (see `Mind.on_the_way`), a fix {"lat", "lon", "accuracy"}, or
        {"weather", "dark"}. Returns what to do, when that is an answer.
        `told=False` is for what a sense noticed by itself: the robot then
        hears what to do from `way_now`."""
        data = _payload(text) if isinstance(text, str) else dict(text)
        if not data:
            return None
        if "weather" in data or "dark" in data:
            w, d = data.get("weather"), data.get("dark")
            self.mind.conditions(w if isinstance(w, str) else None, d if isinstance(d, bool) else None)
        if "lat" in data and "lon" in data:
            got = self.mind.where_on_earth(data["lat"], data["lon"], data.get("accuracy"))
        else:
            event = data.pop("event", None) or data.pop("text", None)
            if not isinstance(event, str):
                return None
            if event.strip().lower() == "leave":
                data["names"] = list(self.present)
            got = self.mind.on_the_way(event, **{k: v for k, v in data.items()
                                                 if isinstance(k, str) and k != "event"})
        if got and (got.get("do") == "home" or "steps" in got):
            self.where = None   # set out, or home again: the next place says where
        if got and told:
            self.way = got
        return got

    def way_now(self):
        """What to do on a trip, when that has changed or a trip could start:
        for the robot to act on. Asked about once a second."""
        if self.out():
            before = self.way
            got = self.mind.on_the_way("still")
            self.way = got
            same = before and got and all(before.get(k) == got.get(k) for k in ("do", "why", "to"))
            return None if same else got
        if self.way and not self.way.get("yard") and \
                self.way.get("do") not in (None, "leave", "stay", "home"):   # it got home
            self.way = {"do": "home", "why": "I'm home", "to": "home"}
            return self.way
        if not self.on_a_job():   # in its own yard: may it still be there? (1.31)
            y, before = self.mind.yard(self.present), self.way if (self.way or {}).get("yard") else None
            if y is not None:
                self.way = y
                if before is None and y["do"] == "go on" or before and (before["do"], before["why"]) == (y["do"], y["why"]):
                    return self._could_leave() if y["do"] == "go on" else None
                return y
            if before:   # indoors again; or it was told not to be out there any more
                from ..freedom import yard as its_yard
                if its_yard(self.mind) is None:
                    self.way = {"do": "come home", "why": "I'm not allowed out there any more", "say": None,
                                "to": "home", "yard": True}
                    return None if before["do"] == "come home" else self.way
                self.way = None
        if self.lost_way:   # somewhere outside it never set out for
            got, self.lost_way = self.lost_way, None
            return got
        return self._could_leave()

    def _could_leave(self):
        if self.on_a_job():
            return None   # one thing at a time: it finishes the leaves first
        t = _clock_now()
        if self.checked is not None and 0 <= (t - self.checked).total_seconds() < 5.0:
            return None
        self.checked = t
        go = self.mind.ready_to_leave(self.present)
        if go is None:
            if self.way and self.way.get("do") == "leave":
                self.way = None
                return {"do": "stay", "why": "not any more", "to": None}
            return None
        if self.way and self.way.get("do") == "leave" and self.way.get("id") == go["id"]:
            return None
        self.way = go
        return go

    def news_home(self):
        return self.mind.news_home()

    # ── the way there, and jobs in the yard (1.31) ───────────────────────────
    def map_request(self):
        """The way it would like looked up now, for whatever map the robot uses."""
        return self.mind.map_request()

    def map_answer(self, text):
        """What the map said: {"id", "minutes", "steps", "crossings", "path",
        "found", "source"}, or {"id", "problem"}."""
        data = _payload(text) if isinstance(text, str) else dict(text)
        if not data or not isinstance(data.get("id"), str):
            return None
        keep = ("minutes", "steps", "crossings", "path", "at", "metres", "found", "source", "problem")
        return self.mind.map_answer(data["id"], **{k: data[k] for k in keep if k in data})

    def on_a_job(self):
        from .. import jobs
        try:
            return jobs.on(self.mind) is not None
        except Exception:
            return False

    def on_job(self, text):
        """What the body reports on a job: {"event": "start" | "step" | "near"
        | "clear" | "stuck" | "done" | "stop", ...}. Returns what to do."""
        data = _payload(text) if isinstance(text, str) else dict(text)
        event = data.pop("event", None) or data.pop("text", None) if data else None
        if not isinstance(event, str):
            return None
        said = {k: v for k, v in data.items() if k in ("who", "what", "why")}
        got = self.mind.on_job(event, self.present, self.strangers, **said)
        if got is not None:
            self.job = got
        return got

    def job_now(self):
        """A job it could start, or what to do on the one it's on, when that
        has changed. Asked about once a second."""
        if self.out():
            return None
        if self.on_a_job():
            before = self.job
            got = self.mind.on_job("still", self.present, self.strangers)
            self.job = got
            same = before and got and all(before.get(k) == got.get(k) for k in ("id", "do", "why", "step"))
            return None if same else got
        t = _clock_now()
        if self.job_checked is not None and 0 <= (t - self.job_checked).total_seconds() < 5.0:
            return None
        self.job_checked = t
        go = self.mind.next_job(self.present)
        offered = self.job if (self.job or {}).get("do") == "start" else None
        if go is None:
            if offered:
                self.job = None
                return {"id": offered["id"], "do": "stay", "why": "not any more", "task": offered["task"]}
            return None
        if offered and offered["id"] == go["id"]:
            return None
        self.job = go
        return go

    def people(self, value, topic="/themind/present"):
        """Who is in the room now, from whatever recognizes them: a list of
        names, or {"names": [...], "strangers": true} when someone it does
        not recognize is there too. Someone coming in or leaving is a
        moment, shared with whoever was there; so is a stranger."""
        strangers = False
        if isinstance(value, str) and value.strip().startswith("{"):
            try:
                value = json.loads(value)
            except Exception:
                return []
        if isinstance(value, dict):
            strangers = bool(value.get("strangers"))
            value = value.get("names") or []
        names = _names(value)
        if names is None:
            return []
        came = [n for n in names if n not in self.present]
        went = [n for n in self.present if n not in names]
        for n in came:
            self.came[n] = _clock_now()
        for n in went:
            self.came.pop(n, None)
        before, was_strangers = list(self.present), self.strangers
        self.present, self.strangers = names, strangers
        if self.out():   # in the street, whoever passes by is nobody's business (1.30)
            if came or went:
                self.outside({"event": "with", "names": names}, told=False)
            from .. import outings
            return [self.mind.experience("I ran into %s." % n, kind="arrived", present=[n],
                                         source=self._source(topic)) for n in came
                    if not outings.may_decide(self.mind, n)
                    and self.mind.people.entry(self.mind.people.resolve(n)).get("first_t")]
        just_met = [n for n in came if self._met_lately(n)]
        ids = []
        for n in came:
            if n in just_met:
                self.met.pop(n, None)   # met a moment ago: recognition has caught up
                continue
            ids.append(self.mind.experience("%s came in." % n, kind="arrived", where=self.where,
                                            present=names, source=self._source(topic)))
        for n in went:
            ids.append(self.mind.experience("%s left." % n, kind="left", where=self.where,
                                            present=before, source=self._source(topic)))
        if strangers and not was_strangers:
            ids.append(self.mind.experience("Someone I didn't recognize came in.", kind="arrived",
                                            where=self.where, present=names or None,
                                            source=self._source(topic)))
        elif was_strangers and not strangers and not just_met:
            ids.append(self.mind.experience("Someone I didn't recognize left.", kind="left",
                                            where=self.where, present=before or None,
                                            source=self._source(topic)))
        return ids

    def _met_lately(self, name):
        t = self.met.get(name)
        return t is not None and (_clock_now() - t).total_seconds() < 600

    def experience(self, text, topic="/themind/experience"):
        """A moment, as plain words or a JSON object with text, kind, where,
        with, intensity and entities. Where and who default to what the senses
        last said; a moment that says where it happened says where the body is."""
        data = _payload(text)
        if not data:
            return None
        what = data.get("text") or data.get("what")
        if not isinstance(what, str) or not what.strip():
            return None
        present = _names(data["with"]) if "with" in data else (self.present or None)
        where = data.get("where") if isinstance(data.get("where"), str) else self.where
        if where and where.strip():
            self.where = " ".join(where.split())[:60]   # it happened to the body, so the body was there
        ents = data.get("entities") if isinstance(data.get("entities"), list) else None
        what, ents = _as_pet(self.mind, what, ents, data.get("kind"))
        from ..wellbeing import urgent_sound
        alarm = next((urgent_sound(e) for e in ents or [] if urgent_sound(e)), None)
        if alarm:
            return self.mind.urgent(what, where=where, source=data.get("source")
                                    if isinstance(data.get("source"), str) else self._source(topic))
        return self.mind.experience(what, kind=data.get("kind"), where=where, present=present,
                                    source=data.get("source") if isinstance(data.get("source"), str)
                                    else self._source(topic),
                                    intensity=data.get("intensity"), entities=ents,
                                    at=data.get("at") if isinstance(data.get("at"), str) else None)

    def touched(self, text, topic="/themind/touch"):
        """Something touched it: {"kind", "part", "by", "force"} (a pat on
        the head, a hand held, a hug, being picked up or put down), or plain
        words like "pat head". Being carried somewhere while picked up is
        lived as being carried there."""
        data = _payload(text)
        if not data:
            return None
        if set(data) == {"text"}:
            words = str(data["text"] or "").split()
            data = {"kind": words[0] if words else "touch", "part": " ".join(words[1:]) or None}
        kind = str(data.get("kind") or "touch").replace("_", " ").lower().strip()
        by = data.get("by") if isinstance(data.get("by"), str) and data["by"].strip() and \
            data["by"].strip().lower() not in UNKNOWN_NAMES else None
        if kind in LIFT:
            if self.lifted:
                return None
            self.lifted = True
        elif kind in SET_DOWN:
            if not self.lifted:
                return None
            self.lifted = False
        if (kind in LIFT or kind in SET_DOWN) and self.out():
            near = by or (self.present[0] if len(self.present) == 1 and not self.strangers else None)
            self.outside({"event": "carried" if kind in LIFT else "put down", "by": near},
                         told=False)
        felt = self.touch.feed(kind, data.get("part"), by, _clock_now().timestamp(),
                               data.get("force"))
        if felt is None:
            return None
        words, intensity = felt
        present = list(self.present) + ([by] if by and by not in self.present else [])
        return self.mind.experience(words, kind="touched", where=self.where,
                                    present=present or None, source=self._source(topic),
                                    intensity=intensity)

    # ── how people seem ──────────────────────────────────────────────────────
    def seems(self, text, topic="/themind/seems"):
        """How someone looked or sounded, from the perception node's
        expression or voice-emotion filters: {"who", "feeling", "source":
        "face"|"voice", "score"}. A moment, held with whoever was there."""
        data = _payload(text)
        if not data:
            return None
        who = data.get("who") or data.get("name")
        feeling = data.get("feeling") or data.get("label")
        if not isinstance(who, str) or not who.strip() or who.strip().lower() in UNKNOWN_NAMES:
            return None
        return self.mind.seems(who.strip(), feeling, data.get("source") or "face",
                               data.get("score"), present=self.present or None,
                               where=self.where)

    # ── what people were doing, and anything wrong ───────────────────────────
    def activity(self, text, topic="/themind/activity"):
        """What someone was doing, from an activity recognizer: {"who",
        "activity", "where"}. A fall is urgent."""
        data = _payload(text)
        if not data:
            return None
        who = data.get("who") or data.get("name")
        what = data.get("activity") or data.get("label")
        if not isinstance(who, str) or not who.strip() or who.strip().lower() in UNKNOWN_NAMES:
            return None
        where = data.get("where") if isinstance(data.get("where"), str) else self.where
        return self.mind.activity(who.strip(), what, where=where, present=self.present or None)

    def urgent(self, again=120.0):
        """Something wrong, for whatever can act on it: {"id", "what", "who",
        "where", "since", "contact", "suggest", "still"}. Raised once, then
        again every `again` seconds while it is still open (until the body
        says what came of it)."""
        from ..wellbeing import urgent_now, contact
        now_ = _clock_now()
        for r in urgent_now(self.mind):
            last = self.alerted.get(r["id"])
            if last is not None and (now_ - last).total_seconds() < again:
                continue
            self.alerted[r["id"]] = now_
            who = r.get("target") if r.get("target_kind") == "person" else None
            return {"id": r["id"], "what": r.get("what"), "who": who, "where": r.get("where"),
                    "since": r.get("t"), "contact": contact(self.mind), "still": last is not None,
                    "suggest": ["go to them", "ask if they're okay",
                                "call for help if they don't answer"] if who else
                    ["go and look", "warn everyone", "call for help"]}
        return None

    # ── where to look ────────────────────────────────────────────────────────
    def attention(self, now=None):
        """Who it would look at now, and why, when that has changed:
        {"look_at": name | "someone" | None, "why"}. Whoever is speaking;
        else someone who just came in; else someone who seems upset; else
        whoever it has been talking with; else the one person there. Its
        head and eyes are the robot's to move."""
        now = now or _clock_now()
        target = None
        sp = self.speaking
        if sp and (now - sp[1]).total_seconds() <= 4.0:
            who = sp[0]
            if who and (who in self.present or not self.present):
                target = (who, "speaking")
            elif who is None and self.strangers and not self.present:
                target = ("someone", "speaking")
            elif who is None and len(self.present) == 1:
                target = (self.present[0], "speaking")
        if target is None:
            fresh = [n for n, t in self.came.items()
                     if n in self.present and (now - t).total_seconds() <= 6.0]
            if fresh:
                target = (fresh[-1], "came in")
        if target is None:
            from ..feelings import DISTRESS
            for n in self.present:
                rows = self.mind.seeming(n)
                if rows and rows[0]["label"] in DISTRESS and \
                        (now - _parse(rows[0]["t"], now)).total_seconds() <= 300:
                    target = (n, "seems upset")
                    break
        if target is None and sp and sp[0] in self.present and \
                (now - sp[1]).total_seconds() <= 60.0:
            target = (sp[0], "talking with")
        if target is None and len(self.present) == 1:
            target = (self.present[0], "here")
        if target is None and self.strangers:
            target = ("someone", "someone it doesn't recognize is here")
        out = {"look_at": target[0], "why": target[1]} if target else \
            {"look_at": None, "why": "nobody here"}
        if out == self.attended:
            return None
        self.attended = out
        return out

    # ── talking ──────────────────────────────────────────────────────────────
    def hear(self, text):
        """Someone said something to it: plain words, or {"who", "text"}.
        Returns what the robot's dialogue should add to its system prompt:
        {"who", "heard", "context"}, or None. The context knows who else is
        in the room to hear the reply, and keeps what is private out of it.

        When someone it does not recognize says who they are ("Hi, I'm
        Ana"), or is introduced ("this is my friend Ana"), it meets them,
        and the result carries "introduced": {"name", "by"} so the robot's
        face recognition can learn that face. It is told, never guesses."""
        data = _payload(text)
        if not data or not isinstance(data.get("text"), str) or not data["text"].strip():
            return None
        who = data.get("who") if isinstance(data.get("who"), str) and data["who"].strip() else None
        said = data["text"].strip()
        self.speaking = (who, _clock_now())
        from ..wellbeing import calls_for_help
        if calls_for_help(said):
            whom = who or (self.present[0] if len(self.present) == 1 else None)
            self.mind.urgent('%s called for help: "%s"' % (whom or "Someone", said[:120]),
                             who=whom, where=self.where, source=self._source("/themind/heard"))
        from .. import outings
        out_now, whose = self.out(), who or (
            self.present[0] if len(self.present) == 1 and not self.strangers else None)
        answer = going = None
        try:   # what a grown-up who lives here says about going out (1.30)
            if whose and not out_now:
                answer = outings.heard_answer(self.mind, said, whose)
            elif whose and outings.may_decide(self.mind, whose) and COME_BACK.search(said):
                self.outside({"event": "heading home"}, told=False)
        except Exception:
            pass
        from ..conduct import is_stop
        if is_stop(said):
            # "Stop": quiet now, and what it offered is withdrawn. Not a
            # conversation to answer or learn from.
            self.mind.hush()
            withdrawn = None
            if self.wanted:
                withdrawn = self.wanted["id"]
                self.mind.acted(withdrawn, "declined", "told to stop")
                self.wanted = None
            self.heard = None
            return {"who": who, "heard": said, "stop": True, "withdrawn": withdrawn,
                    "present": list(self.present), "strangers": self.strangers,
                    "context": self.mind.context(said, who=who, present=self.present,
                                                 strangers=self.strangers)}
        # a voice in the street, with nobody it knows beside it, is a stranger's
        strangers = self.strangers or (out_now and whose is None)
        if whose and not out_now and answer is None:
            from .. import jobs
            try:   # "rake the leaves" is for the yard, not a trip (1.31)
                if jobs.heard(self.mind, said, whose, self.present) is None:
                    going = outings.heard_request(self.mind, said, whose, self.present)
            except Exception:
                pass
        if out_now and whose is None:   # "Hello, I'm Mrs. Lee" (1.31)
            name = outings.says_who(self.mind, said)
            if name:
                self.outside({"event": "met", "name": name, "said": True}, told=False)
        met = None
        intro = None if out_now and not outings.may_decide(self.mind, whose) else introduction(said)
        if intro:
            name, theirs = intro
            known = name in self.present or self.mind.people.entry(
                self.mind.people.resolve(name)).get("first_t") is not None
            if theirs and who is None and (self.strangers or known
                                           or not self.mind.people.primary_name):
                who = name                     # they told it who they are
                if self.strangers and name not in self.present:
                    met = {"name": name, "by": None}
            elif not theirs and self.strangers and name not in self.present and name != who:
                met = {"name": name, "by": who}
        if met:
            self.met[met["name"]] = _clock_now()
            self.mind.experience("I met %s." % met["name"], kind="happened", where=self.where,
                                 present=self.present + [met["name"]],
                                 source=self._source("/themind/heard"))
        present = list(self.present) + ([met["name"]] if met and
                                          met["name"] not in self.present else [])
        # an unnamed voice with someone unrecognized in the room could be theirs, even when
        # it introduces someone else ("this is my friend Max"): never taken for the household
        unrecognized = who is None and bool(strangers)
        self.heard = (who, said, present, unrecognized)   # the one just met heard it too
        out = {"who": who, "heard": said, "present": present,
               "strangers": bool(strangers and not met),
               "context": self.mind.context(said, who=who, present=present,
                                            strangers=strangers and not met),
               "style": self.mind.style(who, present, strangers and not met)}
        if out_now:   # the last look before its voice (`Talk`) needs these
            from ..freedom import private_words
            out["outside"] = {"private": private_words(self.mind)}
        elif going:
            out["going"] = going
        if met:
            out["introduced"] = met
        return out

    def said(self, text):
        """What the robot said aloud: plain words, or {"text", "reach_id"}.
        A reply to what it heard is learned from; something it brought up
        first is remembered as having been said."""
        data = _payload(text)
        if not data or not isinstance(data.get("text"), str) or not data["text"].strip():
            return None
        words = data["text"].strip()
        if data.get("reach_id") and self.mind.reached(data["reach_id"], words):
            if data["reach_id"] == self.offered:
                self.offered = None
            return "reached"
        rid = data.get("reach_id") or (self.offered if self.heard is None else None)
        if self.heard is not None:
            who, heard, present, unrecognized = self.heard
            self.heard = None
            from ..privacy import is_private, request
            if is_private(self.mind, self.where) and not request(heard):
                return "private"   # nothing said in a private room is learned
            self.mind.observe(heard, words, who=who, present=present, stranger=unrecognized)
            return "observed"
        if rid and self.mind.reached(rid, words):
            self.offered = None
            return "reached"
        return None

    def reach(self):
        """Something it would bring up first, to the one person in the room,
        as {"id", "text", "kind", "who", "messages"}: only when exactly one
        person is there to say it to, with nobody it doesn't know listening,
        and only once per offer.

        A reminder someone asked for comes first, as {"kind": "reminder", ...},
        whenever they are in the room and everyone else there heard it asked;
        then a message someone asked it to pass on ({"kind": "message"}),
        the same way (1.25). Alone with someone: checking in, then something
        about the house ({"kind": "home"}), a question, a goal of theirs
        ({"kind": "goal"}), then what it meant to bring up."""
        if not self.present or self.out():
            return None   # in the street it brings nothing up (1.30)
        due = self.mind.reminder(self.present, self.strangers)
        if due and due["id"] != self.offered:
            self.offered = due["id"]
            return dict(due, style=self.mind.style(due.get("who"), self.present, self.strangers))
        msg = self.mind.message_for(self.present, self.strangers)   # passing one on (1.25)
        if msg and msg["id"] != self.offered:
            self.offered = msg["id"]
            return dict(msg, style=self.mind.style(msg.get("who"), self.present, self.strangers))
        from .. import outings
        may = outings.offer(self.mind, self.present, self.strangers)   # "may I go?" (1.30)
        if may and may["id"] != self.offered:
            self.offered = may["id"]
            return dict(may, style=self.mind.style(may.get("who"), self.present, self.strangers))
        from .. import jobs, maps   # "I found a way to the bakery", "the leaves are done" (1.31)
        for more in (maps.offer(self.mind, self.present, self.strangers),
                     jobs.offer(self.mind, self.present, self.strangers)):
            if more and more["id"] != self.offered:
                self.offered = more["id"]
                return dict(more, style=self.mind.style(more.get("who"), self.present, self.strangers))
        if len(self.present) != 1 or self.strangers:
            return None
        care = self.mind.care(self.present, self.strangers)
        if care:
            self.offered = care["id"]
            return dict(care, style=self.mind.style(care.get("who"), self.present))
        house = self.mind.house_notice(self.present, self.strangers)   # the oven's on (1.25)
        if house:
            self.offered = house["id"]
            return dict(house, style=self.mind.style(house.get("who"), self.present))
        q = self.mind.curious(self.present, self.strangers)   # something it doesn't know (1.24)
        if q:
            self.offered = q["id"]
            return dict(q, style=self.mind.style(q.get("who"), self.present))
        g = self.mind.encourage(self.present, self.strangers)   # a goal of theirs (1.25)
        if g:
            self.offered = g["id"]
            return dict(g, style=self.mind.style(g.get("who"), self.present))
        who = self.present[0]
        r = self.mind.reach(None, who=who)
        if not r or r["id"] == self.offered:
            return None
        self.offered = r["id"]
        return dict(r, who=who, style=self.mind.style(who, self.present))

    # ── wanting ──────────────────────────────────────────────────────────────
    def intention(self):
        """Something it would like to do with its body, as {"id", "text",
        "kind", "target", "need", "expires"}: once per offer. Only an offer:
        whatever drives the robot decides, and says what came of it."""
        w = self.mind.intend()
        if not w or (self.wanted and w["id"] == self.wanted["id"]):
            return None
        self.wanted = w
        return w

    def acted(self, text):
        """What came of a want: {"id", "outcome": done|declined|failed, "note"}.
        Done is lived; declined is let go; failed is lived as trying."""
        data = _payload(text)
        if not data or not isinstance(data.get("id"), str):
            return False
        outcome = data.get("outcome")
        note = data.get("note") if isinstance(data.get("note"), str) else None
        if not self.mind.acted(data["id"], outcome, note):
            return False
        w = self.wanted if self.wanted and self.wanted["id"] == data["id"] else None
        if w and outcome == "done" and w.get("kind") == "go" and w.get("target") \
                and w.get("target_kind") in (None, "place"):
            self.where = w["target"]   # it went there: the arrival is already lived
        if w:
            self.wanted = None
        return True

    # ── showing how it is ────────────────────────────────────────────────────
    def mood(self):
        """How it is, for a face, lights or posture to show, when that has
        changed: a new label, or activation or energy moving by a tenth or
        more. None when it is much as it was."""
        m = self.mind.mood()
        last = self.shown
        if last is not None and m["label"] == last["label"] and \
                abs(m["activation"] - last["activation"]) < 0.1 and \
                ((m["energy"] is None) == (last["energy"] is None)) and \
                (m["energy"] is None or abs(m["energy"] - last["energy"]) < 0.1):
            return None
        self.shown = m
        return m

    def _on_its_mind(self):
        """What has its attention, for anyone looking at a dashboard: words
        only for what is nobody's in particular."""
        return [{"kind": i["kind"], "text": i["text"], "strength": i["strength"]}
                for i in self.mind.now(public=True)]

    def state(self):
        """How it is, for anyone watching: where, who, its body, its stage,
        its mood, what is on its mind (1.26: what may be said in front of
        everyone here, anything else only as its gist), and what it would
        like to do, if anything."""
        spot = self.mind.place()
        w = self.mind.intend()
        trip, job = self.mind.outing(), self.mind.job()
        return {"where": (spot or {}).get("name") or self.where, "present": list(self.present),
                "outing": {k: trip.get(k) for k in ("to", "state", "do", "why", "back_by")}
                if trip else None,
                "job": {k: job.get(k) for k in ("task", "state", "step", "why_not")} if job else None,
                "strangers": self.strangers,
                "body": [{"signal": n.replace("body ", "", 1), "level": lv, "note": note}
                         for n, lv, note in self.mind.sense_body({})],
                "stage": self.mind.stage().get("name"),
                "mood": self.mind.mood(),
                "on_its_mind": self._on_its_mind(),
                "would_like": {k: w.get(k) for k in ("id", "text", "kind", "target")}
                if w else None}
