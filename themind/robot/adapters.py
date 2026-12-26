"""Plug-in perception: what a robot's own perception stack reports, turned
into what the bridge listens for.

Robots already have perception: a pose from odometry or localization, an
object detector, face or speaker recognition, speech-to-text, a sound
classifier. None of them speak in moments. A detector says "cup, 0.91"
thirty times a second; a mind should live through seeing the cup once. This
is the half that knows nothing about ROS: plain values in (a pose, a list of
labels, a name, a line of text, all with a time in seconds), and out only
what is worth living through, in the shapes the bridge's topics take.
The ROS 2 package's `perception.py` is the thin node around it;
`themind.robot.RobotMind` uses it directly.

The same contracts as the rest of theMind hold here:
- It is told, never guesses. A face nobody recognized is nobody; it never
  becomes a name. A person-shaped detection is not a person it knows.
- A flood earns nothing. What a sensor repeats is one moment, not hundreds.
- It never moves anything. Every output is something that happened.
"""
import difflib
import json
import math
import re
import threading


def _finite(v):
    try:
        v = float(v)
    except Exception:
        return None
    return None if math.isnan(v) or math.isinf(v) else v


class Steady:
    """A clock that never runs backwards. A simulation that is reset, or a
    recording played on a loop, jumps back to its start; to whoever lives
    through it, time simply goes on from where it was. Less than a second back
    is no reset, only two threads that read the clock at once: that waits
    where it is, and adds nothing.

        steady = Steady()
        now = steady(ros_seconds)"""

    def __init__(self):
        self._last, self._add, self._one = None, 0.0, threading.Lock()

    def __call__(self, t):
        with self._one:
            t += self._add
            if self._last is not None and t < self._last:
                if self._last - t >= 1.0:
                    self._add += self._last - t
                t = self._last
            self._last = t
            return t


def label_name(label):
    """A detector's class label as words: 'apple_tree' -> 'apple tree'."""
    text = re.sub(r"[_\-]+", " ", str(label or "")).strip()
    text = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", text)   # 'pottedPlant' -> 'potted Plant'
    return " ".join(text.split()).lower()[:60]


# Labels that mean "someone is there", never a thing it saw. Who they are is
# for recognition to say, by name, and only by name.
PERSON_LABELS = {"person", "people", "human", "face", "pedestrian", "man", "woman", "child"}
# What a recognizer says when it does not know who it is.
UNKNOWN_NAMES = {"", "unknown", "unknown person", "unrecognized", "none", "null", "?",
                 "nobody", "person", "face", "stranger"}


