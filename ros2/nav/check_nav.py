"""After the drive: did the robot go where the mind wanted, and was that lived?

    python3 ros2/nav/check_nav.py <mind folder> <goals.jsonl>
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from themind import Mind  # noqa: E402
from themind.store import Jsonl  # noqa: E402

mind_dir, goals_path = sys.argv[1], sys.argv[2]
mind = Mind(mind_dir, readonly=True)
goals = [json.loads(line) for line in open(goals_path, encoding="utf-8") if line.strip()]
ended = {r.get("text"): r.get("retired") for r in Jsonl(
    os.path.join(mind_dir, "archive", "intentions.jsonl"), validate=False).load()}
lived = {x["text"]: x for x in mind.live("experiences")}
failures = []


def check(cond, label):
    print(("PASS  " if cond else "FAIL  ") + label)
    if not cond:
        failures.append(label)


spots = sorted((round(g["x"], 2), round(g["y"], 2)) for g in goals)
check(spots == [(-8.0, 0.0), (2.0, 12.0), (5.0, 0.0)] and all(g["frame"] == "map" for g in goals),
      "Nav2 was sent to the middle of the garden, the attic and the dock, in the map frame")
garden = lived.get("I did what I wanted to: go back to the garden.") or {}
check(ended.get("I'd like to go back to the garden; the frost was on the path this morning.")
      == "done" and garden.get("where") == "garden",
      "it got to the garden, and going there was lived, there")
check(ended.get("I'd like to go up to the attic again.") == "failed"
      and "I tried to go up to the attic again, and couldn't." in lived,
      "it could not get up to the attic, and trying was lived")
check(ended.get("I need to charge.") == "done" and "I did what I wanted to: charge." in lived,
      "running low, it needed to charge, and the robot took it to the dock")
check([w["text"] for w in mind.intending()] == ["I want to look at the kettle again."],
      "the want it does not act on (looking at the kettle) was left for the robot's other code")
total = 5
print("\n%d of %d" % (total - len(failures), total))
sys.exit(1 if failures else 0)
