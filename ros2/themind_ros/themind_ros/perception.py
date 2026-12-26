"""The perception node: your robot's own perception, plugged into the bridge.

    ros2 run themind_ros perception --ros-args -p zones:=/home/robot/zones.json

Robots already see and hear: a pose from odometry or localization, an object
detector, face or speaker recognition, speech-to-text, a sound classifier.
This node listens to them in their own message types and publishes only what
is worth living through, on the topics the bridge already listens to. A
detector repeating "cup" thirty times a second becomes one moment, "I saw the
cup."; a face turning away for a second is not someone leaving. Use any of
it, or none: a topic nobody publishes on costs nothing.

What it listens to (each topic is a parameter; set one to "" to turn it off):

    pose_topic        nav_msgs/Odometry (pose_type "odometry", the default),
                      geometry_msgs/PoseWithCovarianceStamped ("covariance",
                      as AMCL publishes) or PoseStamped ("pose"). Only used
                      with a `zones` file, which names the places on the map.
                      A localizer that goes quiet while the robot stands
                      still is fine: the last pose still places it.
    detections_topic  vision_msgs/Detection2DArray (or Detection3DArray with
                      detections_type "3d"): things it saw, by class label
    faces_topic       who it recognizes: std_msgs/String with names, as
                      ["Sam", "Ana"] or "Sam, Ana" (faces_type "names"), or
                      vision_msgs/Detection2DArray whose class ids are names
                      (faces_type "detections")
    speech_topic      std_msgs/String: what speech-to-text heard
    speaker_topic     std_msgs/String: who speaker recognition says spoke
    sounds_topic      std_msgs/String: a sound classifier's label, plain or
                      {"label", "score"}
    expressions_topic std_msgs/String: a facial-expression recognizer, one
                      frame: {"who", "label", "score"} or a list of them
                      ("who" the recognized name; "label" happy, sad, angry,
                      fear, surprise, ...)
    activities_topic  std_msgs/String: an activity recognizer, one frame:
                      {"who", "activity", "score"} or a list of them
                      (eating, lying down, taking medicine, fallen, ...)
    voice_emotion_topic  std_msgs/String: a voice-emotion recognizer's label
                      for what was just said, plain or {"label", "score"},
                      or {"who", "label", "score"}; without "who", it is
                      whoever speaker recognition last named

What it publishes, for the bridge (std_msgs/String):

    /themind/place        when the robot settles in a zone it has not just reported
    /themind/present      who is in the room, when that changes: a list of names,
                          or {"names": [...], "strangers": true} when a face it
                          does not recognize is there too
    /themind/experience   "I saw the cup.", "I heard a doorbell."
    /themind/heard        {"who", "text"} for each line someone says to it
    /themind/activity     {"who", "activity"}: what someone was doing, once it
                          has held for two seconds (a fall at once), and again
                          every ten minutes while it goes on
    /themind/seems        {"who", "feeling", "source", "score"}: how someone
                          looked (a feeling held on their face for a moment) or
                          sounded, once, not thirty times a second

It never commands anything, and it never guesses: a face nobody recognized
never becomes a name (though it does count as someone who can hear), and a
person-shaped detection is never a thing it saw. When the bridge says that
someone it did not recognize has told it their name (/themind/introduced),
that unrecognized face is taken to be them until your recognizer learns it. And
when the bridge says what the mind pictures where it has just arrived
(/themind/expecting), those things are recognized one frame sooner.
"""
import json

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy, qos_profile_sensor_data
from std_msgs.msg import String

from .adapters import (Zones, Sightings, Presence, Speech, Sounds, Expressions, VoiceTone,
                       Activities, parse_label, parse_names, parse_expressions)
from .sturdy import SturdyNode

