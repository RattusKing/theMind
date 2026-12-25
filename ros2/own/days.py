"""Two and a half days in under a minute, for ros2/own_time_check.sh: this
node is the clock, and the post. It carries letters between the two robots'
web APIs, as a person's own program would. Along the way that person, from the
command line, puts something new within reach, and tells one robot to stop.

    python3 ros2/own/days.py <folder> <pip's port> <juniper's port>
"""
import json
import os
import subprocess
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rosgraph_msgs.msg import Clock

SIM_START = 1000    # any simulated second will do; the minds go on from the real now
SLACK = timedelta(seconds=90)   # the robots started a little before this node was ready
HZ = 10.0
STEP = 360.0        # seconds of their time in every tick
HOURS = 60.0
ALLOW_AT, STOP_AT, STOP_HOURS = 20.0, 50.0, 4.0
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def call(port, method, route, body=None):
    req = urllib.request.Request("http://127.0.0.1:%s/api%s" % (port, route), method=method, data=(
        json.dumps(body).encode() if body is not None else None),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read().decode("utf-8"))


class Days(Node):
    def __init__(self, root, ports):
        super().__init__("own_days")
        self.root, self.ports = root, ports
        self.clock_pub = self.create_publisher(Clock, "/clock", 10)
        self.ticks, self.hours, self.ready = 0, 0.0, False
        self.start = datetime.now(timezone.utc)
        self.log = {"letters": [], "allowed_t": None, "stop_t": None, "stop_end": None,
                    "refused_door": None}
        self.create_timer(1.0 / HZ, self.on_tick)

    def now(self):
        """The time it is for the two robots, near enough."""
        return self.start + timedelta(hours=self.hours)

    def stamp(self, plus=timedelta(0)):
        return (self.now() + plus).strftime("%Y-%m-%dT%H:%M:%SZ")

    def on_tick(self):
        msg = Clock()
        msg.clock.sec, msg.clock.nanosec = SIM_START + int(round(self.hours * 3600)), 0
        self.clock_pub.publish(msg)
        if not self.ready:
            try:
                for p in self.ports:
                    call(p, "GET", "/friends")
            except OSError:
                return
            self.ready, self.start = True, datetime.now(timezone.utc)
            self.log["start"] = self.stamp(-SLACK)
            self.get_logger().info("both robots are up; their days begin")
        self.hours += STEP / 3600.0
        self.ticks += 1
        if self.ticks % 10 == 0:
            self.post()
        if self.hours >= ALLOW_AT and not self.log["allowed_t"]:
            for name in ("pip", "juniper"):
                subprocess.run([sys.executable, "-m", "themind", "allow",
                                os.path.join(self.root, name), "star map", "look at the stars"],
                               check=True, cwd=REPO, stdout=subprocess.DEVNULL)
            self.log["allowed_t"] = self.stamp(-SLACK)
            got = call(self.ports[0], "POST", "/access",
                       {"name": "front door", "why": "I'd like to smell the garden"})
            self.log["refused_door"] = got["access"]
        if self.hours >= STOP_AT and not self.log["stop_t"]:
            call(self.ports[0], "POST", "/hush", {"minutes": STOP_HOURS * 60})
            self.log["stop_t"] = self.stamp()
            # the robot's clock is the last one it was sent: up to a step behind
            self.log["stop_end"] = self.stamp(
                timedelta(hours=STOP_HOURS, seconds=-STEP) - SLACK)
        if self.hours >= HOURS:
            self.post()
            with open(os.path.join(self.root, "report.json"), "w", encoding="utf-8") as f:
                json.dump(self.log, f, indent=1)
            raise SystemExit(0)

    def post(self):
        for here, there in (self.ports, self.ports[::-1]):
            for letter in call(here, "GET", "/letters")["letters"]:
                kept = call(there, "POST", "/letters", {"letter": letter})["kept"]
                self.log["letters"].append(dict(letter, kept=kept))


def main():
    rclpy.init()
    node = Days(sys.argv[1], sys.argv[2:4])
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
