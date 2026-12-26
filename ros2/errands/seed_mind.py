"""A home with a yard, for ros2/errands_check.sh: Sam lives there with their
child Leo. Nobody has shown the robot the way to the bakery.

    python3 ros2/errands/seed_mind.py <folder>
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(os.path.dirname(HERE)), HERE]
from themind import Mind  # noqa: E402
from themind.household import set_person  # noqa: E402
from day import EDGE, LEE, earth  # noqa: E402

if __name__ == "__main__":
    m = Mind(sys.argv[1])
    m.manifest.set_setting("timezone", "UTC")
    m.observe("Hello!", "Hi Sam!", who="Sam")
    set_person(m, "Leo", relation="son", of=None, child=True)
    m.allow_yard(parts=["patio", "back bed", "front lawn"], hours="always", edge=[list(earth(*p)) for p in EDGE])
    m.allow_outside("Mrs. Lee's", 1, hours="always", alone=True, crossings=[], people=["Mrs. Lee"],
                    path=[list(earth(*p)) for p in LEE], at=list(earth(*LEE[-1])), radius=8)
    m.observe("Here's how to rake the leaves: first rake them into a pile, then put them in the bag, "
              "then take the bag to the shed.", "Got it.", who="Sam")
