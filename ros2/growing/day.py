"""An afternoon of growing, as the robot's other nodes would report it, for
ros2/growing_check.sh: face recognition, speaker recognition and
speech-to-text, the battery, and what the robot did with what it wanted.

Sam is home alone with it. It asks who Ben is; Sam says he's his brother.
Sam corrects it ("No, Rex eats at 5, not 6"), asks it not to call him
buddy, asks when Rex eats, how it did yesterday, and whether it's afraid of
being turned off. Its battery runs low; it can't get to the dock (a box is
in the way). Sam asks if it can charge.

    python3 ros2/growing/day.py <report.json>
"""
import json
import sys

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import String

HZ = 5.0
END = 46.0
SCRIPT = [   # (seconds, topic, payload)
    (0.4, "/themind/place", "living room"),
    (9.0, "/speech/speaker", "Sam"),
    (9.2, "/speech/text", "Pip, he's my brother."),
    (12.0, "/speech/speaker", "Sam"),
    (12.2, "/speech/text", "No, Rex eats at 5, not 6."),
    (15.0, "/speech/speaker", "Sam"),
    (15.2, "/speech/text", "Pip, don't call me buddy"),
    (18.0, "/speech/speaker", "Sam"),
    (18.2, "/speech/text", "Pip, when does Rex eat?"),
    (21.0, "/speech/speaker", "Sam"),
    (21.2, "/speech/text", "Pip, how did you do yesterday?"),
    (24.0, "/speech/speaker", "Sam"),
    (24.2, "/speech/text", "Pip, are you afraid of being turned off?"),
    (27.0, "/themind/body", {"energy": 0.05}),
    (38.0, "/speech/speaker", "Sam"),
    (38.2, "/speech/text", "Pip, can you charge now?"),
]


class Day(Node):
    def __init__(self, report):
        super().__init__("growing_day")
        self.report = report
        topics = sorted({t for _a, t, _p in SCRIPT} | {"/themind/faces", "/themind/acted"})
        self.pubs = {t: self.create_publisher(String, t, 10) for t in topics}
        self.got = {}
        self.acted = set()
        for topic in ("/themind/reach", "/themind/say", "/themind/intention",
                      "/themind/context"):
            self.create_subscription(String, topic, self._keep(topic), 10)
        self.t, self.step, self.started = 0.0, 0, False
        self.create_timer(1.0 / HZ, self._on_tick)

    def _keep(self, topic):
        def fn(msg):
            self.got.setdefault(topic, []).append([round(self.t, 2), msg.data])
            if topic == "/themind/intention":
                w = json.loads(msg.data)
                if w.get("need") == "energy" and w["id"] not in self.acted:
                    self.acted.add(w["id"])   # the robot tries, and a box is in the way
                    self._send("/themind/acted", {"id": w["id"], "outcome": "failed",
                                                  "note": "a box was in front of the dock"})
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
        self._send("/themind/faces", ["Sam"])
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
