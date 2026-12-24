"""A few minutes with Sam, for ros2/self_check.sh, as the robot's other nodes
would report them. Sam asks who it is, says it's funny, asks it to think about
where to put the bird bath, talks over it twice (once the moment it starts,
once when it has gone on a while), and asks what it came to.

    python3 ros2/self/day.py <report.json>
"""
import json
import sys

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import String

HZ = 10.0
END = 34.0
SCRIPT = [   # (seconds, topic, payload)
    (0.5, "/themind/place", "kitchen"),
    (0.5, "/themind/present", ["Sam"]),
    (2.0, "/themind/heard", "Pip, who are you, really? Are you the same as every other robot?"),
    (5.0, "/themind/heard", "What matters to you?"),
    (8.0, "/themind/heard", "You're so funny!"),
    (11.0, "/themind/heard", "Could you think about where to put the bird bath for me?"),
    (15.0, "/themind/heard", "Pip, tell me about the garden"),
    (16.5, "/themind/heard", "wait, I hadn't finished"),
    (20.0, "/themind/place", "garden"),
    (28.0, "/themind/heard", "Pip, did you think about the bird bath?"),
]


class Day(Node):
    def __init__(self, report):
        super().__init__("self_day")
        self.report = report
        topics = sorted({t for _s, t, _p in SCRIPT})
        self.pubs = {t: self.create_publisher(String, t, 10) for t in topics}
        self.got = {}
        for topic in ("/themind/say", "/themind/stop", "/themind/state", "/themind/context"):
            self.create_subscription(String, topic, self._keep(topic), 10)
        self.frame, self.step, self.started = 0, 0, False
        self.create_timer(1.0 / HZ, self._on_tick)

    def _keep(self, topic):
        def fn(msg):
            self.got.setdefault(topic, []).append([round(self.frame / HZ, 2), msg.data])
        return fn

    def _on_tick(self):
        if not self.started:
            if any(p.get_subscription_count() == 0 for p in self.pubs.values()):
                return
            self.started = True
            self.get_logger().info("everything is listening; Sam comes in")
        self.frame += 1
        while self.step < len(SCRIPT) and SCRIPT[self.step][0] * HZ <= self.frame:
            _at, topic, payload = SCRIPT[self.step]
            self.step += 1
            msg = String()
            msg.data = json.dumps({"who": "Sam", "text": payload}) if topic == "/themind/heard" \
                else payload if isinstance(payload, str) else json.dumps(payload)
            self.pubs[topic].publish(msg)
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
