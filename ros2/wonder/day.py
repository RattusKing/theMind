"""A morning that isn't as it pictured, as the robot's other nodes would
report it, for ros2/wonder_check.sh: an object detector at ten frames a
second (vision_msgs), face and expression recognition, speech-to-text.

It comes into the hall, where the keys always are. They aren't. In the
kitchen the camera has the blue mug for two frames, which it expects there,
and a cup for two frames, which it doesn't; then, plainly, the keys. Sam
comes in, asks what's on its mind, and whether it dreamed. Then Sam seems
sad, it checks on them, and their face clears.

    python3 ros2/wonder/day.py <report.json>
"""
import json
import sys

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from std_msgs.msg import String
from vision_msgs.msg import Detection2D, Detection2DArray, ObjectHypothesisWithPose

HZ = 10.0
END = 46.0
SEEN = {}   # frame number -> labels
for f in range(30, 36):
    SEEN[f] = ["umbrella"]
for f in (120, 121):
    SEEN[f] = ["blue mug", "cup"]
for f in range(150, 156):
    SEEN[f] = ["keys"]
SAM = 180                                   # from this frame on, Sam's face
FEELS = [(290, 320, "sad"), (380, 410, "happy")]   # frames, expression
SCRIPT = [   # (frame, topic, payload)
    (5, "/themind/place", "hall"),
    (90, "/themind/place", "kitchen"),
    (210, "/speech/speaker", "Sam"),
    (212, "/speech/text", "Pip, what's on your mind?"),
    (250, "/speech/speaker", "Sam"),
    (252, "/speech/text", "Pip, did you dream last night?"),
]


class Day(Node):
    def __init__(self, report):
        super().__init__("wonder_day")
        self.report = report
        topics = sorted({t for _f, t, _p in SCRIPT} | {"/themind/faces", "/faces/expression"})
        self.pubs = {t: self.create_publisher(String, t, 10) for t in topics}
        self.dets = self.create_publisher(Detection2DArray, "/detections",
                                          qos_profile_sensor_data)
        self.got = {}
        for topic in ("/themind/expecting", "/themind/experience", "/themind/mood",
                      "/themind/state", "/themind/reach", "/themind/say"):
            self.create_subscription(String, topic, self._keep(topic), 10)
        self.frame, self.step, self.started = 0, 0, False
        self.create_timer(1.0 / HZ, self._on_tick)

    def _keep(self, topic):
        def fn(msg):
            self.got.setdefault(topic, []).append([round(self.frame / HZ, 2), msg.data])
        return fn

    def _send(self, topic, payload):
        msg = String()
        msg.data = payload if isinstance(payload, str) else json.dumps(payload)
        self.pubs[topic].publish(msg)

    def _camera(self, labels):
        arr = Detection2DArray()
        for label in labels:
            det, hyp = Detection2D(), ObjectHypothesisWithPose()
            hyp.hypothesis.class_id, hyp.hypothesis.score = label, 0.9
            det.results.append(hyp)
            arr.detections.append(det)
        self.dets.publish(arr)

    def _on_tick(self):
        if not self.started:
            if any(p.get_subscription_count() == 0
                   for p in list(self.pubs.values()) + [self.dets]):
                return
            self.started = True
            self.get_logger().info("everything is listening; the morning begins")
        self.frame += 1
        self._camera(SEEN.get(self.frame, []))
        if self.frame >= SAM and self.frame % 2 == 0:
            self._send("/themind/faces", ["Sam"])
            for start, end, feeling in FEELS:
                if start <= self.frame <= end:
                    self._send("/faces/expression",
                               {"who": "Sam", "label": feeling, "score": 0.9})
        while self.step < len(SCRIPT) and SCRIPT[self.step][0] <= self.frame:
            _at, topic, payload = SCRIPT[self.step]
            self.step += 1
            self._send(topic, payload)
        if self.frame >= END * HZ:
            with open(self.report, "w", encoding="utf-8") as f:
                json.dump(self.got, f, ensure_ascii=False, indent=1)
            raise SystemExit(0)


def main():
    rclpy.init()
    node = Day(sys.argv[1])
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
