"""A mind that knows Sam, for ros2/android_check.sh.

    python3 ros2/android/seed_mind.py <mind folder>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from themind import Mind  # noqa: E402

mind = Mind(sys.argv[1], sync=True)
mind.observe("hi, I'm Sam", "Hi Sam, nice to meet you.", who="Sam")
print("seeded: %s" % mind.people.primary_name)
