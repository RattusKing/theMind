"""A household for ros2/growing_check.sh: yesterday, Sam asked to be
reminded to water the plants and was reminded, and corrected it once; Ben
has been around on two days, and nobody has said who he is.

    python3 ros2/growing/seed_mind.py <mind folder>
"""
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from themind import Mind  # noqa: E402
from themind import envelope  # noqa: E402

now = datetime.now(timezone.utc)
yesterday = (now - timedelta(days=1)).replace(hour=15, minute=0, second=0, microsecond=0)
iso = lambda dt: dt.strftime("%Y-%m-%dT%H:%M:%SZ")

mind = Mind(sys.argv[1], sync=True)
mind.manifest.set_setting("timezone", "UTC")
envelope.set_clock(lambda: yesterday)
try:
    mind.observe("hi, I'm Sam", "Hi Sam, nice to meet you.", who="Sam")
    mind.observe("remind me to water the plants at 4", "I will.", who="Sam")
    envelope.set_clock(lambda: yesterday.replace(hour=16, minute=1))
    due = mind.reach(None, who="Sam")
    mind.reached(due["id"], "Time to water the plants, Sam.")
    mind.observe("No, it's Tuesday, not Monday.", "Oh, sorry, Tuesday.", who="Sam")
finally:
    envelope.set_clock(None)
for days in (2, 3):
    mind.experience("Ben came in.", kind="arrived", where="hall", present=["Ben"],
                    at=iso(now - timedelta(days=days)))
mind.experience("I arrived at the living room.", kind="arrived", where="living room")
print("seeded")
