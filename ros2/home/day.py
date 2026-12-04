"""A day at home, as the robot's other nodes would report it, for
ros2/home_check.sh. Sam asks where the keys are, asks to be reminded in a
minute, says something and asks it to be forgotten, goes off the record and
back on, pats the robot's head, and the robot goes into the bathroom.

    python3 ros2/home/day.py <report.json>
"""
import json
import sys

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import String

END = 80.0
SCRIPT = [   # (seconds, topic, payload)
    (0.5, "/themind/present", ["Sam"]),
    (1.0, "/themind/place", "kitchen"),
    (3.0, "/themind/heard", {"who": "Sam", "text": "where are my keys?"}),
    (6.0, "/themind/heard", {"who": "Sam", "text": "remind me to stretch in 1 minute"}),
    (9.0, "/themind/heard", {"who": "Sam", "text": "I lost my job at the bakery"}),
    (14.0, "/themind/heard", {"who": "Sam", "text": "Pip, forget that."}),
    (17.0, "/themind/heard", {"who": "Sam", "text": "this is off the record"}),
    (20.0, "/themind/heard", {"who": "Sam", "text": "I'm planning a surprise party for Ana"}),
    (24.0, "/themind/heard", {"who": "Sam", "text": "ok, you can remember again"}),
    (27.0, "/themind/touch", {"kind": "pat", "part": "head", "by": "Sam"}),
    (27.5, "/themind/touch", {"kind": "pat", "part": "head", "by": "Sam"}),
    (30.0, "/themind/place", "bathroom"),
    (31.0, "/themind/heard", {"who": "Sam", "text": "I don't feel well today"}),
    (34.0, "/themind/place", "kitchen"),
]


class Day(Node):
    def __init__(self, report):
        super().__init__("home_day")
        self.report = report
        topics = sorted({t for _a, t, _p in SCRIPT})
        self.pubs = {t: self.create_publisher(String, t, 10) for t in topics}
        self.got = {"say": [], "context": []}
        self.create_subscription(String, "/themind/say", lambda m: self.got["say"].append(m.data), 10)
        self.create_subscription(String, "/themind/context",
                                 lambda m: self.got["context"].append(json.loads(m.data)), 10)
        self.t, self.step, self.started = 0.0, 0, False
        self.create_timer(0.25, self._on_tick)

    def _on_tick(self):
        if not self.started:
            if any(p.get_subscription_count() == 0 for p in self.pubs.values()):
                return
            self.started = True
            self.get_logger().info("the mind is listening; the day begins")
        self.t += 0.25
        while self.step < len(SCRIPT) and SCRIPT[self.step][0] <= self.t:
            _at, topic, payload = SCRIPT[self.step]
            self.step += 1
            msg = String()
            msg.data = payload if isinstance(payload, str) else json.dumps(payload)
            self.pubs[topic].publish(msg)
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