# ── where it is: a pose, and the zones you named ─────────────────────────────
class Zones:
    """Named zones on the robot's map, from a JSON file or dict:

        {"zones": [
          {"name": "kitchen", "min": [-6, -3], "max": [-2, 3]},
          {"name": "garden", "polygon": [[2, -3], [8, -3], [8, 3], [2, 3]]}
        ]}

    `feed(x, y, t)` returns a place name when the robot has settled in a
    zone other than the one it last reported: inside it for `settle`
    seconds. Between zones (a corridor, a doorway) nothing changes: it is
    still where it last was.

    `poll(t)`, about once a second, settles it from the last pose when no
    new one comes (1.25.1): a localizer like AMCL goes quiet while the robot
    stands still, so a robot parked in a room is still placed there. When
    the clock goes back (a recording replayed on a loop, a simulation
    reset), the settling starts again from the new time instead of waiting
    for one that may never come."""

    def __init__(self, spec, settle=1.0):
        if isinstance(spec, str):
            with open(spec, encoding="utf-8") as f:
                spec = json.load(f)
        self.zones = []
        self.private = []   # rooms marked "private": true, where nothing is kept
        self.outside = []   # zones marked "outside": true, beyond the home (1.30)
        for z in (spec or {}).get("zones") or []:
            name = " ".join(str(z.get("name") or "").split())[:60]
            if not name:
                continue
            if z.get("private") is True:
                self.private.append(name)
            if z.get("outside") is True:
                self.outside.append(name)
            if isinstance(z.get("polygon"), list) and len(z["polygon"]) >= 3:
                pts = [(_finite(p[0]), _finite(p[1])) for p in z["polygon"]
                       if isinstance(p, (list, tuple)) and len(p) >= 2]
                if len(pts) >= 3 and all(a is not None and b is not None for a, b in pts):
                    self.zones.append((name, "polygon", pts))
            elif isinstance(z.get("min"), list) and isinstance(z.get("max"), list):
                lo = [_finite(v) for v in z["min"][:2]]
                hi = [_finite(v) for v in z["max"][:2]]
                if None not in lo and None not in hi and len(lo) == len(hi) == 2:
                    self.zones.append((name, "box", (min(lo[0], hi[0]), min(lo[1], hi[1]),
                                                     max(lo[0], hi[0]), max(lo[1], hi[1]))))
        self.settle = float(settle)
        self.reported = None
        self._candidate = None   # (name, since)
        self._here = None        # the zone of the last pose (None: between zones, or none yet)

    def center(self, name):
        """The middle of a named zone, (x, y), or None: somewhere to send a
        robot that wants to go there. Names match without regard to case."""
        key = " ".join(str(name or "").split()).lower()
        for zname, kind, shape in self.zones:
            if zname.lower() != key:
                continue
            if kind == "box":
                x0, y0, x1, y1 = shape
                return ((x0 + x1) / 2.0, (y0 + y1) / 2.0)
            area = cx = cy = 0.0
            for (xa, ya), (xb, yb) in zip(shape, shape[1:] + shape[:1]):
                cross = xa * yb - xb * ya
                area += cross
                cx += (xa + xb) * cross
                cy += (ya + yb) * cross
            if abs(area) < 1e-12:
                return (sum(p[0] for p in shape) / len(shape), sum(p[1] for p in shape) / len(shape))
            return (cx / (3.0 * area), cy / (3.0 * area))
        return None

    def zone_at(self, x, y):
        for name, kind, shape in self.zones:
            if kind == "box":
                x0, y0, x1, y1 = shape
                if x0 <= x <= x1 and y0 <= y <= y1:
                    return name
            elif _inside(shape, x, y):
                return name
        return None

    def feed(self, x, y, t):
        x, y, t = _finite(x), _finite(y), _finite(t)
        if x is None or y is None or t is None:
            return None
        self._here = self.zone_at(x, y)
        return self._settle(self._here, t)

    def poll(self, t):
        """No new pose since the last one: still where that pose put it.
        Returns a place name when that settles it somewhere new, else None."""
        t = _finite(t)
        if t is None:
            return None
        return self._settle(self._here, t)

    def _settle(self, name, t):
        if name is None or name == self.reported:
            self._candidate = None
            return None
        if self._candidate is None or self._candidate[0] != name or t < self._candidate[1]:
            self._candidate = (name, t)   # new here, or the clock went back: from now
        if t - self._candidate[1] >= self.settle:
            self.reported = name
            self._candidate = None
            return name
        return None


def _inside(pts, x, y):
    """Ray casting: is (x, y) inside the polygon?"""
    inside = False
    j = len(pts) - 1
    for i in range(len(pts)):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-12) + xi:
            inside = not inside
        j = i
    return inside