PARAMS = (
    ("zones", ""), ("pose_topic", "odom"), ("pose_type", "odometry"), ("settle_seconds", 1.0),
    ("detections_topic", "detections"), ("detections_type", "2d"), ("min_score", 0.5),
    ("min_frames", 3), ("seen_window_seconds", 2.0), ("seen_cooldown_seconds", 1800.0),
    ("ignore_labels", ""),
    ("faces_topic", "themind/faces"), ("faces_type", "names"), ("present_seconds", 1.0),
    ("gone_seconds", 15.0),
    ("speech_topic", "speech/text"), ("speaker_topic", "speech/speaker"),
    ("speaker_window_seconds", 3.0),
    ("sounds_topic", "audio/label"), ("sound_min_score", 0.5),
    ("sound_cooldown_seconds", 600.0),
    ("expressions_topic", "faces/expression"), ("voice_emotion_topic", "speech/emotion"),
    ("feeling_min_score", 0.5), ("expression_hold_seconds", 1.5),
    ("activities_topic", "people/activity"),
)


def _labels(msg):
    """(label, score) for every hypothesis in a Detection2DArray/3DArray."""
    out = []
    for det in getattr(msg, "detections", []) or []:
        for res in getattr(det, "results", []) or []:
            hyp = getattr(res, "hypothesis", res)   # vision_msgs 4: results[].hypothesis
            out.append((getattr(hyp, "class_id", ""), getattr(hyp, "score", 0.0)))
    return out


def _no_warnings():
    """For the subscription that asks for what was said before it started: a
    localizer that doesn't keep that is no problem worth a warning."""
    try:
        from rclpy.event_handler import SubscriptionEventCallbacks
    except ImportError:
        from rclpy.qos_event import SubscriptionEventCallbacks   # Humble
    return SubscriptionEventCallbacks(use_default_callbacks=False)


