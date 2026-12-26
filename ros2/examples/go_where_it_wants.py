"""An example of YOUR side: a robot that decides to do what its mind would
like, by sending Nav2 a goal.

    python3 ros2/examples/go_where_it_wants.py --ros-args \\
        -p zones:=/home/robot/zones.json -p dock:=dock

theMind never moves anything. It offers what it would like to do on
/themind/intention, and waits to be told what came of it on /themind/acted.
This node is the other half, the part that belongs to the robot's owner: it
reads those offers and, for the ones it chooses to act on, asks Nav2 to drive
there. It moves your robot, so read it before you run it and make it yours.

What it does, as written:
- "go" to a place that is a zone on your map: a Nav2 goal to the middle of
  that zone, then done or failed, by how Nav2 got on.
- A need to charge ("I need to charge."): a goal to the `dock` zone.
- Wanting to go to someone (a person, not a room): left alone for code that
  can find people, as is anything else (look, do, rest); declined with
  `decline_others:=true`. A place not on the map is declined.
- One goal at a time, in the order the wants arrived. A want that is out of
  date by the time it could go is let go.
- Told to stop (/themind/stop), it cancels the drive under way and forgets
  the rest. That is a voice being obeyed, not an emergency stop: your
  robot's own has to work without any of this.

Nav2 does the driving and the obstacle avoidance; this only chooses where.
It needs nav2_msgs (apt install ros-$ROS_DISTRO-nav2-msgs) and Nav2 running.
"""
import json
import os
import signal
import sys
from datetime import datetime, timezone

import rclpy
from action_msgs.msg import GoalStatus
from nav2_msgs.action import NavigateToPose
from rclpy.action import ActionClient
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import String

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from themind.robot import Zones  # noqa: E402

PARAMS = (("zones", ""), ("dock", "dock"), ("frame", "map"), ("act_on", "go,need"),
          ("decline_others", False), ("action", "navigate_to_pose"))


def choose(want, zones, dock="dock", act_on=("go", "need")):
    """What to do with one want: ("go", place, (x, y)), ("decline", None,
    None) or ("leave", None, None). Plain Python, so it can be read and
    tested on its own."""
    if want.get("need") == "energy" and "need" in act_on:
        spot = zones.center(dock)
        return ("go", dock, spot) if spot else ("decline", None, None)
    if want.get("target_kind") == "person":
        return ("leave", None, None)   # finding someone needs more than a map
    if want.get("kind") == "go" and "go" in act_on and want.get("target"):
        spot = zones.center(want["target"])
        return ("go", want["target"], spot) if spot else ("decline", None, None)
    return ("leave", None, None)


def past(want, now):
    """Whether what it offered is out of date ("expires", from the mind)."""
    try:
        return datetime.fromisoformat(str(want["expires"]).replace("Z", "+00:00")) <= now
    except (KeyError, ValueError, TypeError):
        return False