# ── what it sees: an object detector ─────────────────────────────────────────
class Sightings:
    """An object detector's labels, as things it saw. A label counts once it
    has been seen, above `min_score`, in `min_frames` frames within `window`
    seconds; then it is one moment ("I saw the cup."), and not again in the
    same place for `cooldown` seconds. People are never things: a person
    label is left to recognition, which names them or says nothing.

    What the mind expects to find is recognized a little sooner (`expect`,
    1.26): one frame less, never a lower score and never fewer than two, so
    expecting something can make it quicker to see and never makes it up."""

    def __init__(self, min_score=0.5, min_frames=3, window=2.0, cooldown=1800.0,
                 ignore=()):
        self.min_score = float(min_score)
        self.min_frames = max(1, int(min_frames))
        self.window = float(window)
        self.cooldown = float(cooldown)
        self.ignore = {label_name(i) for i in ignore if label_name(i)} | PERSON_LABELS
        self.expected = set()   # what the mind pictures where it is now
        self._frames = {}   # label -> [t, ...] recent frames it was in
        self._said = {}     # (label, place) -> t it was last reported

    def expect(self, names):
        """What the mind pictures here (`mind.expecting(place)`); replaces
        what it expected before."""
        self.expected = {label_name(n) for n in names or [] if label_name(n)}

    def feed(self, detections, t, where=None):
        """`detections`: [(label, score), ...] from one frame. Returns the
        labels to report now, as words."""
        t = _finite(t)
        if t is None:
            return []
        seen = set()
        for item in detections or []:
            try:
                label, score = item
            except Exception:
                continue
            name, score = label_name(label), _finite(score)
            if not name or name in self.ignore or score is None or score < self.min_score:
                continue
            seen.add(name)
        out = []
        for name in sorted(seen):
            frames = [f for f in self._frames.get(name, []) if t - f <= self.window] + [t]
            self._frames[name] = frames[-self.min_frames * 4:]
            need = self.min_frames
            if name in self.expected:
                need = max(min(2, need), need - 1)
            if len(frames) < need:
                continue
            key = (name, where)
            last = self._said.get(key)
            if last is not None and t - last < self.cooldown:
                continue
            self._said[key] = t
            out.append(name)
        for name in list(self._frames):   # forget what has not been seen for a while
            if name not in seen and self._frames[name] and t - self._frames[name][-1] > self.window:
                del self._frames[name]
        return out

    @staticmethod
    def moment(name, source="camera"):
        return {"text": "I saw the %s." % name, "kind": "saw", "source": source,
                "entities": [name]}


# ── who is there: face or person recognition ─────────────────────────────────
class Presence:
    """Who is in the room, from whatever recognizes people by name. Someone
    is there once recognized for `settle` seconds, and gone once not seen for
    `gone` seconds, so a face turning away is not someone leaving. An
    unrecognized face never becomes a name, but it is not nothing either:
    `strangers` says someone it does not know is there, settled and gone the
    same way, because a stranger can hear. `feed` returns the whole list of
    names when it or `strangers` changes, else None."""

    STRANGER = "\0stranger"

    def __init__(self, settle=1.0, gone=15.0):
        self.settle = float(settle)
        self.gone = float(gone)
        self._first = {}   # name -> first seen in this run of sightings
        self._last = {}    # name -> last seen
        self.present = []
        self.strangers = False
        self._as = None      # the name an unrecognized face here has said it has
        self._as_t = None

    def feed(self, names, t):
        t = _finite(t)
        if t is None:
            return None
        for n in names or []:
            if not isinstance(n, str):
                continue
            n = " ".join(n.split())[:80]
            if n.lower() in UNKNOWN_NAMES:
                if self._as:
                    self._as_t = t
                    n = self._as        # the one who just told it their name
                else:
                    n = self.STRANGER   # someone, unrecognized: never a name
            if n not in self._last or t - self._last[n] > self.gone:
                self._first[n] = t
            self._last[n] = t
        return self.tick(t)

    def tick(self, t):
        """Time passing with nobody seen: someone may have left."""
        t = _finite(t)
        if t is None:
            return None
        if self._as and t - (self._as_t or t) > self.gone:
            self._as = None     # the face that said its name has gone
        now = []
        for n in list(self.present) + ([self.STRANGER] if self.strangers else []):
            if t - self._last.get(n, -1e18) <= self.gone:
                now.append(n)
        for n, first in self._first.items():
            if n not in now and t - self._last.get(n, -1e18) <= self.gone \
                    and self._last[n] - first >= self.settle:
                now.append(n)
        strangers = self.STRANGER in now
        now = [n for n in now if n != self.STRANGER]
        if now != self.present or strangers != self.strangers:
            self.present, self.strangers = now, strangers
            return list(now)
        return None

    def introduce(self, name, t):
        """The someone it did not recognize has said who they are (or was
        introduced). Until recognition knows their face, an unrecognized
        face here is them, not a stranger. Returns the list of names if that
        changed who is here, else None."""
        name = " ".join(str(name or "").split())[:80]
        t = _finite(t)
        if not name or t is None or name.lower() in UNKNOWN_NAMES:
            return None
        first = self._first.pop(self.STRANGER, None)
        last = self._last.pop(self.STRANGER, None)
        if last is not None:
            self._first[name] = min(first, self._first.get(name, first))
            self._last[name] = max(last, self._last.get(name, last))
            if name not in self.present:
                self.present.append(name)   # they have been here all along
            self.strangers = False
            changed = True
        else:
            changed = False
        self._as, self._as_t = name, t
        return list(self.present) if changed else None


