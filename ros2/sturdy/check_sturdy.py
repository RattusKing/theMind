"""What goes wrong on a real robot, on real ROS 2: nodes that start in the
wrong order, settings written the way people write them, messages that make no
sense, and "stop" in the middle of a drive.

    python3 check_sturdy.py <bin folder of themind_ros> <folder to work in>
"""
import json
import os
import signal
import subprocess
import sys
import threading
import time

import rclpy
from geometry_msgs.msg import PoseWithCovarianceStamped
from nav2_msgs.action import NavigateToPose
from rclpy.action import ActionServer, CancelResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from std_msgs.msg import String

BIN, WORK = sys.argv[1:3]
HERE = os.path.dirname(os.path.abspath(__file__))
PASSED, FAILED, STARTED = [], [], []


def ok(cond, label):
    (PASSED if cond else FAILED).append(label)
    print("  %s - %s" % ("ok" if cond else "FAIL", label), flush=True)


def wait(what, seconds=20.0):
    """Until it is so. Whether it was, in time."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if what():
            return True
        time.sleep(0.05)
    return bool(what())


def start(name, command, home=None):
    log = open(os.path.join(WORK, name + ".log"), "w")
    p = subprocess.Popen([sys.executable] + command, stdout=log, stderr=subprocess.STDOUT, cwd=home or WORK,
                         env=dict(os.environ, HOME=home) if home else None)
    p.named = name
    STARTED.append(p)
    return p


def node_of_ours(name, exe, *settings):
    return start(name, [os.path.join(BIN, exe), "--ros-args"] + [x for s in settings for x in ("-p", s)])


def log_of(p):
    with open(os.path.join(WORK, p.named + ".log"), encoding="utf-8", errors="replace") as f:
        return f.read()


def text(data):
    msg = String()
    msg.data = data if isinstance(data, str) else json.dumps(data)
    return msg


rclpy.init()
robot = Node("the_rest_of_the_robot")
anytime = ReentrantCallbackGroup()
heard, drives = {}, []


def listen(topic):
    robot.create_subscription(String, topic, lambda m: heard.setdefault(topic, []).append(m.data), 10,
                              callback_group=anytime)


def last(topic):
    return json.loads(heard[topic][-1]) if heard.get(topic) else {}


def drive(goal):
    """A stand-in Nav2 that takes ten seconds to get anywhere."""
    drives.append("driving")
    for _ in range(100):
        time.sleep(0.1)
        if goal.is_cancel_requested:
            goal.canceled()
            drives.append("cancelled")
            return NavigateToPose.Result()
    goal.succeed()
    drives.append("arrived")
    return NavigateToPose.Result()


def main():
    zones = os.path.join(WORK, "zones.json")
    with open(zones, "w") as f:
        json.dump({"zones": [{"name": "kitchen", "min": [-2, -2], "max": [2, 2]},
                             {"name": "garden", "min": [4, 4], "max": [6, 6]}]}, f)
    for topic in ("themind/state", "themind/stop", "themind/acted", "pip/themind/state"):
        listen(topic)
    say = {t: robot.create_publisher(String, t, 10) for t in (
        "themind/faces", "themind/touch", "themind/place", "themind/heard", "themind/intention", "themind/stop",
        "pip/themind/place")}
    ActionServer(robot, NavigateToPose, "navigate_to_pose", drive, callback_group=anytime,
                 cancel_callback=lambda _r: CancelResponse.ACCEPT)
    # a localizer that said where it is once, before anything of ours was up
    amcl = robot.create_publisher(PoseWithCovarianceStamped, "amcl_pose", QoSProfile(
        depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL, reliability=ReliabilityPolicy.RELIABLE))
    pose = PoseWithCovarianceStamped()
    pose.header.frame_id = "map"
    amcl.publish(pose)
    robot.create_timer(0.2, lambda: say["themind/faces"].publish(text(["Sam"])), callback_group=anytime)
    executor = MultiThreadedExecutor(4)
    executor.add_node(robot)
    threading.Thread(target=executor.spin, daemon=True).start()

    # settings, all at once: three that start, and two that say what is wrong
    home = os.path.join(WORK, "home")
    os.makedirs(home)
    pip = start("launch", [os.environ["ROS2"], "launch", "themind_ros", "themind.launch.py", "namespace:=pip",
                           "api_port:=0", "think_seconds:=60", "state_seconds:=1", "emergency_contact:='02079460000'"], home)
    phone = node_of_ours("phone", "bridge", "mind:=%s/m1" % WORK, "api_port:=0", "emergency_contact:=02079460000")
    often = node_of_ours("often", "bridge", "mind:=%s/m2" % WORK, "api_port:=0", "think_seconds:=often")
    sees = node_of_ours("perception", "perception", "zones:=" + zones, "pose_topic:=amcl_pose", "pose_type:=covariance")
    car = start("example", [os.path.join(HERE, "..", "examples", "go_where_it_wants.py"), "--ros-args",
                            "-p", "zones:=" + zones])
    ok(wait(lambda: phone.poll() == 1 and often.poll() == 1) and "Put it in quotes" in log_of(phone)
       and "should be a number, like think_seconds:=300.0" in log_of(often)
       and "Traceback" not in log_of(phone) + log_of(often), "a setting it can't read is refused with what to write")
    ok(wait(lambda: last("pip/themind/state")), "launched with think_seconds:=60, a phone number and a name of its own, it starts")
    try:
        with open(os.path.join(home, "themind-mind", "manifest.json"), encoding="utf-8") as f:
            kept = f.read()
    except OSError:
        kept = ""
    ok('"02079460000"' in kept and os.listdir(home).count("~") == 0, "its mind is in the home folder, with every digit of the number")

    # the mind starts last, after everything has been said once
    ok(wait(lambda: "listening" in log_of(sees)), "perception is up first")
    time.sleep(3)
    mind = node_of_ours("mind", "bridge", "mind:=%s/m" % WORK, "api_port:=0", "state_seconds:=0.5",
                        "reach_seconds:=0.0", "intend_seconds:=0.0")
    ok(wait(lambda: last("themind/state").get("where") == "kitchen"), "started late, it learns where it has been all along")
    ok(wait(lambda: last("themind/state").get("present") == ["Sam"]), "and who is there")
    ok(last("pip/themind/state").get("where") is None and last("pip/themind/state").get("present") == [],
       "and the other robot on this network heard none of it")

    # messages that make no sense
    for topic, data in (("touch", '{"text": null}'), ("place", '"\\ud800"'), ("place", "den \ufffd"), ("heard", "[[["),
                        ("heard", '{"who": 5, "text": {"a": 1}}'), ("touch", "[1]"), ("place", "kitchen")):
        say["themind/" + topic].publish(text(data))
        time.sleep(0.1)
    say["themind/heard"].publish(text({"who": "Sam", "text": "The test came back positive"}))
    say["themind/heard"].publish(text({"who": "Sam", "text": "stop"}))
    ok(wait(lambda: heard.get("themind/stop")) and mind.poll() is None, "after seven messages that make no sense, it still hears stop")
    ok("positive" not in log_of(mind), "and what people say isn't in its log")

    # stop, in the middle of a drive
    def want(i, place, until="2199-01-01T00:00:00Z"):
        say["themind/intention"].publish(text({"id": i, "kind": "go", "target": place, "text": "go", "expires": until}))
    acted = lambda: [(json.loads(d).get("intention") or json.loads(d).get("id"), json.loads(d)["outcome"]) for d in heard.get("themind/acted", [])]
    wait(lambda: say["themind/intention"].get_subscription_count() > 0)
    want("old", "garden", "2020-01-01T00:00:00Z"), want("w1", "kitchen"), want("w2", "garden")
    ok(wait(lambda: drives) and drives == ["driving"], "it drives somewhere it wanted to go")
    say["themind/stop"].publish(text({"reason": "interrupted"}))
    time.sleep(0.5)
    ok(drives == ["driving"], "talked over, it drives on")
    said = time.monotonic()
    say["themind/stop"].publish(text({"who": "Sam", "reason": "asked"}))
    ok(wait(lambda: "cancelled" in drives, 5) and time.monotonic() - said < 2, "told to stop, it stops driving at once")
    time.sleep(2)
    ok(drives == ["driving", "cancelled"] and len(acted()) == 3 and {o for _i, o in acted()} == {"declined"},
       "and doesn't set off for the next, or for one that was out of date")
    want("w3", "garden")
    ok(wait(lambda: drives[2:] == ["driving"]), "asked for later, it drives again")
    car.send_signal(signal.SIGINT)
    ok(wait(lambda: drives[2:] == ["driving", "cancelled"], 5), "shut down in the middle of a drive, it takes the drive back first")
    ok(all(p.poll() is None for p in (mind, sees, pip)), "everything else is still up at the end")


try:
    main()
finally:
    for p in STARTED:
        if p.poll() is None:
            p.send_signal(signal.SIGINT)
    for p in STARTED:
        try:
            p.wait(12)
        except subprocess.TimeoutExpired:
            p.kill()
print("\n%d of %d" % (len(PASSED), len(PASSED) + len(FAILED)), flush=True)
if FAILED:
    for p in STARTED:
        print("== %s\n%s" % (p.named, log_of(p)[-2500:]))
os._exit(1 if FAILED else 0)