class Perception(SturdyNode):
    def __init__(self):
        super().__init__("themind_perception")
        p = self.settings(PARAMS)
        self.p = p
        self.where = None
        self.latest = {}       # publisher: what it said last, for whoever starts listening later
        self.frame_seen = False
        self.wired = []
        self.place_pub = self.create_publisher(String, "themind/place", 10)
        self.present_pub = self.create_publisher(String, "themind/present", 10)
        self.experience_pub = self.create_publisher(String, "themind/experience", 10)
        self.heard_pub = self.create_publisher(String, "themind/heard", 10)
        self.seems_pub = self.create_publisher(String, "themind/seems", 10)
        self.activity_pub = self.create_publisher(String, "themind/activity", 10)
        # Wherever the place comes from (its zones, or another node), it is
        # where sightings and sounds are counted.
        self.create_subscription(String, "themind/place", self._on_place, 10)
        self.create_subscription(String, "themind/introduced", self._on_introduced, 10)
        self.create_subscription(String, "themind/expecting", self._on_expecting, 10)

        self.zones = None
        if p["zones"] and p["pose_topic"]:
            self.zones = Zones(p["zones"], settle=float(p["settle_seconds"]))
            kind = str(p["pose_type"]).lower()
            if kind in ("covariance", "amcl", "pose_with_covariance"):
                from geometry_msgs.msg import PoseWithCovarianceStamped as PoseMsg
            elif kind in ("pose", "pose_stamped"):
                from geometry_msgs.msg import PoseStamped as PoseMsg
            else:
                from nav_msgs.msg import Odometry as PoseMsg
            self.create_subscription(PoseMsg, p["pose_topic"], self._on_pose,
                                     qos_profile_sensor_data if PoseMsg.__name__ == "Odometry"
                                     else 10)
            if PoseMsg.__name__ != "Odometry":
                # AMCL says where it is only when that changes, and keeps the last for whoever
                # asks: a robot parked since before this node started is still somewhere.
                self.create_subscription(PoseMsg, p["pose_topic"], self._on_pose, QoSProfile(
                    depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL,
                    reliability=ReliabilityPolicy.RELIABLE), event_callbacks=_no_warnings())
            # A localizer like AMCL goes quiet while the robot stands still:
            # once a second, the last pose still says where it is.
            self.create_timer(1.0, self._on_zones_tick)
            self.wired.append("places from %s (%d zones)" % (p["pose_topic"], len(self.zones.zones)))

        ignore = [x for x in str(p["ignore_labels"] or "").split(",") if x.strip()]
        self.sightings = Sightings(float(p["min_score"]), int(p["min_frames"]),
                                   float(p["seen_window_seconds"]),
                                   float(p["seen_cooldown_seconds"]), ignore)
        if p["detections_topic"]:
            det = self._detection_type(p["detections_type"])
            if det is not None:
                self.create_subscription(det, p["detections_topic"], self._on_detections,
                                         qos_profile_sensor_data)
                self.wired.append("things seen from %s" % p["detections_topic"])

        self.presence = Presence(float(p["present_seconds"]), float(p["gone_seconds"]))
        if p["faces_topic"]:
            if str(p["faces_type"]).lower() == "detections":
                det = self._detection_type("2d")
                if det is not None:
                    self.create_subscription(det, p["faces_topic"], self._on_face_detections,
                                             qos_profile_sensor_data)
            else:
                self.create_subscription(String, p["faces_topic"], self._on_faces, 10)
            self.create_timer(1.0, self._on_presence_tick)
            self.wired.append("who is there from %s" % p["faces_topic"])

        self.speech = Speech(float(p["speaker_window_seconds"]))
        if p["speech_topic"]:
            self.create_subscription(String, p["speech_topic"], self._on_speech, 10)
            if p["speaker_topic"]:
                self.create_subscription(String, p["speaker_topic"], self._on_speaker, 10)
            self.create_subscription(String, "themind/said", self._on_said, 10)
            # what it is about to say, sentence by sentence when the voice streams
            self.create_subscription(String, "themind/say", self._on_say, 10)
            self.wired.append("speech from %s" % p["speech_topic"])

        floor = float(p["feeling_min_score"])
        self.expressions = Expressions(floor, float(p["expression_hold_seconds"]))
        if p["expressions_topic"]:
            self.create_subscription(String, p["expressions_topic"], self._on_expressions,
                                     qos_profile_sensor_data)
            self.wired.append("expressions from %s" % p["expressions_topic"])
        self.activities = Activities(min_score=floor)
        if p["activities_topic"]:
            self.create_subscription(String, p["activities_topic"], self._on_activities,
                                     qos_profile_sensor_data)
            self.wired.append("activities from %s" % p["activities_topic"])
        self.tones = VoiceTone(floor)
        if p["voice_emotion_topic"]:
            self.create_subscription(String, p["voice_emotion_topic"], self._on_voice_emotion,
                                     10)
            self.wired.append("tone of voice from %s" % p["voice_emotion_topic"])

        self.sounds = Sounds(float(p["sound_min_score"]), float(p["sound_cooldown_seconds"]))
        if p["sounds_topic"]:
            self.create_subscription(String, p["sounds_topic"], self._on_sound, 10)
            self.wired.append("sounds from %s" % p["sounds_topic"])
        if self.wired:
            self.create_timer(1.0, self._on_newcomers)
        self.get_logger().info("theMind's perception is listening: %s" % (
            "; ".join(self.wired) or "nothing (every topic is off)"))

    def _detection_type(self, kind):
        try:
            if str(kind).lower() == "3d":
                from vision_msgs.msg import Detection3DArray as Det
            else:
                from vision_msgs.msg import Detection2DArray as Det
            return Det
        except ImportError:
            self.get_logger().warning("vision_msgs is not installed (apt install "
                                      "ros-$ROS_DISTRO-vision-msgs): detections are off")
            return None

    def _now(self):
        return self.steady(self.get_clock().now().nanoseconds / 1e9)

    def _publish(self, pub, data):
        msg = String()
        msg.data = data if isinstance(data, str) else json.dumps(data, ensure_ascii=False)
        msg.data = msg.data.encode("utf-8", "replace").decode("utf-8")   # half an emoji can't be sent
        pub.publish(msg)

    def _still_so(self, pub, data):
        """Where it is and who is there are said once, when they change. A mind
        that starts after that, or starts again, has to be told too."""
        self.latest[pub] = {"said": data, "ears": pub.get_subscription_count(), "again": 0}
        self._publish(pub, data)

    def _on_newcomers(self):
        for pub, last in self.latest.items():
            ears = pub.get_subscription_count()
            if ears > last["ears"]:
                last["again"] = 3   # more than once: it may not be ready to hear the first
            last["ears"] = ears
            if last["again"] and (pub is not self.place_pub or last["said"] == self.where):
                last["again"] -= 1
                self._publish(pub, last["said"])

    # ── where ────────────────────────────────────────────────────────────────
    def _on_pose(self, msg):
        pose = msg.pose.pose if hasattr(msg.pose, "pose") else msg.pose
        if not self.frame_seen:
            self.frame_seen = True
            if str(msg.header.frame_id).strip("/").split("/")[-1] == "odom":
                self.get_logger().info("places are read from a pose in the odom frame, which drifts as a robot "
                                       "drives. If yours has a localizer, use its pose: pose_topic:=/amcl_pose "
                                       "pose_type:=covariance")
        self._placed(self.zones.feed(pose.position.x, pose.position.y, self._now()))

    def _on_zones_tick(self):
        self._placed(self.zones.poll(self._now()))

    def _placed(self, name):
        if name:
            self.where = name
            self._still_so(self.place_pub, name)

    def _on_place(self, msg):
        name = " ".join((msg.data or "").split())[:60]
        if name:
            self.where = name

    # ── seeing ───────────────────────────────────────────────────────────────
    def _on_detections(self, msg):
        for name in self.sightings.feed(_labels(msg), self._now(), self.where):
            self._publish(self.experience_pub, Sightings.moment(name))

    def _on_expecting(self, msg):
        """What the mind pictures here: recognized a frame sooner (1.26)."""
        try:
            self.sightings.expect(json.loads(msg.data).get("things"))
        except Exception:
            pass

    # ── who ──────────────────────────────────────────────────────────────────
    def _on_faces(self, msg):
        self._present(self.presence.feed(parse_names(msg.data), self._now()))

    def _on_face_detections(self, msg):
        names = [label for label, score in _labels(msg)
                 if (score or 0) >= float(self.p["min_score"])]
        self._present(self.presence.feed(names, self._now()))

    def _on_presence_tick(self):
        self._present(self.presence.tick(self._now()))

    def _present(self, names):
        if names is not None:
            self._still_so(self.present_pub, {"names": names, "strangers": True}
                           if self.presence.strangers else names)

    def _on_introduced(self, msg):
        try:
            name = json.loads(msg.data).get("name")
        except Exception:
            return
        self._present(self.presence.introduce(name, self._now()))

    # ── hearing ──────────────────────────────────────────────────────────────
    def _on_speaker(self, msg):
        self.speech.speaker(msg.data, self._now())

    def _on_said(self, msg):
        try:
            data = json.loads(msg.data) if msg.data.strip().startswith("{") else None
        except Exception:
            data = None
        self.speech.saying(data.get("text") if isinstance(data, dict) else msg.data, self._now())

    def _on_say(self, msg):
        self.speech.saying(msg.data, self._now())

    # ── how people seem ──────────────────────────────────────────────────────
    def _on_expressions(self, msg):
        for who, feeling, score in self.expressions.feed(parse_expressions(msg.data),
                                                         self._now()):
            self._publish(self.seems_pub, {"who": who, "feeling": feeling, "source": "face",
                                           "score": score})

    def _on_activities(self, msg):
        for who, act in self.activities.feed(parse_expressions(msg.data), self._now()):
            self._publish(self.activity_pub, {"who": who, "activity": act})

    def _on_voice_emotion(self, msg):
        t = self._now()
        data = msg.data.strip()
        who = None
        if data.startswith("{"):
            got = parse_expressions(data)
            if got:
                who, label, score = got[0]
            else:
                label, score = parse_label(data)
        else:
            label, score = parse_label(data)
        if who is None:
            sp = self.speech._speaker
            if sp and sp[0] and t - sp[1] <= self.speech.speaker_window + 5.0:
                who = sp[0]
        got = self.tones.feed(who, label, score, t)
        if got:
            self._publish(self.seems_pub, {"who": got[0], "feeling": got[1], "source": "voice",
                                           "score": got[2]})

    def _on_speech(self, msg):
        heard = self.speech.feed(msg.data, self._now())
        if heard:
            self._publish(self.heard_pub, heard)

    def _on_sound(self, msg):
        label, score = parse_label(msg.data)
        name = self.sounds.feed(label, score, self._now(), self.where)
        if name:
            self._publish(self.experience_pub, Sounds.moment(name))


def main(args=None):
    rclpy.init(args=args)
    node = Perception()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    except Exception:
        if rclpy.ok():
            raise
    finally:
        try:
            node.destroy_node()
            if rclpy.ok():
                rclpy.shutdown()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