# ── what it hears: speech-to-text, and who said it ───────────────────────────
class Speech:
    """Speech-to-text, with a speaker recognizer if the robot has one. A line
    of text becomes what someone said to it, named by the speaker the
    recognizer reported within `speaker_window` seconds. A speaker it did not
    recognize is not named, and the bridge takes an unnamed speaker to be the
    person the mind usually talks with, as everywhere in theMind. Its own
    voice, if the robot reports what it is saying, is never heard as someone
    else's: word for word within half a minute, or, while it is still
    speaking and just after, anything close to what it is saying. Real
    speech-to-text garbles its own voice coming back ("it's on the desk in
    the study" returns as "it's on the best in the study"); a robot with echo
    cancellation never sends it back at all."""

    ECHO_SECONDS = 30.0      # word for word, this long after it said it
    WORDS_PER_SECOND = 2.5   # how fast a voice says its lines, roughly
    CATCH_UP = 3.0           # how far behind speech-to-text may be
    CLOSE = 0.5              # how alike a garbled echo still is

    def __init__(self, speaker_window=3.0, min_words=1):
        self.speaker_window = float(speaker_window)
        self.min_words = max(1, int(min_words))
        self._speaker = None   # (name, t)
        self._saying = []      # [(words, t)]: what the robot itself said lately

    def speaker(self, name, t):
        name = " ".join(str(name or "").split())[:80]
        t = _finite(t)
        if t is None:
            return
        self._speaker = (None if name.lower() in UNKNOWN_NAMES else name, t)

    def saying(self, text, t):
        words, t = _plain(text), _finite(t)
        if words and t is not None:
            self._saying = [x for x in self._saying if t - x[1] < self.ECHO_SECONDS][-2:]
            self._saying.append((words, t))

    def own_voice(self, text, t):
        """Is this its own voice, coming back through the microphone?"""
        heard = _plain(text)
        if not heard or t is None:
            return False
        for said, at in self._saying:
            since = t - at
            if since < -1.0 or since >= self.ECHO_SECONDS:
                continue
            if (" %s " % heard) in (" %s " % said):
                return True
            talking = max(2.0, len(said.split()) / self.WORDS_PER_SECOND) + self.CATCH_UP
            if since < talking and difflib.SequenceMatcher(None, heard, said).ratio() >= self.CLOSE:
                return True
        return False

    def feed(self, text, t):
        """Returns {"who", "text"} for the bridge's heard topic, or None."""
        text = " ".join(str(text or "").split())[:2000]
        t = _finite(t)
        if t is None or len(text.split()) < self.min_words:
            return None
        if self.own_voice(text, t):
            return None   # its own voice, coming back through the microphone
        who = None
        if self._speaker and t - self._speaker[1] <= self.speaker_window:
            who = self._speaker[0]
        out = {"text": text}
        if who:
            out["who"] = who
        return out


# ── what it hears that is not speech: a sound classifier ─────────────────────
class Sounds:
    """A sound classifier's labels ("dog bark", "doorbell", "glass breaking"),
    as things it heard. A label counts above `min_score`, once per place in
    `cooldown` seconds; speech and silence are not sounds to live through."""

    IGNORE = {"speech", "silence", "noise", "background", "background noise", "white noise",
              "inside", "outside", "music"}

    def __init__(self, min_score=0.5, cooldown=600.0, ignore=()):
        self.min_score = float(min_score)
        self.cooldown = float(cooldown)
        self.ignore = self.IGNORE | {label_name(i) for i in ignore}
        self._said = {}

    def feed(self, label, score, t, where=None):
        name, score, t = label_name(label), _finite(score), _finite(t)
        if not name or name in self.ignore or t is None:
            return None
        if score is not None and score < self.min_score:
            return None
        last = self._said.get((name, where))
        if last is not None and t - last < self.cooldown:
            return None
        self._said[(name, where)] = t
        return name

    @staticmethod
    def moment(name, source="microphone"):
        return {"text": "I heard %s." % _with_article(name), "kind": "heard", "source": source,
                "entities": [name]}


