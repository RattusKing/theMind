"""theMind on a robot without ROS: a plain Python loop, any SDK.

    python3 examples/robot_without_ros.py                 # no model: shows the wiring
    THEMIND_BASE_URL=http://localhost:11434/v1 THEMIND_MODEL=llama3.2 \\
        python3 examples/robot_without_ros.py             # with a model: it talks

`PretendRobot` stands in for your robot's SDK (LeRobot, Reachy, Unitree's
Python SDK, your own). Wherever your SDK hands you a battery level, a pose,
a detector frame, recognized faces or speech-to-text, pass it to the
`RobotMind`; whatever it gives back is yours to say, show or do. theMind
never moves the robot: the one place this example moves it is
`walk_to`, in your code, because you chose to.
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from themind.robot import RobotMind, openai_chat  # noqa: E402

ZONES = {"zones": [{"name": "kitchen", "min": [-6, -3], "max": [-2, 3]},
                   {"name": "garden", "polygon": [[2, -3], [8, -3], [8, 3], [2, 3]]},
                   {"name": "dock", "min": [-9, -1], "max": [-7, 1]}]}


class PretendRobot:
    """What a robot SDK gives you, scripted: one morning, second by second."""

    def __init__(self, out=print):
        self.x, self.y = -4.0, 0.0
        self.said = []
        self.out = out

    def morning(self):
        for t in range(0, 40):
            frame = {"t": float(t), "pose": (self.x, self.y), "battery": 0.9 if t < 30 else 0.1}
            if 3 <= t < 7:
                frame["detections"] = [("cup", 0.91), ("person", 0.97)]
            if 5 <= t < 12:
                frame["faces"] = ["Sam"]
            if t == 8:
                frame["speech"] = ("Sam", "I start at the bakery today and I'm nervous")
            if t == 15:
                self.x, self.y = 5.0, 0.5          # it rolls out to the garden
            if 18 <= t < 22:
                frame["detections"] = [("apple_tree", 0.8)]
            if t == 20:
                frame["sound"] = ("doorbell", 0.8)
            yield frame

    def speak(self, text):
        self.said.append(text)
        self.out("  robot says: %s" % text)

    def show(self, mood):
        self.out("  robot shows: %s (eyes, lights, posture)" % mood["label"])

    def walk_to(self, xy):
        self.out("  robot walks to %.1f, %.1f" % xy)
        self.x, self.y = xy
        return True


def main(folder=None, chat=None, quiet=False):
    base, model = os.environ.get("THEMIND_BASE_URL"), os.environ.get("THEMIND_MODEL")
    if chat is None and base and model:
        chat = openai_chat(base, model)
    folder = folder or tempfile.mkdtemp(prefix="robot-mind-")
    out = print if not quiet else (lambda *a, **k: None)
    robot = PretendRobot(out)
    mind = RobotMind(folder, chat=chat, persona="You are Pip, a small, curious house robot.",
                     zones=ZONES, gone_seconds=4.0, clock=lambda: 0.0)
    for frame in robot.morning():
        t = frame["t"]
        mind.battery(frame["battery"])
        if mind.pose(*frame["pose"], t=t):
            out("t=%2d  arrived: %s" % (t, mind.senses.where))
        for thing in mind.seen(frame.get("detections", []), t=t):
            out("t=%2d  saw: %s" % (t, thing))
        if mind.faces(frame.get("faces", []), t=t) is not None:
            out("t=%2d  in the room: %s" % (t, mind.senses.present))
        if "sound" in frame and mind.sound(*frame["sound"], t=t):
            out("t=%2d  heard: %s" % (t, frame["sound"][0]))
        if "speech" in frame:
            who, text = frame["speech"]
            out("t=%2d  %s says: %s" % (t, who, text))
            reply = mind.heard(text, who=who, t=t)
            if isinstance(reply, str):
                robot.speak(reply)
            elif reply:   # no model: the context is yours to give your own dialogue
                out("  (no model: %d characters of context for your dialogue)"
                    % len(reply["context"]))
                mind.said("Good luck today, Sam. You'll be great.", t=t)
        for event in mind.tick(t=t):
            if event["type"] == "say":
                robot.speak(event["text"])
            elif event["type"] == "mood":
                robot.show(event["mood"])
            elif event["type"] == "present":
                out("t=%2d  in the room: %s" % (t, event["present"]))
            elif event["type"] == "intention":
                want = event["intention"]
                out("t=%2d  it would like to: %s" % (t, want["text"]))
                # Yours to decide. This robot goes to charge when it needs to,
                # and goes where it wants if that is a room on its map.
                target = "dock" if want.get("need") == "energy" else want.get("target")
                spot = mind.zones.center(target) if target else None
                if spot and robot.walk_to(spot):
                    mind.place(target)            # it got there
                    mind.acted(want["id"], "done")
                else:
                    mind.acted(want["id"], "declined")
    out("\nWhat it lived, in %s:" % folder)
    for x in mind.mind.live("experiences"):
        out("  - %s%s" % (x["text"], " (%s)" % x["where"] if x.get("where") else ""))
    return mind, robot


if __name__ == "__main__":
    main()
