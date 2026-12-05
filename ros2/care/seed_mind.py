"""A household for ros2/care_check.sh, on a clock where it is mid-afternoon
whatever the time really is: Sam, who usually eats around half twelve;
Alice, Sam's 8 year old daughter; and Ana, lying down since late morning.
Prints the timezone the bridge should use.

    python3 ros2/care/seed_mind.py <mind folder>
"""
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from themind import Mind  # noqa: E402
from themind import body  # noqa: E402

utc = datetime.now(timezone.utc)
offset = (15 - utc.hour + 12) % 24 - 12          # it is about 3 pm there
zone = "UTC%+d" % offset
local = utc + timedelta(hours=offset)
iso = lambda dt: (dt - timedelta(hours=offset)).strftime("%Y-%m-%dT%H:%M:%SZ")

mind = Mind(sys.argv[1], sync=True)
mind.manifest.set_setting("timezone", zone)
mind.observe("hi, I'm Sam", "Hi Sam, nice to meet you.", who="Sam")
mind.set_person("Alice", relation="daughter", of="Sam", age=8)
mind.set_person("Ana", household=True)
for day, minute in ((1, 25), (2, 30), (3, 40), (4, 35)):
    at = (local - timedelta(days=day)).replace(hour=12, minute=minute, second=0, microsecond=0)
    body.experience(mind, "Sam was eating.", kind="saw", where="kitchen", present=["Sam"],
                    at=iso(at), activity={"who": None, "label": "eating"})
start = local.replace(minute=0, second=0, microsecond=0) - timedelta(hours=3, minutes=30)
t = start
while t < local - timedelta(minutes=5):
    body.experience(mind, "Ana was lying down.", kind="saw", where="bedroom", present=["Ana"],
                    at=iso(t), activity={"who": "ana", "label": "lying down"})
    t += timedelta(minutes=30)
print(zone)