def _plain(text):
    """Words only, lower case: how speech-to-text and a script can agree."""
    return " ".join(re.sub(r"[^a-z0-9' ]+", " ", str(text or "").lower().replace("’", "'"))
                    .split())


def _with_article(name):
    if re.match(r"^(?:a|an|the|some)\b", name):
        return name
    return ("an " if name[:1] in "aeiou" else "a ") + name


# ── touch: what touched it, where, and who ───────────────────────────────────
_TOUCHED = {"pat": "patted", "tap": "tapped", "stroke": "stroked", "pet": "petted",
            "hold": "held", "squeeze": "squeezed", "push": "pushed", "poke": "poked",
            "hit": "hit", "kick": "kicked", "brush": "brushed against", "touch": "touched",
            "grab": "grabbed", "tickle": "tickled", "nudge": "nudged"}
LIFT, SET_DOWN = ("lifted", "picked up", "pickup", "lift"), ("set down", "put down", "down",
                                                              "set_down", "put_down")


def touch_words(kind, part=None, by=None):
    """The moment, in plain words: 'Sam patted my head.', 'Someone held my
    hand.', 'Ana hugged me.', 'I was picked up.'"""
    kind = " ".join(str(kind or "touch").replace("_", " ").split()).lower()
    part = " ".join(str(part or "").replace("_", " ").split()).lower()
    who = by if by else None
    if kind in ("hug", "hugged"):
        return "%s hugged me." % (who or "Someone")
    if kind in ("handshake", "shake hands", "shook hands"):
        return "%s shook my hand." % (who or "Someone")
    if kind in LIFT:
        return "%s picked me up." % who if who else "I was picked up."
    if kind in SET_DOWN:
        return "%s put me down." % who if who else "I was put down."
    if kind in ("bump", "bumped", "collision"):
        if who:
            return "%s bumped into me." % who
        return "My %s bumped into something." % part if part else "I bumped into something."
    verb = _TOUCHED.get(kind) or _TOUCHED.get(kind.rstrip("ed")) or "touched"
    return "%s %s my %s." % (who or "Someone", verb, part) if part else \
        "%s %s me." % (who or "Someone", verb)


class Touch:
    """Touch events, as moments: the same touch again within `cooldown`
    seconds is one moment, not many (a hand resting on its head is held,
    not patted forty times)."""

    INTENSITY = {"hug": 0.7, "hit": 0.9, "kick": 0.9, "push": 0.6, "bump": 0.4, "pat": 0.5,
                 "hold": 0.6, "stroke": 0.5, "handshake": 0.5}

    def __init__(self, cooldown=20.0):
        self.cooldown = float(cooldown)
        self._last = {}

    def feed(self, kind, part=None, by=None, t=0.0, force=None):
        """Returns (text, intensity) for a new moment, else None."""
        t = _finite(t) or 0.0
        key = (str(kind or "").lower(), str(part or "").lower(), str(by or "").lower())
        last = self._last.get(key)
        self._last[key] = t
        if last is not None and t - last < self.cooldown:
            return None
        f = _finite(force)
        k = str(kind or "touch").lower()
        intensity = max(0.0, min(1.0, f)) if f is not None else self.INTENSITY.get(k, 0.5)
        return touch_words(kind, part, by), intensity


# ── how people seem: an expression recognizer, a voice-emotion recognizer ────
def _feeling(label):
    from ..feelings import word
    return word(label)


