"""After the conversation: did the robot speak first, answer, and show how it was?

    python3 ros2/talk/check_talk.py <mind folder> <report.json> <requests.jsonl>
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
failures = []


def check(cond, label):
    print(("PASS  " if cond else "FAIL  ") + label)
    if not cond:
        failures.append(label)


say = report.get("say") or []
said = [json.loads(s) for s in report.get("said") or []]
opener, answer = (say + [None, None])[:2]
check(len(report.get("reach") or []) >= 1 and opener ==
      "Hey Sam! How did the first day at the bakery go?",
      "Sam walked in and the robot brought up the bakery first, in words a voice can say")
check(said and said[0].get("reach_id") and not mind.reaching("Sam")
      and any(r.get("kind") == "opened" for r in mind.live("self_memory")),
      "the mind remembers having spoken first, and has nothing more to push")
check(answer == "Good luck with it, Sam. You'll be great!" and len(say) == 2,
      "Sam answered, and the robot answered him once, without markdown or emoji")
first = reqs[0]["messages"][0]["content"] if reqs else ""
second = reqs[1]["messages"] if len(reqs) > 1 else []
check(first.startswith("You are Pip") and "speaking out loud" in first and "WRITING FIRST" in first
      and second and second[0]["content"].startswith("You are Pip")
      and "INNER CONTEXT" in second[0]["content"]
      and [m["role"] for m in second[1:]] == ["assistant", "user"],
      "the model was asked as Pip, out loud, with the mind's context and what it had just said")
check(int(mind.manifest.state.get("exchanges") or 0) == 2,
      "the conversation counted: the one ten hours ago, and this one")
moods = [json.loads(m)["label"] for m in report.get("mood") or []]
check(moods and moods[0] != "tired" and moods[-1] == "tired" and moods.count("tired") == 1,
      "its mood was published when it changed, and once the battery ran low it showed tired, once")
total = 6
print("\n%d of %d" % (total - len(failures), total))
sys.exit(1 if failures else 0)
