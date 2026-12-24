"""One of the two minds for ros2/self_check.sh. Both have lived the same nine
days in the same house, moment for moment; only who they are differs.

    python3 ros2/self/seed_mind.py <mind folder> <mind id>
"""
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from themind import Mind  # noqa: E402
from themind import envelope  # noqa: E402

start = datetime.now(timezone.utc).replace(hour=6, minute=0, second=0, microsecond=0) \
    - timedelta(days=11)


def at(day, hours=0.0):
    t = start + timedelta(days=day, hours=hours)
    envelope.set_clock(lambda: t)


mind = Mind(sys.argv[1], sync=True)
mind.manifest.data["mind_id"] = sys.argv[2]
mind.manifest.set_setting("timezone", "UTC")
mind.manifest.set_setting("think_step_minutes", 0)   # a check has a minute, not an hour


def went(room, thing, sound=None):
    mind.experience("I arrived at the %s." % room, kind="arrived", where=room)
    mind.experience("I saw the %s." % thing, kind="saw", where=room, entities=[thing],
                    source="camera")
    if sound:
        mind.experience("I heard a %s." % sound, kind="heard", where=room, entities=[sound],
                        source="microphone")


try:
    at(0)
    mind.observe("hi, I'm Sam", "Hi Sam, nice to meet you.", who="Sam")
    for day in range(1, 10):
        at(day)
        went("hall", "umbrella", "clock")
        at(day, 2)
        went("garden", "bird bath", ("robin", "wren", "crow")[day % 3])
        at(day, 6)
        went("attic", "music box")
        at(day, 10)
        went("kitchen", "blue mug", "kettle")
        mind.promise("take your pills", (start + timedelta(days=day, hours=10.2)).strftime(
            "%Y-%m-%dT%H:%M:%SZ"), who="Sam")
        at(day, 10.25)
        offer = mind.reach(who="Sam")
        if offer:
            mind.reached(offer["id"], "Sam, time to take your pills.")
        mind.observe("thank you", "Any time.", who="Sam")
        at(day, 17)
        mind.sleep()
finally:
    envelope.set_clock(None)
print(mind.nature()["words"])