class Expressions:
    """A facial-expression recognizer, frame by frame, as how someone
    seemed: a feeling counts once it has held on the same face for `hold`
    seconds above `min_score`, and is not said again of them for `cooldown`
    seconds. Neutral, unknown labels and faces nobody recognized are
    nothing."""

    def __init__(self, min_score=0.5, hold=1.5, cooldown=300.0):
        self.min_score = float(min_score)
        self.hold = float(hold)
        self.cooldown = float(cooldown)
        self._since = {}   # who -> (feeling, first t)
        self._said = {}    # (who, feeling) -> t

    def feed(self, faces, t):
        """`faces`: [(who, label, score), ...] from one frame. Returns
        [(who, feeling, score)] to report now."""
        t = _finite(t)
        if t is None:
            return []
        out, seen = [], set()
        for item in faces or []:
            try:
                who, label, score = item
            except Exception:
                continue
            who = " ".join(str(who or "").split())[:80]
            score = _finite(score)
            if not who or who.lower() in UNKNOWN_NAMES or who in seen:
                continue
            seen.add(who)
            feeling = _feeling(label) if score is None or score >= self.min_score else None
            if not feeling:
                self._since.pop(who, None)
                continue
            was = self._since.get(who)
            if not was or was[0] != feeling:
                self._since[who] = (feeling, t)
                continue
            if t - was[1] < self.hold:
                continue
            last = self._said.get((who, feeling))
            if last is not None and t - last < self.cooldown:
                continue
            self._said[(who, feeling)] = t
            out.append((who, feeling, score))
        for who in list(self._since):   # a face gone from view starts over
            if who not in seen:
                del self._since[who]
        return out


class VoiceTone:
    """A voice-emotion recognizer, one label per utterance, as how someone
    sounded: above `min_score`, and not said again of them for `cooldown`
    seconds."""

    def __init__(self, min_score=0.5, cooldown=120.0):
        self.min_score = float(min_score)
        self.cooldown = float(cooldown)
        self._said = {}

    def feed(self, who, label, score, t):
        t, score = _finite(t), _finite(score)
        who = " ".join(str(who or "").split())[:80]
        if t is None or not who or who.lower() in UNKNOWN_NAMES:
            return None
        if score is not None and score < self.min_score:
            return None
        feeling = _feeling(label)
        if not feeling:
            return None
        last = self._said.get((who, feeling))
        if last is not None and t - last < self.cooldown:
            return None
        self._said[(who, feeling)] = t
        return (who, feeling, score)


class Activities:
    """An activity recognizer, frame by frame, as what someone was doing:
    an activity counts once it has held on the same person for `hold`
    seconds (a fall, `fall_hold`, at once), and is said again every `again`
    seconds while it goes on, so "still lying down" stays true. Faces nobody
    recognized, and activities it has no word for, are nothing."""

    def __init__(self, hold=2.0, again=600.0, fall_hold=0.5, min_score=0.5):
        self.hold, self.again, self.fall_hold = float(hold), float(again), float(fall_hold)
        self.min_score = float(min_score)
        self._since = {}   # who -> (activity, first t)
        self._said = {}    # (who, activity) -> t

    def feed(self, people, t):
        """`people`: [(who, label, score), ...] from one frame. Returns
        [(who, activity)] to report now."""
        from ..wellbeing import word
        from ..pets import care_label
        t = _finite(t)
        if t is None:
            return []
        out, seen = [], set()
        for item in people or []:
            try:
                who, label, score = item
            except Exception:
                continue
            who = " ".join(str(who or "").split())[:80]
            score = _finite(score)
            if not who or who.lower() in UNKNOWN_NAMES or who in seen:
                continue
            seen.add(who)
            act = (word(label) or care_label(label)) \
                if score is None or score >= self.min_score else None   # a pet fed (1.23)
            if not act:
                self._since.pop(who, None)
                continue
            was = self._since.get(who)
            if not was or was[0] != act:
                self._since[who] = was = (act, t)
            if t - was[1] < (self.fall_hold if act == "fell" else self.hold):
                continue
            last = self._said.get((who, act))
            if last is not None and t - last < self.again:
                continue
            self._said[(who, act)] = t
            out.append((who, act))
        for who in list(self._since):
            if who not in seen:
                del self._since[who]
        return out


def parse_expressions(text):
    """[(who, label, score)] from JSON: one {"who" or "name", "label" or
    "expression" or "feeling", "score"}, or a list of them."""
    try:
        data = json.loads(text) if isinstance(text, str) else text
    except Exception:
        return []
    if isinstance(data, dict):
        data = [data]
    out = []
    for d in data if isinstance(data, list) else []:
        if not isinstance(d, dict):
            continue
        who = d.get("who") or d.get("name")
        label = d.get("label") or d.get("expression") or d.get("feeling") or d.get("emotion") \
            or d.get("activity")
        if isinstance(who, str) and isinstance(label, str):
            out.append((who, label, d.get("score")))
    return out


