"""After the perceived morning: did the mind live it once, as it happened?

    python3 ros2/perception/check_perception.py <mind folder> <report.json>
"""
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from themind import Mind  # noqa: E402

mind_dir, report_path = sys.argv[1], sys.argv[2]
mind = Mind(mind_dir, readonly=True)
report = json.load(open(report_path, encoding="utf-8"))
xs = mind.live("experiences")
texts = Counter(x["text"] for x in xs)
by_text = {x["text"]: x for x in xs}
pub = report.get("published") or {}
failures = []


def check(cond, label):
    print(("PASS  " if cond else "FAIL  ") + label)
    if not cond:
        failures.append(label)


check(pub.get("/themind/place") == ["kitchen", "garden"]
      and texts["I arrived at the kitchen."] == 1 and texts["I arrived at the garden."] == 1,
      "odometry and two zones became two arrivals; the doorway between was no place; parked "
      "in the garden, one pose and then a quiet localizer was enough")
check(texts["I saw the cup."] == 1 and by_text["I saw the cup."]["where"] == "kitchen"
      and by_text["I saw the cup."]["src"]["ref"] == "camera",
      "a detector repeating 'cup' for four seconds was one moment, in the kitchen")
check(texts["I saw the apple tree."] == 1 and by_text["I saw the apple tree."]["where"] == "garden",
      "and 'apple_tree' in the garden was seeing the apple tree there")
check(not any("person" in t or "vase" in t for t in texts),
      "a person-shaped detection was never a thing it saw, and a weak guess was nothing")
check(texts["Sam came in."] == 1 and texts["Sam left."] == 1
      and texts["Someone I didn't recognize came in."] == 1
      and texts["Someone I didn't recognize left."] == 1
      and not any("unknown" in t.lower() for t in texts),
      "face recognition at 5 Hz was Sam coming in once and leaving once; the unknown face was "
      "someone it didn't recognize, once, and never a name")
check(len(report.get("context") or []) == 1 and report["context"][0].get("who") == "Sam"
      and report["context"][0].get("heard") == "I start at the bakery today and I'm nervous",
      "speech-to-text, named by speaker recognition, reached the robot's dialogue as Sam's")
check(int(mind.manifest.state.get("exchanges") or 0) == 1,
      "its own voice coming back through the microphone was never heard as someone else's")
check(texts["I heard a doorbell."] == 1 and by_text["I heard a doorbell."]["where"] == "garden"
      and not any("speech" in t for t in texts),
      "the sound classifier's doorbell was heard once, where it rang; speech was not a sound")
check(all(x.get("src", {}).get("kind") == "sensed" for x in xs) and len(xs) == 9,
      "nine moments in all, each in the body's own report")
total = 9
print("\n%d of %d" % (total - len(failures), total))
sys.exit(1 if failures else 0)
