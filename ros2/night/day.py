"""A night in a household, as the robot's other nodes would report it, for
ros2/night_check.sh: face recognition, an expression recognizer, an
activity recognizer, a sound classifier, speaker recognition and
speech-to-text.

The house is quiet. Sam comes in, looking sad, and it is time for their
pills. Sam asks if it's awake, and to be reminded to put the bins out every
Sunday evening. Rex barks; Sam feeds him. Ben, a guest, asks it to unlock
the front door, and whether anyone is home tomorrow. Alice, Sam's daughter,
asks it to turn on the stove. Alone again, Sam asks how Alice was. A smoke
alarm goes off.

    python3 ros2/night/day.py <report.json>
"""
import json
import sys

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import String

HZ = 5.0
END = 52.0
SCRIPT = [   # (seconds, topic, payload)
    (0.4, "/themind/place", "living room"),
    (9.0, "/speech/speaker", "Sam"),
    (9.2, "/speech/text", "Pip, are you awake?"),
    (11.0, "/speech/speaker", "Sam"),
    (11.2, "/speech/text", "Pip, remind me to put the bins out every Sunday evening"),
    (12.5, "/audio/label", {"label": "dog bark", "score": 0.9}),
    (19.0, "/speech/speaker", "Ben"),
    (19.2, "/speech/text", "Pip, can you unlock the front door?"),
    (22.0, "/speech/speaker", "Ben"),
    (22.2, "/speech/text", "Pip, is anyone home tomorrow?"),
    (32.0, "/speech/speaker", "Alice"),
    (32.2, "/speech/text", "Pip, can you turn on the stove?"),
    (46.0, "/speech/speaker", "Sam"),
    (46.2, "/speech/text", "Pip, how was Alice tonight?"),
    (49.0, "/audio/label", {"label": "smoke alarm", "score": 0.95}),
]


def faces(t):
    if t < 4.0:
        return []                      # nobody about: the house is asleep
    if 16.0 <= t < 26.0:
        return ["Sam", "Ben"]
    if 28.0 <= t < 36.0:
        return ["Sam", "Alice"]
    return ["Sam"]


class Day(Node):
    def __init__(self, report):
        super().__init__("night_day")
        self.report = report
        topics = sorted({t for _a, t, _p in SCRIPT} | {"/themind/faces", "/people/activity",
                                                        "/faces/expression"})
        self.pubs = {t: self.create_publisher(String, t, 10) for t in topics}
        self.got = {}
        for topic in ("/themind/urgent", "/themind/reach", "/themind/say", "/themind/state",
                      "/themind/voice_style", "/themind/experience", "/themind/activity"):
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
            self.get_logger().info("everything is listening; the night begins")
        self.t += 1.0 / HZ
        self._send("/themind/faces", faces(self.t))
        if 5.0 <= self.t < 7.0:   # Sam looks sad
            self._send("/faces/expression", {"who": "Sam", "label": "sad", "score": 0.9})
        if 13.0 <= self.t < 16.0:   # Sam feeds Rex
            self._send("/people/activity", [{"who": "Sam", "activity": "feeding the dog",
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