# ── meeting someone: "I'm Ana", "this is my friend Ana" ─────────────────────
_NAME = r"([A-Z][a-z'\u00C0-\u017F]+(?:-[A-Z][a-z'\u00C0-\u017F]+)?)"
_SELF = re.compile(r"(?:^|[.!?,]\s*|\b(?i:hi|hello|hey|oh)\b,?\s+)"
                   r"(?i:i'm|i am|my name is|my name's|call me|you can call me)\s+" + _NAME + r"\b")
_OTHER = re.compile(r"\b(?i:this is|meet|here's|say hi to|say hello to)\s+"
                    r"(?:(?i:my)\s+(?i:friend|sister|brother|mom|mum|mother|dad|father|wife|"
                    r"husband|partner|son|daughter|cousin|aunt|uncle|colleague|coworker|"
                    r"neighbor|neighbour|roommate|boss|girlfriend|boyfriend|grandma|grandpa|"
                    r"niece|nephew|kid|teacher|doctor)\s+)?" + _NAME + r"\b")
# Capitalized words that follow "I'm" or "this is" without being anyone.
NOT_NAMES = {
    "Sorry", "Fine", "Good", "Great", "Not", "Here", "Back", "Home", "Just", "So", "Very",
    "Really", "Going", "Tired", "Happy", "Glad", "Sure", "Okay", "Ok", "Ready", "Done", "The",
    "A", "An", "In", "On", "At", "From", "Hungry", "Late", "Busy", "Free", "Alright", "Afraid",
    "Still", "Also", "Only", "Always", "Never", "Thinking", "Trying", "Looking", "Off", "Out",
    "Up", "Down", "Over", "Fun", "Amazing", "Awesome", "Nice", "Cool", "Weird", "Crazy",
    "Lucky", "Sad", "Scared", "Excited", "Nervous", "Bored", "Cold", "Hot", "Sick", "Well",
    "What", "It", "That", "This", "Me", "You", "Him", "Her", "Them", "Us", "Everyone",
    "Nobody", "Somebody", "Someone", "Mine", "Yours", "Robot", "Pip", "Monday", "Tuesday",
    "Wednesday", "Thursday", "Friday", "Saturday", "Sunday", "Today", "Tomorrow", "Tonight",
    "Hi", "Hello", "Hey", "Yes", "No", "Yeah", "Nope", "Why", "How", "Who", "Where", "When",
    "Exhausted", "Stuck", "Lost", "Starving", "Finished", "Leaving", "Coming", "Staying",
    "American", "English", "British", "Canadian", "French", "German", "Spanish", "Italian"}


def introduction(text):
    """Someone saying who they are, or introducing someone: ("Ana", True)
    for "Hi, I'm Ana", ("Ana", False) for "this is my friend Ana", else
    None. Only a capitalized name counts, as speech-to-text writes names,
    and only one that is not a common word."""
    text = str(text or "")
    for pattern, mine in ((_SELF, True), (_OTHER, False)):
        for m in pattern.finditer(text):
            name = m.group(1)
            if name not in NOT_NAMES and len(name) >= 2:
                return name, mine
    return None


def parse_label(text):
    """A label message: plain 'dog bark', or {"label", "score"}. -> (label, score)."""
    text = (text or "").strip()
    if not text:
        return None, None
    if text.startswith("{"):
        try:
            data = json.loads(text)
        except Exception:
            return None, None
        if not isinstance(data, dict):
            return None, None
        return data.get("label") or data.get("class") or data.get("class_id"), data.get("score")
    return text, None


def parse_names(text):
    """A names message: ["Sam", "Ana"], or "Sam, Ana", or one name."""
    text = (text or "").strip()
    if not text:
        return []
    if text.startswith(("[", "{")):
        try:
            data = json.loads(text)
        except Exception:
            return []
        return [n for n in data if isinstance(n, str)] if isinstance(data, list) else []
    return [n.strip() for n in text.split(",") if n.strip()]
