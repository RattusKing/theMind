"""Prepare a mind for ros2/company_check.sh: Sam is the person it knows. Sam
told it, alone, that he lost his job at the bakery; and said, with Ana there,
that he is learning to bake bread.

    python3 ros2/company/seed_mind.py <mind folder>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from themind import Mind  # noqa: E402
from themind.envelope import make_record  # noqa: E402

mind = Mind(sys.argv[1], sync=True)
mind.observe("hi, I'm Sam", "Hi Sam, nice to meet you.", who="Sam")
for text, quote, heard_by in (
        ("They lost the job at the bakery last week.", "I lost my job at the bakery", None),
        ("They are learning to bake bread at the bakery.", "I'm learning to bake bread", ["ana"])):
    rec = make_record("f", {"kind": "exchange", "quote": quote, "ref": None}, salience=0.8,
                      text=text, entities=["bakery"], kind="profile")
    if heard_by:
        rec["heard_by"] = heard_by
    mind.stores["facts"].append(rec)
print("seeded: %s, %d things it knows" % (mind.people.primary_name, len(mind.live("facts"))))
