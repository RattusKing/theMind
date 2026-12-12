"""After the day: did real perception, end to end, become the right moments?

    python3 ros2/models/check_models.py <mind folder> <report.json> <requests.jsonl>
"""
import difflib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from themind import Mind  # noqa: E402

mind_dir, report_path, requests_path = sys.argv[1:4]
mind = Mind(mind_dir, readonly=True)
report = json.load(open(report_path, encoding="utf-8"))
reqs = [json.loads(line) for line in open(requests_path, encoding="utf-8") if line.strip()]
moments = mind.live("experiences")
lived = [x["text"] for x in moments]
failures = []


def check(cond, label):
    print(("PASS  " if cond else "FAIL  ") + label)
    if not cond:
        failures.append(label)


def words(text):
    return " ".join(re.sub(r"[^a-z0-9' ]+", " ", str(text).lower()).split())


def close(a, b):
    return difflib.SequenceMatcher(None, words(a), words(b)).ratio()


print("what the detector saw:", report["seen"])
frames = report.get("frames") or []
if len(frames) > 1:
    print("detector frames: %d over %.0f s (%.1f a second; the longest gap %.1f s)" % (
        len(frames), frames[-1] - frames[0], (len(frames) - 1) / max(0.01, frames[-1] - frames[0]),
        max(b - a for a, b in zip(frames, frames[1:]))))
print("what Whisper heard:", report["speech_text"])
print("what reached the mind as someone speaking:", report["heard"])
print("what the robot said:", report["robot_said"])
print("introduced:", report["introduced"])
print("lived:", lived)
print()

study = [x for x in moments if x.get("kind") == "saw" and x.get("where") == "study"]
check(any(x["text"] == "I saw the laptop." for x in study)
      and any(x["text"] == "I saw the keyboard." for x in study),
      "a real detector, reading what Gazebo's camera rendered, saw the laptop and the "
      "keyboard in the study")
check(not any(x["text"] == "I saw the person." for x in moments),
      "and no person was ever a thing it saw")
check("I was carried to the living room." in lived,
      "picked up and carried to the living room, it knows it was carried there")

heard = [json.loads(h) for h in report["heard"]]
intro = next((h for h in heard if re.search(r"\bI'?m\b", h.get("text", ""), re.I)), None)
said_name = None
if intro:
    m = re.search(r"\bI'?m\s+([A-Z][a-z]+)", intro["text"])
    said_name = m.group(1) if m else None
met = [json.loads(x).get("name") for x in report["introduced"]]
check(said_name is not None and said_name in met and mind.people.resolve(said_name),
      "someone it didn't recognize said who they were, and it met them by the name its "
      "ears heard (%s)" % said_name)

asked = next((r for r in reqs if r["messages"] and r["messages"][0]["content"].startswith("You are Pip")
              and "laptop" in r["messages"][-1]["content"].lower()), None)
check(asked is not None and "the laptop: in the study" in asked["messages"][0]["content"],
      "asked out loud where the laptop is, its voice knew: in the study, where it saw it")

check(any("time to stretch" in s for s in report["robot_said"]) and not mind.commitments("Sam")
      and any(r.get("kind") == "kept" for r in mind.live("self_memory")),
      "heard through Whisper, 'remind me to stretch in one minute' was kept, and a minute "
      "later it reminded Sam")

spoken = [s["text"] for s in report["spoken"]]
mine = [h["text"] for h in heard if max([close(h["text"], s) for s in report["robot_said"]] or [0])
        > max([close(h["text"], s) for s in spoken] or [0])]
check(len(report["speech_text"]) > len(heard) and not mine and len(heard) == len(spoken),
      "its own voice came back through the microphone and Whisper (%d times) and was never "
      "taken for someone speaking; everyone else's words were"
      % (len(report["speech_text"]) - len(heard)))

total = 7
print("\n%d of %d" % (total - len(failures), total))
sys.exit(1 if failures else 0)
