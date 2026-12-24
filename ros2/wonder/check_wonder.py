"""After the morning: did it picture the rooms before it looked, see what it
expected sooner, notice what was different, have that on its mind and in its
words, know what came of checking on Sam, and tell a dream as a dream?

    python3 ros2/wonder/check_wonder.py <mind folder> <report.json> <requests.jsonl>
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from themind import Mind  # noqa: E402

mind_dir, report_path, requests_path = sys.argv[1:4]
mind = Mind(mind_dir, readonly=True)
got = json.load(open(report_path, encoding="utf-8"))
reqs = [json.loads(line) for line in open(requests_path, encoding="utf-8") if line.strip()]
failures = []
FOUND = "I found the keys in the kitchen; I'd have pictured them in the hall."


def check(cond, label):
    print(("PASS  " if cond else "FAIL  ") + label)
    if not cond:
        failures.append(label)


def asked(text):
    for r in reqs:
        msgs = r.get("messages") or []
        if msgs and msgs[0]["content"].startswith("You are Pip") and msgs[-1]["content"] == text:
            return msgs[0]["content"]
    return ""


def data(topic):
    return [json.loads(d) for _t, d in got.get(topic, [])]


expecting = data("/themind/expecting")
saw = [e.get("text") for e in data("/themind/experience")]
moods = [m.get("label") for m in data("/themind/mood")]
states = data("/themind/state")
says = [d for _t, d in got.get("/themind/say", [])]
effects = mind.effects("Sam")["recent"]
print("expecting:", expecting)
print("saw:", saw)
print("moods:", moods)
print("said:", says)
print("surprises:", mind.surprises("Sam"))
print("effects:", effects)
print()

check(expecting == [{"where": "hall", "things": ["keys"]},
                    {"where": "kitchen", "things": ["blue mug"]}],
      "coming into each room, it pictured what is usually there")
check("I saw the blue mug." in saw and "I saw the cup." not in saw,
      "two frames were enough for the mug it expected, and not for a cup it didn't")
check(any(s["text"] == FOUND for s in mind.surprises("Sam")) and "surprised" in moods,
      "the keys in the kitchen were a surprise, and it showed")
check(any(i["kind"] == "surprise" and i["text"] == FOUND
          for s in states for i in s.get("on_its_mind") or [])
      and all(len(s.get("on_its_mind") or []) <= 3 for s in states),
      "that was on its mind, among at most three things")
mindful = asked("Pip, what's on your mind?")
check("WHAT'S ON YOUR MIND" in mindful and FOUND in mindful,
      "asked what was on its mind, the voice knew")
dream = asked("Pip, did you dream last night?")
check("WHAT YOU DREAMED (they're asking; none of it happened" in dream
      and "- I dreamed I was in the " in dream,
      "asked whether it dreamed, it had one to tell, as a dream")
check(not any("dreamed" in x["text"] or "pictured" in x["text"]
              for x in mind.live("experiences")),
      "and nothing it imagined became a memory")
check("I'm here if you'd like company." in says
      and any(e["act"] == "check" and e["effect"] == "better" and e["cause"] == "maybe"
              and e["text"].startswith("I checked on Sam, and ")
              and e["text"].endswith(" they seemed happy.") for e in effects),
      "it checked on Sam, saw their face clear, and says maybe that was it")
total = 8
print("\n%d of %d" % (total - len(failures), total))
sys.exit(1 if failures else 0)
