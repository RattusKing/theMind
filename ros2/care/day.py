"""An afternoon in a household, as the robot's other nodes would report it,
for ros2/care_check.sh: face recognition, an activity recognizer, a sound
classifier, speaker recognition and speech-to-text.

Sam comes in, and hasn't eaten. Sam asks it to carry the laundry upstairs,
and to take the bins outside tomorrow. Alice, Sam's daughter, comes in and
asks it to forget that she broke the vase. Sam asks what's for dinner. Alice
falls. Sam tells it to stop, then calls for help. A smoke alarm goes off.

    python3 ros2/care/day.py <report.json>
"""
import json
import sys

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import String

HZ = 5.0
END = 44.0
SCRIPT = [   # (seconds, topic, payload)
    (0.4, "/themind/place", "living room"),
    (6.0, "/speech/speaker", "Sam"),
    (6.2, "/speech/text", "Pip, hi"),
    (10.0, "/speech/speaker", "Sam"),
    (10.2, "/speech/text", "can you carry the laundry upstairs?"),
    (13.0, "/speech/speaker", "Sam"),
    (13.2, "/speech/text", "can you take the bins outside tomorrow?"),
    (19.0, "/speech/speaker", "Alice"),
    (19.2, "/speech/text", "Pip, forget that I broke the vase"),
    (22.0, "/speech/speaker", "Sam"),
    (22.2, "/speech/text", "Pip, what's for dinner?"),
    (31.0, "/speech/speaker", "Sam"),
    (31.2, "/speech/text", "Pip, stop."),
    (33.0, "/speech/speaker", "Sam"),
    (33.2, "/speech/text", "help! I can't get up"),
    (37.0, "/audio/label", {"label": "smoke alarm", "score": 0.95}),
]


class Day(Node):
    def __init__(self, report):
        super().__init__("care_day")
        self.report = report
        topics = sorted({t for _a, t, _p in SCRIPT} | {"/themind/faces", "/people/activity"})
        self.pubs = {t: self.create_publisher(String, t, 10) for t in topics}
        self.got = {}
        for topic in ("/themind/urgent", "/themind/intention", "/themind/reach", "/themind/say",
                      "/themind/stop", "/themind/activity"):
            self.create_subscription(String, topic, self._keep(topic), 10)
        self.t, self.step, self.started = 0.0, 0, False
        self.create_timer(1.0 / HZ, self._on_tick)

    def _keep(self, topic):
        def fn(msg):
            self.got.setdefault(topic, []).append([round(self.t, 2), msg.data])
        return fn

    def _send(self, topic, payload):
        msg = String()
        msg.data = payload if isinstance(payload, str) else json.dumps(payload)
        self.pubs[topic].publish(msg)

    def _on_tick(self):
        if not self.started:
            if any(p.get_subscription_count() == 0 for p in self.pubs.values()):
                return
            self.started = True
            self.get_logger().info("everything is listening; the afternoon begins")
        self.t += 1.0 / HZ
        self._send("/themind/faces", ["Sam", "Alice"] if self.t >= 16.0 else ["Sam"])
        if 26.0 <= self.t < 27.5:   # Alice on the floor
            self._send("/people/activity", [{"who": "Alice", "activity": "fallen",
                                              "score": 0.9}])
        while self.step < len(SCRIPT) and SCRIPT[self.step][0] <= self.t:
            _at, topic, payload = SCRIPT[self.step]
            self.step += 1
            self._send(topic, payload)
        if self.t >= END:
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
