"""The rest of the robot, for ros2/nav_check.sh: its battery, fine at first,
then running low a few seconds in, and staying low.

    python3 ros2/nav/drive.py <seconds>
"""
import sys

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import BatteryState


class Drive(Node):
    def __init__(self, seconds):
        super().__init__("drive")
        self.end = float(seconds)
        self.t = 0.0
        self.battery = self.create_publisher(BatteryState, "/battery_state",
                                             qos_profile_sensor_data)
        self.create_timer(0.5, self._on_tick)

    def _on_tick(self):
        if self.battery.get_subscription_count() == 0:
            return
        self.t += 0.5
        msg = BatteryState()
        msg.percentage = 0.9 if self.t < 3.0 else 0.1
        self.battery.publish(msg)
        if self.t >= self.end:
            raise SystemExit(0)


def main():
    rclpy.init()
    node = Drive(sys.argv[1])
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
