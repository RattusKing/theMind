"""After the day: did it keep what it should, forget what it was asked to,
keep its word, and keep nothing from the bathroom?

    python3 ros2/home/check_home.py <mind folder> <report.json> <requests.jsonl>
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from themind import Mind  # noqa: E402

mind_dir, report_path, requests_path = sys.argv[1:4]
mind = Mind(mind_dir, readonly=True)
report = json.load(open(report_path, encoding="utf-8"))
reqs = [json.loads(line) for line in open(requests_path, encoding="utf-8") if line.strip()]
folder = ""   # everything it keeps (the manifest only names the private room)
for root, _dirs, files in os.walk(os.path.join(mind_dir, "stores")):
    for name in files:
        folder += open(os.path.join(root, name), encoding="utf-8", errors="replace").read()
moments = mind.live("experiences")
lived = [x["text"] for x in moments]
failures = []


def check(cond, label):
    print(("PASS  " if cond else "FAIL  ") + label)
    if not cond:
        failures.append(label)


def asked(text):
    return [r["messages"][0]["content"] for r in reqs
            if r["messages"] and r["messages"][-1]["content"] == text]


keys = asked("where are my keys?")
check(keys and "the keys: in the hall" in keys[0],
      "asked where the keys are, the robot's voice knew it last saw them in the hall")
check(keys and "Sam usually comes in around" in keys[0],
      "and knew Sam usually comes in around now")
check(any("Time to stretch, Sam!" in s for s in report.get("say", [])) and not mind.commitments("Sam")
      and any(r.get("kind") == "kept" for r in mind.live("self_memory")),
      "a minute after Sam asked, it reminded Sam to stretch, and kept its word")
check("bakery" not in folder.lower(),
      "Sam said 'forget that', and the bakery is nowhere in the folder, archive included")
check("party" not in folder.lower() and not mind.manifest.state.get("off_record_t", "") > (
          mind.manifest.state.get("on_record_t") or ""),
      "off the record, the surprise party was never kept; and it is back on the record")
check(lived.count("Sam patted my head.") == 1,
      "a pat on the head, reported twice in a moment, was one moment")
pat = next((x for x in moments if x["text"] == "Sam patted my head."), {})
kitchen = next((x for x in moments if x["text"] == "I arrived at the kitchen."), {})
check("bathroom" not in folder.lower() and "feel well" not in folder.lower()
      and (kitchen.get("last_t") or "") > (pat.get("t") or "~"),
      "nothing from the bathroom was kept, not arriving nor what Sam said there; "
      "coming back to the kitchen was")
total = 7
print("\n%d of %d" % (total - len(failures), total))
sys.exit(1 if failures else 0)
