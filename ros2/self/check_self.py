"""After Sam has talked with both robots: did the same days make two different
someones, and did each one's voice know who it is, what matters to it, how it
is seen, what it could have done differently, and what it had thought through?

    python3 ros2/self/check_self.py <folder of robot a> <folder of robot b>

Each folder holds mind/, report.json and requests.jsonl.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from themind import Mind  # noqa: E402
from themind.nature import drawn  # noqa: E402

failures = []


def check(cond, label):
    print(("PASS  " if cond else "FAIL  ") + label)
    if not cond:
        failures.append(label)


class Robot:
    def __init__(self, folder):
        self.mind = Mind(os.path.join(folder, "mind"), readonly=True)
        self.got = json.load(open(os.path.join(folder, "report.json"), encoding="utf-8"))
        with open(os.path.join(folder, "requests.jsonl"), encoding="utf-8") as f:
            self.reqs = [json.loads(line) for line in f if line.strip()]
        self.me = self.mind.who_am_i("Sam")

    def asked(self, text):
        for r in self.reqs:
            msgs = r.get("messages") or []
            if msgs and "You are Pip" in msgs[0]["content"] and msgs[-1]["content"] == text:
                return msgs[0]["content"]
        return ""

    def lived(self):
        return [x["text"] for x in self.mind.live("experiences") if x.get("kind") in ("saw", "heard")]


a, b = Robot(sys.argv[1]), Robot(sys.argv[2])
for r in (a, b):
    print(json.dumps(r.me, ensure_ascii=False, indent=1))
    print("stops:", r.got.get("/themind/stop"), "said:", [d for _t, d in r.got.get("/themind/say", [])])
print()

check(a.lived()[:40] == b.lived()[:40] and len(a.lived()) >= 40,
      "both lived the same nine days, and remember them the same")
check(a.me["nature"] != b.me["nature"]
      and (a.me["likes"], a.me["dislikes"]) != (b.me["likes"], b.me["dislikes"])
      and all(abs(r.me["leanings"][d] - v) <= 0.21 for r in (a, b)
              for d, v in drawn(r.mind.manifest.mind_id).items()),
      "and came out of them two different someones, each still leaning the way it was born")
WHO = "Pip, who are you, really? Are you the same as every other robot?"
check(all(r.asked(WHO) and "HOW YOU LEAN (they're asking who you are" in r.asked(WHO)
          and all(t in r.asked(WHO) for t in r.me["likes"][:2]) for r in (a, b))
      and a.asked(WHO).split("HOW YOU LEAN", 1)[1][:400] != b.asked(WHO).split(
          "HOW YOU LEAN", 1)[1][:400],
      "asked who it is, each one's voice was given its own answer, from its own life")
check(all("WHAT MATTERS TO YOU" in r.asked("What matters to you?")
          and "I've kept 9 of the things I said I'd do, over 9 days" in r.asked("What matters to you?")
          for r in (a, b)),
      "each knew its word matters to it, and why: it kept it nine days running")
check(all(any(t.startswith("Sam says I'm funny") for t in r.me["seen_as"]) for r in (a, b)),
      "'You're so funny!' was weighed against what it has seen of itself")
stops = [[json.loads(d) for _t, d in r.got.get("/themind/stop", [])] for r in (a, b)]
check(all(any(s.get("reason") == "interrupted" and s.get("who") == "Sam" and s.get("too_soon")
              for s in ss) for ss in stops)
      and all(any("I could have waited until Sam finished talking." in t
                  for t in r.me["would_do_differently"]) for r in (a, b)),
      "cut off the moment it began, it stopped, and knew it could have waited")
thoughts = [next((t for t in r.mind.thoughts("Sam") if "bird bath" in t["question"]), None)
            for r in (a, b)]
check(all(t and t["state"] == "answered" and [s["how"] for s in t["steps"]][:2] in (
          ["remember", "suppose"], ["remember", "weigh"]) and len(t["steps"]) >= 3 for t in thoughts)
      and all("the birds I've heard" in t["answer"] for t in thoughts),
      "asked to think about the bird bath, it held the question and thought it through in steps")
BACK = "Pip, did you think about the bird bath?"
check(all("WHAT YOU'VE BEEN THINKING OVER" in r.asked(BACK) and "by the hedge" in r.asked(BACK)
          for r in (a, b)),
      "and when Sam asked, the voice knew where it had come to")
check(all(not r.mind.who_am_i("Alice")["seen_as"] and not r.mind.thoughts("Alice") for r in (a, b)),
      "none of what was between it and Sam is anyone else's")

print("\n%s" % ("all of it held" if not failures else "%d check(s) failed" % len(failures)))
sys.exit(1 if failures else 0)
