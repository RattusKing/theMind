"""A household for ros2/house_check.sh: Sam, his wife Alice and their son
Ben. Sam asked it to speak up, and to help him drink more water (it saw him
drinking yesterday). The keys usually live in the hall; today it saw them
in the kitchen. The kettle takes about three minutes, and it's on. Alice
left the stove on well over an hour ago.

    python3 ros2/house/seed_mind.py <mind folder>
"""
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from themind import Mind  # noqa: E402
from themind import envelope  # noqa: E402

now = datetime.now(timezone.utc)
iso = lambda dt: dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def at(dt):
    envelope.set_clock(lambda: dt)


mind = Mind(sys.argv[1], sync=True)
mind.manifest.set_setting("timezone", "UTC")
try:
    at(now - timedelta(days=2))
    mind.observe("hi, I'm Sam", "Hi Sam, nice to meet you.", who="Sam")
    mind.observe("This is my wife Alice.", "Hi Alice!", who="Sam")
    mind.observe("This is my 7 year old son Ben.", "Hi Ben!", who="Sam")
    mind.observe("Speak up, I can't hear you.", "Sorry, is this better?", who="Sam")
    mind.observe("Help me drink more water, please.", "I will.", who="Sam")
    for minutes in (0, 30):   # the kettle, twice: about three minutes each time
        at(now - timedelta(days=2) + timedelta(minutes=minutes))
        mind.thing("kettle", "on", where="kitchen")
        at(now - timedelta(days=2) + timedelta(minutes=minutes + 3))
        mind.thing("kettle", "off")
    at(now - timedelta(days=1))
    mind.activity("Sam", "drinking", where="kitchen")
    at(now - timedelta(minutes=80))
    mind.observe("I left the stove on", "Okay.", who="Alice")
    at(now - timedelta(minutes=1))
    mind.thing("kettle", "on", where="kitchen")
finally:
    envelope.set_clock(None)
for days in (3, 2, 1):
    mind.experience("I saw the keys.", kind="saw", where="hall", entities=["keys"],
                    at=iso(now - timedelta(days=days)))
mind.experience("I saw the keys.", kind="saw", where="kitchen", entities=["keys"],
                at=iso(now - timedelta(minutes=10)))
mind.experience("I arrived at the kitchen.", kind="arrived", where="kitchen")
print("seeded")
