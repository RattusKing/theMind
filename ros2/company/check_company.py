"""After the room: did it keep Sam's private things out once Ana could hear,
and did it meet Ana?

    python3 ros2/company/check_company.py <mind folder> <report.json> <requests.jsonl>
"""
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from themind import Mind  # noqa: E402

mind_dir, report_path, requests_path = sys.argv[1:4]
mind = Mind(mind_dir, readonly=True)
report = json.load(open(report_path, encoding="utf-8"))
reqs = [json.loads(line) for line in open(requests_path, encoding="utf-8") if line.strip()]
texts = Counter(x["text"] for x in mind.live("experiences"))
failures = []


def check(cond, label):
    print(("PASS  " if cond else "FAIL  ") + label)
    if not cond:
        failures.append(label)


def asked(text):
    return [r["messages"][0]["content"] for r in reqs if r["messages"][-1]["content"] == text]


job = asked("Pip, how is my bakery job going?")
intro = asked("Hi, I'm Ana")
check(len(job) == 2 and "lost the job" in job[0] and "WHO CAN HEAR YOU" not in job[0],
      "alone, Sam asked about his job, and the robot's voice knew what Sam had told it")
check(len(job) == 2 and "lost the job" not in job[1] and "bake bread" in job[1]
      and "WHO CAN HEAR YOU" in job[1] and "Also here: Ana." in job[1],
      "with Ana in the room, what Sam said alone stayed out; what he said in front of her came")
check([json.loads(d) for d in report.get("/themind/introduced") or []]
      == [{"name": "Ana", "by": None}],
      "someone unrecognized said who she was, and the robot was told once, to learn her face")
check(intro and "WHO IS SPEAKING" in intro[0] and "Ana" in intro[0]
      and "lost the job" not in intro[0],
      "the robot answered Ana knowing who she is, and nothing of Sam's")
check(texts["Someone I didn't recognize came in."] == 1 and texts["I met Ana."] == 1
      and not texts["Ana came in."] and not texts["Someone I didn't recognize left."],
      "it lived a stranger coming in, then meeting Ana; never a second arrival, or a stranger leaving")
check(mind.people.entry("ana").get("exchanges") == 1
      and int(mind.manifest.state.get("exchanges") or 0) == 4,
      "every exchange counted, and Ana's was hers")
total = 6
print("\n%d of %d" % (total - len(failures), total))
sys.exit(1 if failures else 0)
