"""Prepare a mind for ros2/talk_check.sh: it talked with Sam ten hours ago,
the host has let it grow far enough to speak first, and something is on its
mind to bring up when Sam is next in the room.

    python3 ros2/talk/seed_mind.py <mind folder>
"""
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from themind import Mind, envelope  # noqa: E402
from themind.envelope import make_record  # noqa: E402

folder = sys.argv[1]
then = datetime.now(timezone.utc) - timedelta(hours=10)
envelope.set_clock(lambda: then)
mind = Mind(folder, sync=True)
mind.observe("hi, I'm Sam. I start at the bakery tomorrow and I'm nervous",
             "That's big news. You'll do well.", who="Sam")
envelope.set_clock(None)
mind.manifest.set_setting("stage_floor", 2)
expires = (datetime.now(timezone.utc) + timedelta(days=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
mind.stores["reachouts"].append(make_record(
    "ro", {"kind": "inference", "ref": "seed"}, salience=0.7,
    text="I wonder how Sam's first day at the bakery went.", kind="follow_up",
    roots=["seed"], expires=expires))
print("seeded: primary %s, %d waiting to be said" % (mind.people.primary_name,
                                                      len(mind.reaching("Sam"))))
