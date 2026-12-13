"""The room around the robot, for ros2/models_check.sh. Everything the robot
perceives here goes through real models: what its camera sees is rendered
by Gazebo and read by a real detector, and every voice in the room
(including the robot's own, coming back into its microphone) is spoken by
espeak-ng and heard by Whisper. Only face and speaker recognition are
scripted, as names.

The day: the robot is in the study, looking at the desk, until it has seen
what is on it (a slow runner's detector can take a while). Sam picks it up and
carries it to the living room. Someone it doesn't recognize comes in and
says "Hi, I'm Ana", then leaves. Sam asks where the laptop is, then asks to
be reminded to stretch in a minute.

    python3 ros2/models/day.py <report.json>
"""
import json
import subprocess
import sys
import threading
import time

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import String, UInt8MultiArray
from vision_msgs.msg import Detection2DArray

HZ = 5.0
READY_WITHIN = 240.0   # Gazebo, the camera, the detector and Whisper starting up
END = 146.0
VOICES = {"Sam": "en-us", "Ana": "en+f3", "robot": "en-gb"}
SCRIPT = [   # (seconds, what happens)
    (8.0, ("touch", {"kind": "picked up", "by": "Sam"})),
    (9.0, ("carry", 10.0)),
    (14.0, ("touch", {"kind": "put down", "by": "Sam"})),
    (18.0, ("faces", ["Sam", "unknown"])),
    (22.0, ("speak", "Ana", "Hi, I'm Ana.")),
    (32.0, ("faces", ["Sam"])),
    (50.0, ("speak", "Sam", "Pip, where did I leave my laptop?")),
    (64.0, ("speak", "Sam", "Remind me to stretch in one minute.")),
]


def voice(who, text):
    """The words, spoken: a WAV file's bytes."""
    return subprocess.run(["espeak-ng", "-v", VOICES[who], "-s", "140", "--stdout", text],
                          capture_output=True, check=True, timeout=30).stdout


class Day(Node):
    def __init__(self, report):
        super().__init__("models_day")
        self.report = report
        self.pubs = {"faces": self.create_publisher(String, "/themind/faces", 10),
                     "speaker": self.create_publisher(String, "/speech/speaker", 10),
                     "touch": self.create_publisher(String, "/themind/touch", 10)}
        self.mic = self.create_publisher(UInt8MultiArray, "/audio/utterance", 10)
        self.got = {"spoken": [], "robot_said": [], "speech_text": [], "heard": [],
                    "introduced": [], "place": [], "seen": [], "context": [],
                    "frames": [], "sightings": []}
        for topic, key in (("/speech/text", "speech_text"), ("/themind/heard", "heard"),
                           ("/themind/introduced", "introduced"), ("/themind/place", "place"),
                           ("/themind/context", "context"), ("/themind/experience", "sightings")):
            self.create_subscription(String, topic, self._keep(key), 10)
        self.create_subscription(String, "/themind/say", self._on_say, 10)
        self.create_subscription(Detection2DArray, "/detections", self._on_detections, 10)
        self.faces = ["Sam"]
        self.t, self.waited, self.step, self.started = 0.0, 0.0, 0, False
        self.create_timer(1.0 / HZ, self._on_tick)

    def _keep(self, key):
        def fn(msg):
            self.got[key].append(msg.data)
        return fn

    def _on_detections(self, msg):
        self.got["frames"].append(round(time.monotonic(), 2))   # how fast the detector keeps up
        names = sorted({d.results[0].hypothesis.class_id for d in msg.detections if d.results})
        if names and names not in self.got["seen"]:
            self.got["seen"].append(names)

    def _on_say(self, msg):
        # The robot's own voice goes out of its speaker and back into its microphone.
        self.got["robot_said"].append(msg.data)
        threading.Thread(target=self._speak, args=("robot", msg.data), daemon=True).start()

    def _speak(self, who, text):
        out = UInt8MultiArray()
        out.data = voice(who, text)
        if who != "robot":
            self._publish("speaker", "unknown" if who == "Ana" else who)
        self.mic.publish(out)

    def _publish(self, key, data):
        msg = String()
        msg.data = data if isinstance(data, str) else json.dumps(data)
        self.pubs[key].publish(msg)

    def _ready(self):
        """Everything is listening, the robot already knows it is in the study,
        and its camera has had a good enough look at the desk to have seen
        the laptop and the keyboard (however slowly the detector keeps up)."""
        saw = " ".join(self.got["sightings"])
        return (all(p.get_subscription_count() > 0 for p in self.pubs.values())
                and self.mic.get_subscription_count() > 0
                and "study" in self.got["place"] and self.got["seen"]
                and "I saw the laptop." in saw and "I saw the keyboard." in saw)

    def _on_tick(self):
        self._publish("faces", self.faces)
        if not self.started:
            self.waited += 1.0 / HZ
            if self._ready():
                self.started = True
                self.get_logger().info("everything is listening; the day begins")
            elif self.waited > READY_WITHIN:
                self.get_logger().error("not ready: %s" % json.dumps(self.got)[:400])
                self._finish(1)
            return
        self.t += 1.0 / HZ
        while self.step < len(SCRIPT) and SCRIPT[self.step][0] <= self.t:
            what = SCRIPT[self.step][1]
            self.step += 1
            if what[0] == "touch":
                self._publish("touch", what[1])
            elif what[0] == "carry":
                subprocess.run(["gz", "service", "-s", "/world/rooms/set_pose",
                                "--reqtype", "gz.msgs.Pose", "--reptype", "gz.msgs.Boolean",
                                "--timeout", "5000", "--req",
                                'name: "robot", position: {x: %s, y: 0, z: 1}' % what[1]],
                               check=False, capture_output=True, timeout=20)
            elif what[0] == "faces":
                self.faces = what[1]
            elif what[0] == "speak":
                self.got["spoken"].append({"who": what[1], "text": what[2]})
                threading.Thread(target=self._speak, args=(what[1], what[2]),
                                 daemon=True).start()
        if self.t >= END:
            self._finish(0)

    def _finish(self, code):
        with open(self.report, "w", encoding="utf-8") as f:
            json.dump(self.got, f, ensure_ascii=False, indent=1)
        raise SystemExit(code)


def main():
    rclpy.init()
    node = Day(sys.argv[1])
    code = 0
    try:
        rclpy.spin(node)
    except SystemExit as e:
        code = e.code or 0
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
    sys.exit(code)


if __name__ == "__main__":
    main()
