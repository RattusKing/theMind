"""A morning as a robot's own perception stack would report it, in the real
message types: odometry, an object detector, face recognition, speech-to-text
with speaker recognition, and a sound classifier. Every sensor repeats itself
the way real ones do. Used by ros2/perception_check.sh, which checks that the
mind lived it as one morning, not as a flood.

    python3 ros2/perception/perceive_morning.py <report.json>
"""
import json
import sys

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from nav_msgs.msg import Odometry
from std_msgs.msg import String
from vision_msgs.msg import Detection2D, Detection2DArray, ObjectHypothesisWithPose

HZ = 10.0
END = 16.0


def where_at(t):
    if t < 6.0:
        return (-4.0, 0.0)    # the kitchen
    if t < 7.0:
        return (0.0, 0.0)     # the doorway between: no zone
    return (5.0, 0.5)         # the garden, where it parks


QUIET_FROM = 7.0   # parked in the garden, the localizer goes quiet, like AMCL


def seen_at(t):
    # Each starts well after the zone it is in has settled (a second after
    # arriving), so the place is known before anything is seen there.
    if 2.0 <= t < 5.5:
        return [("cup", 0.91), ("person", 0.97), ("vase", 0.2)]
    if 10.0 <= t < 13.0:   # parked: the garden comes from its last pose, within ~2 s
        return [("apple_tree", 0.83)]
    return []


ONCE = [   # (at, topic, text)
    (3.0, "/speech/speaker", "Sam"),
    (3.2, "/speech/text", "I start at the bakery today and I'm nervous"),
    (4.0, "/themind/said", "Good luck today. You'll be great."),
    (4.4, "/speech/text", "good luck today"),            # its own voice, coming back
    (10.0, "/audio/label", json.dumps({"label": "doorbell", "score": 0.8})),
    (10.1, "/audio/label", json.dumps({"label": "speech", "score": 0.95})),
    (10.5, "/audio/label", json.dumps({"label": "doorbell", "score": 0.85})),
]


class Morning(Node):
    def __init__(self, report):
        super().__init__("perceive_morning")
        self.report = report
        self.odom = self.create_publisher(Odometry, "/odom", qos_profile_sensor_data)
        self.dets = self.create_publisher(Detection2DArray, "/detections", qos_profile_sensor_data)
        self.text = {t: self.create_publisher(String, t, 10) for t in (
            "/themind/faces", "/speech/speaker", "/speech/text", "/themind/said", "/audio/label")}
        self.got = {"context": [], "published": {}}
        for topic in ("/themind/context", "/themind/place", "/themind/present",
                      "/themind/experience", "/themind/heard"):
            self.create_subscription(String, topic, self._listen(topic), 10)
        self.t = 0.0
        self.step = 0
        self.started = False
        self.parked = False
        self.create_timer(1.0 / HZ, self._on_tick)

    def _listen(self, topic):
        def fn(msg):
            self.got["published"].setdefault(topic, []).append(msg.data)
            if topic == "/themind/context":
                self.got["context"].append(json.loads(msg.data))
        return fn

    def _on_tick(self):
        if not self.started:
            pubs = [self.odom, self.dets] + list(self.text.values())
            if any(p.get_subscription_count() == 0 for p in pubs):
                return
            self.started = True
            self.get_logger().info("perception is listening; the morning begins")
        self.t += 1.0 / HZ
        if self.t < QUIET_FROM or not self.parked:
            x, y = where_at(self.t)
            odom = Odometry()
            odom.pose.pose.position.x, odom.pose.pose.position.y = x, y
            self.odom.publish(odom)
            # a few poses in the first quarter second (one may be dropped), far
            # too few to settle on: from then on only its last pose says where
            self.parked = self.t >= QUIET_FROM + 0.25
        arr = Detection2DArray()
        for label, score in seen_at(self.t):
            det = Detection2D()
            hyp = ObjectHypothesisWithPose()
            hyp.hypothesis.class_id, hyp.hypothesis.score = label, score
            det.results.append(hyp)
            arr.detections.append(det)
        self.dets.publish(arr)
        if 2.0 <= self.t < 5.5 and int(self.t * HZ) % 2 == 0:   # face recognition, 5 Hz
            self._say("/themind/faces", '["Sam", "unknown"]')
        while self.step < len(ONCE) and ONCE[self.step][0] <= self.t:
            _at, topic, text = ONCE[self.step]
            self.step += 1
            self._say(topic, text)
        if self.t >= END:
            with open(self.report, "w", encoding="utf-8") as f:
                json.dump(self.got, f, ensure_ascii=False, indent=1)
            raise SystemExit(0)

    def _say(self, topic, text):
        msg = String()
        msg.data = text
        self.text[topic].publish(msg)


def main():
    rclpy.init()
    node = Morning(sys.argv[1])
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException, SystemExit):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
