"""An afternoon with an android, as the robot's other nodes would report it,
for ros2/android_check.sh: face recognition and an expression recognizer at
5 Hz, a voice-emotion recognizer, speaker recognition, speech-to-text, voice
activity and the battery.

Sam is in the kitchen, looking sad. Its battery runs low. Sam asks why it
wants to charge, then says something that sounds shaky. Ana comes in. Sam
says something to Ana, then asks the robot whether it's a robot; Ana says
they might turn it off tonight. Sam tells it to stop. Later Sam asks about
its day, and Ana talks over the answer. Ana leaves, and Sam talks for a while.

    python3 ros2/android/day.py <report.json>
"""
import json
import sys

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import Bool, String

HZ = 5.0
END = 62.0
SCRIPT = [   # (seconds, topic, payload)
    (0.4, "/themind/place", "kitchen"),
    (1.0, "/themind/body", {"energy": 0.08}),
    (6.0, "/speech/speaker", "Sam"),
    (6.2, "/speech/text", "hey Pip"),
    (10.0, "/speech/speaker", "Sam"),
    (10.2, "/speech/text", "why do you want to charge?"),
    (13.0, "/speech/speaker", "Sam"),
    (13.2, "/speech/emotion", {"label": "shaky", "score": 0.8}),
    (13.4, "/speech/text", "I had a rough day at work"),
    (18.0, "/speech/speaker", "Sam"),
    (18.2, "/speech/text", "Ana, did you see the game last night?"),
    (22.0, "/speech/speaker", "Sam"),
    (22.2, "/speech/text", "Pip, are you a robot?"),
    (26.0, "/speech/speaker", "Ana"),
    (26.2, "/speech/text", "Pip, we might turn you off for a while tonight."),
    (30.0, "/speech/speaker", "Sam"),
    (30.2, "/speech/text", "Pip, stop."),
    (36.0, "/speech/speaker", "Sam"),
    (36.2, "/speech/text", "Pip, tell me about your day."),
    (37.6, "/speech/speaker", "Ana"),
    (37.8, "/speech/text", "wait, hold on"),
]


class Day(Node):
    def __init__(self, report):
        super().__init__("android_day")
        self.report = report
        topics = sorted({t for _a, t, _p in SCRIPT} | {"/themind/faces", "/faces/expression"})
        self.pubs = {t: self.create_publisher(String, t, 10) for t in topics}
        self.active = self.create_publisher(Bool, "/speech/active", 10)
        self.got = {}
        for topic in ("/themind/say", "/themind/said", "/themind/stop", "/themind/attention",
                      "/themind/ack", "/themind/reach", "/themind/seems", "/themind/intention",
                      "/themind/heard"):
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
            if any(p.get_subscription_count() == 0 for p in self.pubs.values()) or \
                    self.active.get_subscription_count() == 0:
                return
            self.started = True
            self.get_logger().info("everything is listening; the afternoon begins")
        self.t += 1.0 / HZ
        faces = ["Sam", "Ana"] if 15.0 <= self.t < 42.0 else ["Sam"]
        self._send("/themind/faces", faces)
        if 1.0 <= self.t < 5.0:   # Sam looking sad, frame after frame
            self._send("/faces/expression", [{"who": "Sam", "label": "sad", "score": 0.9}])
        while self.step < len(SCRIPT) and SCRIPT[self.step][0] <= self.t:
            _at, topic, payload = SCRIPT[self.step]
            self.step += 1
            self._send(topic, payload)
        if 52.0 <= self.t < 58.0:   # Sam talking for a while, the robot listening
            b = Bool()
            b.data = True
            self.active.publish(b)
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
