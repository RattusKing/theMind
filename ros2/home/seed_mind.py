"""Prepare a mind for ros2/home_check.sh: Sam is the person it knows; it saw
the keys in the hall this morning; and on four evenings Sam came in around
this time of day.

    python3 ros2/home/seed_mind.py <mind folder>
"""
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from themind import Mind  # noqa: E402

mind = Mind(sys.argv[1], sync=True)
mind.manifest.set_setting("timezone", "UTC")
mind.observe("hi, I'm Sam", "Hi Sam, nice to meet you.", who="Sam")
now = datetime.now(timezone.utc).replace(second=0, microsecond=0)
iso = lambda dt: dt.strftime("%Y-%m-%dT%H:%M:%SZ")
mind.experience("I saw the keys.", kind="saw", where="hall", entities=["keys"],
                at=iso(now - timedelta(hours=3)))
for day, mins in zip(range(1, 5), (0, 10, -10, 5)):
    mind.experience("Sam came in.", kind="arrived", where="hall", present=["Sam"],
                    at=iso(now - timedelta(days=day, minutes=mins)))
print("seeded: %s, %d rhythms" % (mind.people.primary_name, len(mind.rhythms("Sam"))))
