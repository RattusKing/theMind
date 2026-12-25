"""A robot that has lived somewhere for a month, for ros2/learning_check.sh.
The garden door is locked in the evening. Nobody ever told it.

    python3 ros2/learning/seed_mind.py <folder>
"""
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from themind import Mind, envelope  # noqa: E402

DAYS = 30
MIDNIGHT = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)


def main(root):
    clock = [MIDNIGHT - timedelta(days=DAYS)]
    envelope.set_clock(lambda: clock[0])
    m = Mind(root)
    m.manifest.set_setting("timezone", "UTC")
    m.manifest.set_setting("intend_from_stage", 0)
    m.goes_by("Pip")
    m.quiet_hours("22:00-07:00")
    m.observe("I'm Sam. My surgery is on Thursday, don't tell anyone", "I won't.", who="Sam")
    for d in range(DAYS):
        for hour, place in ((8, "garden"), (11, "kitchen"), (18, "garden"), (20, "kitchen")):
            clock[0] = MIDNIGHT + timedelta(days=d - DAYS, hours=hour)
            m.experience("I heard the %s." % ("robin" if place == "garden" else "kettle"),
                         kind="heard", where=place, entities=["robin"])
            w = envelope.make_record(
                "in", {"kind": "inference", "ref": "seed"}, salience=0.6, kind="go", target=place,
                target_kind="place", own=True, text="I'd like to go to the %s." % place)
            m.stores["intentions"].append(w)
            m.acted(w["id"], "failed" if place == "garden" and hour == 18 else "done",
                    "the door was locked" if hour == 18 else None)
        clock[0] = MIDNIGHT + timedelta(days=d - DAYS, hours=23)
        m.sleep()
    print([(s["state"], s["text"]) for s in m.growing()["skills"]])


if __name__ == "__main__":
    main(sys.argv[1])
