"""A stand-in for Nav2, for ros2/nav_check.sh: a NavigateToPose action server
that takes a second to "drive", reaches anywhere on the ground floor, and
cannot get up to the attic (y > 9). Every goal it is given is written down.

    python3 ros2/nav/fake_nav2.py <goals.jsonl>
"""
import json
import sys
import time

import rclpy
from nav2_msgs.action import NavigateToPose
from rclpy.action import ActionServer
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node


class FakeNav2(Node):
    def __init__(self, log_path):
        super().__init__("fake_nav2")
        self.log_path = log_path
        ActionServer(self, NavigateToPose, "navigate_to_pose", self._drive)

    def _drive(self, goal_handle):
        pose = goal_handle.request.pose
        x, y = pose.pose.position.x, pose.pose.position.y
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"x": x, "y": y, "frame": pose.header.frame_id}) + "\n")
        time.sleep(1.0)
        if y > 9.0:
            goal_handle.abort()          # the stairs: it cannot get there
        else:
            goal_handle.succeed()
        return NavigateToPose.Result()


def main():
    rclpy.init()
    node = FakeNav2(sys.argv[1])
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
