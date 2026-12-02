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
import json
import math
import re


def _finite(v):
    try:
        v = float(v)
    except Exception:
        return None
    return None if math.isnan(v) or math.isinf(v) else v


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
    still where it last was."""

    def __init__(self, spec, settle=1.0):
        if isinstance(spec, str):
            with open(spec, encoding="utf-8") as f:
                spec = json.load(f)
        self.zones = []
        for z in (spec or {}).get("zones") or []:
            name = " ".join(str(z.get("name") or "").split())[:60]
            if not name:
                continue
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
        name = self.zone_at(x, y)
        if name is None or name == self.reported:
            self._candidate = None
            return None
        if self._candidate is None or self._candidate[0] != name:
            self._candidate = (name, t)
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
    label is left to recognition, which names them or says nothing."""

    def __init__(self, min_score=0.5, min_frames=3, window=2.0, cooldown=1800.0,
                 ignore=()):
        self.min_score = float(min_score)
        self.min_frames = max(1, int(min_frames))
        self.window = float(window)
        self.cooldown = float(cooldown)
        self.ignore = {label_name(i) for i in ignore if label_name(i)} | PERSON_LABELS
        self._frames = {}   # label -> [t, ...] recent frames it was in
        self._said = {}     # (label, place) -> t it was last reported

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
            if len(frames) < self.min_frames:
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
    unrecognized face is nobody: it never becomes a name. `feed` returns the
    whole list when it changes, else None."""

    def __init__(self, settle=1.0, gone=15.0):
        self.settle = float(settle)
        self.gone = float(gone)
        self._first = {}   # name -> first seen in this run of sightings
        self._last = {}    # name -> last seen
        self.present = []

    def feed(self, names, t):
        t = _finite(t)
        if t is None:
            return None
        for n in names or []:
            if not isinstance(n, str):
                continue
            n = " ".join(n.split())[:80]
            if n.lower() in UNKNOWN_NAMES:
                continue
            if n not in self._last or t - self._last[n] > self.gone:
                self._first[n] = t
            self._last[n] = t
        return self.tick(t)

    def tick(self, t):
        """Time passing with nobody seen: someone may have left."""
        t = _finite(t)
        if t is None:
            return None
        now = []
        for n in list(self.present):
            if t - self._last.get(n, -1e18) <= self.gone:
                now.append(n)
        for n, first in self._first.items():
            if n not in now and t - self._last.get(n, -1e18) <= self.gone \
                    and self._last[n] - first >= self.settle:
                now.append(n)
        if now != self.present:
            self.present = now
            return list(now)
        return None


# ── what it hears: speech-to-text, and who said it ───────────────────────────
class Speech:
    """Speech-to-text, with a speaker recognizer if the robot has one. A line
    of text becomes what someone said to it, named by the speaker the
    recognizer reported within `speaker_window` seconds. A speaker it did not
    recognize is not named, and the bridge takes an unnamed speaker to be the
    person the mind usually talks with, as everywhere in theMind. Its own
    voice, if the robot reports what it is saying, is never heard as someone
    else's."""

    def __init__(self, speaker_window=3.0, min_words=1):
        self.speaker_window = float(speaker_window)
        self.min_words = max(1, int(min_words))
        self._speaker = None   # (name, t)
        self._saying = None    # (text, t): what the robot itself is saying

    def speaker(self, name, t):
        name = " ".join(str(name or "").split())[:80]
        t = _finite(t)
        if t is None:
            return
        self._speaker = (None if name.lower() in UNKNOWN_NAMES else name, t)

    def saying(self, text, t):
        self._saying = (_plain(text), _finite(t))

    def feed(self, text, t):
        """Returns {"who", "text"} for the bridge's heard topic, or None."""
        text = " ".join(str(text or "").split())[:2000]
        t = _finite(t)
        if t is None or len(text.split()) < self.min_words:
            return None
        if self._saying and self._saying[1] is not None and t - self._saying[1] < 30.0 \
                and _plain(text) and (" %s " % _plain(text)) in (" %s " % self._saying[0]):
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
