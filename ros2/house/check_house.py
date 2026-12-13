"""After the afternoon: did it learn how the house does things, know what
was on and where things usually are, keep Sam's goal and how he likes to be
talked to, pass on his message to Alice, and know what she'd missed?

    python3 ros2/house/check_house.py <mind folder> <report.json> <requests.jsonl>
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


reach = [json.loads(d) for _t, d in got.get("/themind/reach", [])]
says = [d for _t, d in got.get("/themind/say", [])]
lived = [x["text"] for x in mind.live("experiences")]
print("reach:", [(r.get("kind"), r.get("who"), r.get("text")) for r in reach])
print("said:", says)
print("procedures:", mind.procedures())
print("home:", mind.home())
print("messages:", mind.messages())
print()

check([(p["task"], p["who"]) for p in mind.procedures()] == [("feed Rex", "Sam")]
      and mind.procedures()[0]["steps"] == ["one scoop of the dry food", "fresh water",
                                            "put the bowl by the back door"],
      "Sam showed it how to feed Rex, and it kept the steps")
house = [r for r in reach if r.get("kind") == "home"]
check(len(house) == 1 and house[0]["who"] == "Sam"
      and house[0]["text"].startswith("Tell Sam: The stove has been on for ")
      and "Sam, the stove's been on for over an hour." in says
      and any(t.startswith("I told Sam: the stove has been on for ") for t in lived),
      "alone with Sam, it told him once that the stove had been on over an hour")
check(house and (house[0].get("style") or {}).get("volume") == "loud",
      "and said it loudly, the way Sam asked to be spoken to")
kettle = asked("Pip, is the kettle done?")
check("AROUND THE HOUSE" in kettle and "- The kettle: on" in kettle
      and "should be done in about" in kettle,
      "asked about the kettle, the voice knew it was on and when it would be done")
keys = asked("Pip, where are my keys?")
check("the keys: in the kitchen" in keys and "(usually in the hall)" in keys,
      "asked for his keys: in the kitchen, though they usually live in the hall")
water = asked("Pip, how am I doing with the water?")
check("WHAT SAM IS WORKING ON" in water and "Drink more water" in water
      and "never nag" in water,
      "asked about his goal, the voice knew it and how it's going")
msg = [r for r in reach if r.get("kind") == "message"]
check(len(msg) == 1 and msg[0]["who"] == "Alice" and msg[0]["from"] == "Sam"
      and "Alice, Sam says he'll be late tonight." in says and mind.messages() == []
      and "I passed on Sam's message to Alice." in lived,
      "when Alice came home, it passed on Sam's message, once, and remembers doing it")
check(not any(r.get("kind") == "message" and r.get("who") == "Sam" for r in reach)
      and all(r.get("who") != "Sam" for r in msg),
      "and never to anyone else")
where = asked("Pip, where's Sam?")
check("WHAT ALICE MAY NOT KNOW YET" in where and "- Sam left (" in where,
      "asked where Sam is, it knew Alice hadn't been there when he went out")
rex = asked("Pip, can you feed Rex?")
check("HOW IT'S DONE HERE" in rex and "To feed Rex (as Sam showed you): one scoop of the dry "
      "food; then fresh water; then put the bowl by the back door." in rex,
      "asked by Alice to feed Rex, the voice knew how Sam does it")
total = 10
print("\n%d of %d" % (total - len(failures), total))
sys.exit(1 if failures else 0)
