"""A home on a street, for ros2/outside_check.sh: Sam lives there with their
child Leo, and has shown the robot the way to the store.

    python3 ros2/outside/seed_mind.py <folder>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from themind import Mind  # noqa: E402
from themind.household import set_person  # noqa: E402
from street import PATH, earth  # noqa: E402

if __name__ == "__main__":
    m = Mind(sys.argv[1])
    m.manifest.set_setting("timezone", "UTC")
    m.observe("Hello!", "Hi Sam!", who="Sam")
    set_person(m, "Leo", relation="son", of=None, child=True)
    way = [list(earth(*p)) for p in PATH]
    m.allow_outside("store", 3, steps=["go up the lane", "cross Elm Street", "past the school"],
                    hours="always", crossings=["Elm Street"], at=way[-1], radius=8, path=way)
    m.allow_outside("park", 3, hours="always", alone=True, crossings=["Elm Street"], at=way[-1],
                    radius=8, path=way)
    m.keep_private("12 Oak Lane")
