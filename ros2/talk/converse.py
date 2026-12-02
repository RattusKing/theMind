"""A robot's ears and battery, for ros2/talk_check.sh: Sam walks in, the
robot should bring something up first; Sam answers; the battery runs low.
Writes down everything the voice loop said and every mood it showed.

    python3 ros2/talk/converse.py <report.json>
"""
import json
import sys

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import BatteryState
from std_msgs.msg import String

HZ = 4.0
END = 14.0


class Converse(Node):
    def __init__(self, report):
        super().__init__("converse")
        self.report = report
        self.battery = self.create_publisher(BatteryState, "/battery_state",
                                             qos_profile_sensor_data)
        self.present = self.create_publisher(String, "/themind/present", 10)
        self.heard = self.create_publisher(String, "/themind/heard", 10)
        self.got = {"say": [], "said": [], "mood": [], "reach": []}
        for topic, key in (("/themind/say", "say"), ("/themind/said", "said"),
                           ("/themind/mood", "mood"), ("/themind/reach", "reach")):
            self.create_subscription(String, topic, self._listen(key), 10)
        self.t = 0.0
        self.started = False
        self.answered = False
        self.low = False
        self.create_timer(1.0 / HZ, self._on_tick)

    def _listen(self, key):
        def fn(msg):
            self.got[key].append(msg.data)
        return fn

    def _send(self, pub, text):
        msg = String()
        msg.data = text
        pub.publish(msg)

    def _on_tick(self):
        if not self.started:
            if any(p.get_subscription_count() == 0 for p in (self.battery, self.present,
                                                              self.heard)):
                return
            self.started = True
            self.get_logger().info("the mind is listening; Sam walks in")
            self._send(self.present, '["Sam"]')
        self.t += 1.0 / HZ
        bat = BatteryState()
        bat.percentage = 0.08 if self.low else 0.9
        self.battery.publish(bat)
        if not self.answered and self.got["say"]:
            self.answered = True    # the robot spoke first; Sam answers it
            self._send(self.heard, json.dumps({"who": "Sam", "text": "It went really well, "
                                               "they let me shape the rolls"}))
        if self.t >= 8.0 and not self.low:
            self.low = True
        if self.t >= END:
            with open(self.report, "w", encoding="utf-8") as f:
                json.dump(self.got, f, ensure_ascii=False, indent=1)
            raise SystemExit(0)


def main():
    rclpy.init()
    node = Converse(sys.argv[1])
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
