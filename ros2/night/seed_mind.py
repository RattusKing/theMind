"""A household for ros2/night_check.sh, on a clock where it is about half
past ten at night whatever the time really is: Sam, who last spoke to it
three hours ago and asked to be reminded to take their pills every night;
Alice, Sam's 8 year old daughter; Ben, a guest; and Rex, the dog, who is
usually fed around six. Prints the timezone the bridge should use.

    python3 ros2/night/seed_mind.py <mind folder>
"""
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from themind import Mind  # noqa: E402
from themind import body, commit, envelope  # noqa: E402

utc = datetime.now(timezone.utc)
offset = (22 - utc.hour + 12) % 24 - 12          # it is about 10 pm there
zone = "UTC%+d" % offset
local = utc + timedelta(hours=offset)
iso = lambda dt: (dt - timedelta(hours=offset)).strftime("%Y-%m-%dT%H:%M:%SZ")

mind = Mind(sys.argv[1], sync=True)
mind.manifest.set_setting("timezone", zone)
envelope.set_clock(lambda: utc - timedelta(hours=3))
try:
    mind.observe("hi, I'm Sam", "Hi Sam, nice to meet you.", who="Sam")
finally:
    envelope.set_clock(None)
mind.set_person("Alice", relation="daughter", of="Sam", age=8)
mind.set_person("Ben", household=False)
for day, minute in ((1, 50), (2, 5), (3, 0), (4, 55)):
    at = (local - timedelta(days=day)).replace(hour=17 if minute > 30 else 18, minute=minute,
                                               second=0, microsecond=0)
    body.experience(mind, "Sam was feeding Rex.", kind="saw", where="kitchen", present=["Sam"],
                    at=iso(at), activity={"who": None, "label": "feeding", "pet": "Rex"},
                    entities=["Rex"])
pills = local - timedelta(minutes=5)   # every night, and tonight's is due now
commit.promise(mind, "take my pills", iso(pills.replace(second=0, microsecond=0)),
               kind="remind", repeat={"days": list(range(7)), "at": pills.strftime("%H:%M")})
print(zone)
