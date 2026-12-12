"""An afternoon in the house, as the robot's other nodes would report it,
for ros2/house_check.sh: face recognition, speaker recognition and
speech-to-text.

Sam is home with it. He shows it how to feed Rex, asks it to tell Alice
he'll be late, asks whether the kettle's done, where his keys are, and how
he's doing with the water. He goes out. Alice comes home, asks where Sam
is, and asks it to feed Rex.

    python3 ros2/house/day.py <report.json>
"""
import json
import sys

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import String

HZ = 5.0
END = 46.0
FACES = [(0.0, ["Sam"]), (22.0, []), (30.0, ["Alice"])]   # (from, who the camera sees)
SCRIPT = [   # (seconds, topic, payload)
    (0.4, "/themind/place", "kitchen"),
    (3.0, "/speech/speaker", "Sam"),
    (3.2, "/speech/text", "Pip, here's how to feed Rex: one scoop of the dry food, then fresh "
                          "water, then put the bowl by the back door."),
    (6.0, "/speech/speaker", "Sam"),
    (6.2, "/speech/text", "Pip, tell Alice I'll be late tonight."),
    (9.0, "/speech/speaker", "Sam"),
    (9.2, "/speech/text", "Pip, is the kettle done?"),
    (12.0, "/speech/speaker", "Sam"),
    (12.2, "/speech/text", "Pip, where are my keys?"),
    (15.0, "/speech/speaker", "Sam"),
    (15.2, "/speech/text", "Pip, how am I doing with the water?"),
    (38.0, "/speech/speaker", "Alice"),
    (38.2, "/speech/text", "Pip, where's Sam?"),
    (41.0, "/speech/speaker", "Alice"),
    (41.2, "/speech/text", "Pip, can you feed Rex?"),
]


class Day(Node):
    def __init__(self, report):
        super().__init__("house_day")
        self.report = report
        topics = sorted({t for _a, t, _p in SCRIPT} | {"/themind/faces"})
        self.pubs = {t: self.create_publisher(String, t, 10) for t in topics}
        self.got = {}
        for topic in ("/themind/reach", "/themind/say", "/themind/style"):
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
        seen = [who for start, who in FACES if start <= self.t][-1]
        if seen:
            self._send("/themind/faces", seen)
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
