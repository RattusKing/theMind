"""Prepare a mind for ros2/nav_check.sh: it has been in the kitchen, the
garden and the attic, has grown enough to want things of its own, and wants
three: to go back to the garden, to go up to the attic, and to look at the
kettle.

    python3 ros2/nav/seed_mind.py <mind folder>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from themind import Mind  # noqa: E402
from themind.cognition import intend  # noqa: E402
from themind.envelope import make_record  # noqa: E402

mind = Mind(sys.argv[1], sync=True)
frost = mind.experience("Frost on the garden path.", kind="saw", where="garden")
dust = mind.experience("Dust in the light under the attic window.", kind="saw", where="attic")
kettle = mind.experience("The kettle whistled.", kind="heard", where="kitchen",
                         entities=["kettle"])
mind.manifest.state["stage"] = 1
mind.manifest.save()
for text, kind, target, root in (
        ("I'd like to go back to the garden; the frost was on the path this morning.",
         "go", "garden", frost),
        ("I'd like to go up to the attic again.", "go", "attic", dust),
        ("I want to look at the kettle again.", "look", "kettle", kettle)):
    mind.stores["intentions"].append(make_record(
        "in", {"kind": "inference", "ref": root}, salience=0.5, text=text, kind=kind,
        target=target, roots=[root], expires=intend._expires(kind)))
print("seeded: %d places, %d wants" % (len(mind.places_doc.load()["places"]),
                                       len(mind.intending())))
