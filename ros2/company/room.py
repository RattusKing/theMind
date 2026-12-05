"""A room, as a robot's own perception would report it, for
ros2/company_check.sh: face recognition at 5 Hz, speaker recognition and
speech-to-text. Sam is there; Sam asks about his job; someone the robot does
not recognize comes in and says "Hi, I'm Ana"; Sam asks again.

    python3 ros2/company/room.py <report.json>
"""
import json
import sys

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import String

HZ = 5.0
END = 13.0
ONCE = [
    (2.0, "/speech/speaker", "Sam"),
    (2.2, "/speech/text", "Pip, how is my bakery job going?"),
    (6.0, "/speech/text", "Hi, I'm Ana"),
    (9.0, "/speech/speaker", "Sam"),
    (9.2, "/speech/text", "Pip, how is my bakery job going?"),
]


class Room(Node):
    def __init__(self, report):
        super().__init__("room")
        self.report = report
        self.pubs = {t: self.create_publisher(String, t, 10) for t in (
            "/themind/faces", "/speech/speaker", "/speech/text")}
        self.got = {}
        for topic in ("/themind/introduced", "/themind/present", "/themind/say",
                      "/themind/context"):
            self.create_subscription(String, topic, self._listen(topic), 10)
        self.t, self.step, self.started = 0.0, 0, False
        self.create_timer(1.0 / HZ, self._on_tick)

    def _listen(self, topic):
        def fn(msg):
            self.got.setdefault(topic, []).append(msg.data)
        return fn

    def _say(self, topic, text):
        msg = String()
        msg.data = text
        self.pubs[topic].publish(msg)

    def _on_tick(self):
        if not self.started:
            if any(p.get_subscription_count() == 0 for p in self.pubs.values()):
                return
            self.started = True
            self.get_logger().info("perception is listening; Sam is in the room")
        self.t += 1.0 / HZ
        self._say("/themind/faces", '["Sam", "unknown"]' if self.t >= 4.0 else '["Sam"]')
        while self.step < len(ONCE) and ONCE[self.step][0] <= self.t:
            _at, topic, text = ONCE[self.step]
            self.step += 1
            self._say(topic, text)
        if self.t >= END:
            with open(self.report, "w", encoding="utf-8") as f:
                json.dump(self.got, f, ensure_ascii=False, indent=1)
            raise SystemExit(0)


def main():
    rclpy.init()
    node = Room(sys.argv[1])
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
