"""A mind for ros2/wonder_check.sh that has lived five mornings in one house:
the keys in the hall, then Sam and the blue mug in the kitchen. It has slept
since, and dreamed.

    python3 ros2/wonder/seed_mind.py <mind folder>
"""
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from themind import Mind  # noqa: E402
from themind import envelope  # noqa: E402

now = datetime.now(timezone.utc)


def at(dt):
    envelope.set_clock(lambda: dt)


mind = Mind(sys.argv[1], sync=True)
mind.manifest.set_setting("timezone", "UTC")


def went(room):
    mind.experience("I arrived at the %s." % room, kind="arrived", where=room)


def saw(thing, room, present=None):
    mind.experience("I saw the %s." % thing, kind="saw", where=room, entities=[thing],
                    present=present, source="camera")


try:
    at(now - timedelta(days=6))
    mind.observe("hi, I'm Sam", "Hi Sam, nice to meet you.", who="Sam")
    for days in (5, 4, 3, 2, 1):
        morning = now - timedelta(days=days)
        at(morning)
        went("hall")
        saw("keys", "hall")
        at(morning + timedelta(minutes=5))
        went("kitchen")
        mind.experience("Sam came in.", kind="arrived", where="kitchen", present=["Sam"])
        saw("blue mug", "kitchen", ["Sam"])
        at(morning + timedelta(minutes=30))
        went("garden")
        mind.experience(("A robin landed by the bench.", "The wind rattled the gate.",
                         "I found a smooth green stone.", "The gate creaked in the wind.",
                         "A robin sang on the gate.")[days - 1], kind="heard", where="garden")
    night = now.replace(hour=2, minute=0, second=0, microsecond=0)
    if now < night + timedelta(hours=1):
        night -= timedelta(days=1)
    at(night)
    mind.quiet_hours("22:00-07:00")
    mind.wander()
    mind.quiet_hours(None)   # whatever hour this check runs at, the house is awake
    dreams = [d["text"] for d in mind.dreams(who="Sam") if d["kind"] == "dream"]
finally:
    envelope.set_clock(None)
assert dreams, "it should have dreamed"
print("seeded; it dreamed: %s" % dreams[0])
