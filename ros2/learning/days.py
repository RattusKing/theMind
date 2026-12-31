"""Nine days in about a minute and a half, for ros2/learning_check.sh: this
node is the clock, the house and the legs. It tries whatever the robot would
like to do, and in the evening the garden door is locked. On the last day a
person takes back what it worked out, from the command line.

    python3 ros2/learning/days.py <mind folder> <report.json>
"""
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rosgraph_msgs.msg import Clock
from std_msgs.msg import String

SIM_START = 1000
HZ, STEP = 10.0, 900.0          # a quarter of an hour in every tick
DAYS, UNDO_DAY = 9, 7
WAKES = (6, 5)                  # the first morning, so it's the same nine days at any hour it is run
HEARS = (7.5, 9, 12, 15, 16.5, 17.5, 18.5, 20)
LOCKED = (17.0, 24.0)
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class Days(Node):
    def __init__(self, root, report):
        super().__init__("learning_days")
        self.root, self.report = root, report
        self.clock_pub = self.create_publisher(Clock, "/clock", 10)
        self.seen_pub = self.create_publisher(String, "/themind/experience", 10)
        self.acted_pub = self.create_publisher(String, "/themind/acted", 10)
        self.create_subscription(String, "/themind/intention", self.on_want, 10)
        self.t = datetime.now(timezone.utc)
        self.end = None
        self.sim, self.waited, self.last = float(SIM_START), 0, self.t
        self.log = {"start": self.stamp(), "tried": [], "undone": None, "undo_t": None}
        self.create_timer(1.0 / HZ, self.on_tick)

    def stamp(self):
        return self.t.strftime("%Y-%m-%dT%H:%M:%SZ")

    def on_tick(self):
        msg = Clock()
        msg.clock.sec, msg.clock.nanosec = int(self.sim), 0
        self.clock_pub.publish(msg)
        if self.seen_pub.get_subscription_count() == 0 or self.waited < 20:
            self.waited += 1        # the robot is still waking up
            self.t = self.last = datetime.now(timezone.utc)
            return
        if self.end is None:        # it sleeps until tomorrow morning
            midnight = self.t.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
            morning = midnight + timedelta(hours=WAKES[0], minutes=WAKES[1])
            self.sim += (morning - self.t).total_seconds()
            self.last = self.t = morning
            self.end = midnight + timedelta(days=DAYS)
            self.log["start"] = self.stamp()
            return
        self.sim += STEP
        self.last, self.t = self.t, self.t + timedelta(seconds=STEP)
        for h in HEARS:
            at = self.t.replace(hour=int(h), minute=int(h % 1 * 60), second=0, microsecond=0)
            if self.last < at <= self.t:
                self.seen_pub.publish(String(data=json.dumps({
                    "text": "I heard the robin.", "kind": "heard", "where": "hall",
                    "entities": ["robin"]})))
        day = (self.t - self.end).days + DAYS
        if day >= UNDO_DAY and self.log["undone"] is None:
            self.take_back()
        if self.t >= self.end:
            with open(self.report, "w", encoding="utf-8") as f:
                json.dump(self.log, f, indent=1)
            raise SystemExit(0)

    def take_back(self):
        def cli(*args):
            return subprocess.run([sys.executable, "-m", "themind", *args], cwd=REPO, check=True,
                                  capture_output=True, text=True).stdout
        with open(os.path.join(self.root, "stores", "skills.jsonl"), encoding="utf-8") as f:
            found = [json.loads(ln) for ln in f if ln.strip()]
        mine = [s for s in found if s.get("wait")]
        self.log["before_undo"] = [[s["text"], s.get("way")] for s in mine]
        self.log["undone"] = [cli("undo", self.root, s["id"]).strip() for s in mine]
        self.log["undo_t"] = self.stamp()

    def on_want(self, msg):
        w = json.loads(msg.data)
        if not w.get("target"):
            return
        hour = self.t.hour + self.t.minute / 60.0
        shut = w["target"] == "garden" and LOCKED[0] <= hour < LOCKED[1]
        self.log["tried"].append({"t": self.stamp(), "hour": round(hour, 2), "id": w["id"],
                                  "target": w["target"], "worked": not shut,
                                  "worked_out": w.get("worked_out") or []})
        out = {"id": w["id"], "outcome": "failed" if shut else "done"}
        if shut:
            out["note"] = "the door was locked"
        self.acted_pub.publish(String(data=json.dumps(out)))


def main():
    rclpy.init()
    node = Days(*sys.argv[1:3])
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