class GoWhereItWants(Node):
    def __init__(self):
        super().__init__("go_where_it_wants")
        p = {name: self.declare_parameter(name, default).value for name, default in PARAMS}
        if not p["zones"]:
            raise SystemExit("go_where_it_wants: set zones:=/path/zones.json")
        self.zones = Zones(p["zones"])
        self.dock, self.frame = p["dock"], p["frame"]
        self.act_on = tuple(k.strip() for k in str(p["act_on"]).split(",") if k.strip())
        self.decline_others = bool(p["decline_others"])
        self.waiting = []      # wants, in the order they arrived
        self.busy = None       # the want Nav2 is driving to now
        self.drive = None      # Nav2's handle on that drive, once it has said yes
        self.driven = 0        # which drive this is: an answer about an earlier one is ignored
        self.nav = ActionClient(self, NavigateToPose, p["action"])
        self.acted_pub = self.create_publisher(String, "themind/acted", 10)
        self.create_subscription(String, "themind/intention", self._on_intention, 10)
        self.create_subscription(String, "themind/stop", self._on_stop, 10)
        self.create_timer(1.0, self._tick)
        self.get_logger().info("acting on %s; %d zones; dock: %s" % (
            ", ".join(self.act_on), len(self.zones.zones), self.dock))

    def _on_intention(self, msg):
        try:
            want = json.loads(msg.data)
        except Exception:
            return
        if isinstance(want, dict) and want.get("id"):
            self.waiting.append(want)
            self._next()

    def _on_stop(self, msg):
        """Someone told it to stop: no more driving, now or next."""
        try:
            reason = json.loads(msg.data).get("reason")
        except Exception:
            reason = "asked"        # whatever it says, it is on the stop topic
        if reason == "interrupted":
            return                  # only talked over
        waiting, self.waiting = self.waiting, []
        self.halt()
        for want in waiting:
            self._answer(want, "declined")

    def halt(self):
        """Cancel the drive under way."""
        want, drive = self.busy, self.drive
        self.busy = self.drive = None
        self.driven += 1
        if drive is not None:
            drive.cancel_goal_async()
        if want is not None:
            self._answer(want, "declined")

    def _tick(self):
        if self.busy is not None and not self.nav.server_is_ready():
            self.driven += 1
            self._finish("failed")  # Nav2 went away in the middle of it
        self._next()

    def _answer(self, want, outcome):
        out = String()
        out.data = json.dumps({"id": want["id"], "outcome": outcome})
        self.acted_pub.publish(out)
        self.get_logger().info("%s: %s %s" % (outcome, want.get("kind"), want.get("target") or want.get("need") or ""))

    def _next(self):
        while self.busy is None and self.waiting:
            if not self.nav.server_is_ready():
                return   # Nav2 is not up yet: the wants wait, in order
            want = self.waiting.pop(0)
            if past(want, datetime.now(timezone.utc)):
                self._answer(want, "declined")
                continue
            what, place, spot = choose(want, self.zones, self.dock, self.act_on)
            if what == "go":
                self._drive(want, place, spot)
            elif what == "decline" or self.decline_others:
                self._answer(want, "declined")

    def _drive(self, want, place, spot):
        goal = NavigateToPose.Goal()
        goal.pose.header.frame_id = self.frame
        goal.pose.header.stamp = self.get_clock().now().to_msg()
        goal.pose.pose.position.x, goal.pose.pose.position.y = float(spot[0]), float(spot[1])
        goal.pose.pose.orientation.w = 1.0
        self.busy, self.drive = want, None
        self.driven += 1
        this = self.driven
        self.get_logger().info("going to %s (%.1f, %.1f)" % (place, spot[0], spot[1]))
        self.nav.send_goal_async(goal).add_done_callback(lambda f: self._on_accepted(f, this))

    def _on_accepted(self, future, this):
        goal = future.result()
        if this != self.driven:     # told to stop before Nav2 had even said yes
            if goal.accepted:
                goal.cancel_goal_async()
            return
        if not goal.accepted:
            return self._finish("failed")
        self.drive = goal
        goal.get_result_async().add_done_callback(lambda f: this == self.driven and self._finish(
            "done" if f.result().status == GoalStatus.STATUS_SUCCEEDED else "failed"))

    def _finish(self, outcome):
        want, self.busy, self.drive = self.busy, None, None
        if want is not None:
            self._answer(want, outcome)
        self._next()


def main(args=None):
    # Stopped with Ctrl-C (or by its launch file), it takes the drive under
    # way back before it goes, so ROS mustn't close down under it first.
    from rclpy.signals import SignalHandlerOptions
    rclpy.init(args=args, signal_handler_options=SignalHandlerOptions.NO)
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    node = GoWhereItWants()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        try:
            if node.busy is not None and rclpy.ok():
                node.waiting.clear()
                node.halt()
                for _ in range(10):
                    rclpy.spin_once(node, timeout_sec=0.05)
            node.destroy_node()
            if rclpy.ok():
                rclpy.shutdown()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
