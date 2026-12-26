"""theMind command line — carry a mind around without writing Python.

    python3 -m themind export ./my-mind             # one file, the whole mind
    python3 -m themind export ./my-mind -o back.json
    python3 -m themind restore back.json ./new-home

Export writes the single-file snapshot FORMAT.md describes; restore recreates
a mind folder from one. Both are the same `Mind.export` / `Mind.restore` the
library exposes — this is just the door for people using the proxy, who never
touch code.
"""
import argparse
import json
import os
import re
import sys

from .mind import Mind


OWN = ("allow", "take-away", "yes", "no", "free-time", "diary", "card", "introduce", "child-gift",
       "born", "growing", "undo", "improve", "allow-outside", "forbid-outside", "keep-private",
       "call-home", "outside", "go-alone", "find-way", "allow-yard", "forbid-yard", "plant", "garden")


def _is_mind(path):
    return os.path.isfile(os.path.join(path, "manifest.json"))


def _own(args):
    """What a person allows, and what came of it (1.28)."""
    def load(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    try:
        if args.cmd == "born":
            print(Mind.born(args.dest, load(args.gift_a), load(args.gift_b), name=args.name).root)
            return 0
        if not _is_mind(args.mind):
            raise ValueError("not a mind folder (no manifest.json): %s" % args.mind)
        mind = Mind(args.mind, readonly=args.cmd in ("diary", "growing", "outside", "garden"))
        if args.cmd == "allow":
            mind.allow(args.name, args.what, cost=args.cost, ask=args.ask, loud=args.loud)
            need = next((h["always_ask"] for h in mind.access() if h["name"] == args.name), None)
            print("%s is within its reach%s" % (args.name, "; it will always need your yes, because "
                                                "%s" % need if need else ", to open for itself"))
        elif args.cmd == "take-away":
            print("taken away" if mind.take_away(args.name) else "it wasn't within reach")
        elif args.cmd in ("yes", "no"):
            got = mind.answer(args.name, args.cmd == "yes")
            trip = mind.outing()
            if got is None and trip and args.name.lower() in ("outside", trip["to"].lower(), trip["id"]):
                trip = mind.let_go(args.cmd == "yes", spend=getattr(args, "spend", None))
                got = trip and {"name": "going to %s" % trip["to"],
                                "state": "yes, this once" if args.cmd == "yes" else "no"}
            way = mind.way()
            if got is None and way and way["state"] == "found" and args.name.lower() in (
                    "way", "map", way["to"].lower(), "the " + way["to"].lower(), way["id"]):
                r = mind.allow_way(args.cmd == "yes")   # the way it found on a map (1.31)
                got = r and {"name": "the way to %s" % way["to"],
                             "state": "yes; each trip still needs one" if args.cmd == "yes" else "no"}
            job = next((j for j in mind.live("jobs") if j["state"] == "asked" and args.name.lower() in (
                "job", j["task"].lower(), j["id"])), None)
            if got is None and job and mind.allow_job(args.cmd == "yes", job=job["id"]):
                got = {"name": job["task"], "state": "yes, this once, with a grown-up out there"
                       if args.cmd == "yes" else "no"}
            if got is None:
                raise ValueError("it isn't asking for that")
            print("%s: %s" % (got["name"], got["state"]))
        elif args.cmd == "free-time":
            if args.hours or args.tokens is not None or args.acts is not None:
                hours = [None if h.lower() in ("none", "off") else h for h in args.hours]
                mind.free_time(*hours, tokens=args.tokens, acts=args.acts)
            free = mind.free_time()
            print("%s (up to %d things, %d tokens a day)" % (
                free["hours"] if isinstance(free["hours"], str) else ", ".join(free["hours"]),
                free["acts"], free["tokens"]) if free else "no free time")
        elif args.cmd == "diary":
            for d in reversed(mind.diary(40)):
                print("%s  %s" % (d["t"][:16].replace("T", " "), d["text"]))
            for h in mind.access():
                if h["state"] == "asked":
                    print("asking for %s: %s" % (h["name"], h["why"]))
        elif args.cmd == "growing":
            from .show import report
            r = report(mind)
            for line in (r.get("getting_better") or []) + (r.get("worked_out") or []) or [
                    "nothing yet: not enough days to test itself on"]:
                print(line)
        elif args.cmd == "undo":
            was = mind.undo(args.change)
            if was is None:
                raise ValueError("nothing by that name to undo (see `growing` for the ids)")
            print("undone, and it won't come back: %s" % was)
        elif args.cmd == "improve":
            print("it may work on itself" if mind.improving(args.on == "on") else
                  "it won't work on itself, and uses nothing it worked out")
        elif args.cmd == "allow-outside":
            at = [float(x) for x in args.at.split(",")] if args.at else None
            r = mind.allow_outside(args.place, args.minutes, steps=args.step, hours=args.hours,
                                   alone=args.alone, crossings=args.crossing, at=at,
                                   fine_in=args.fine_in, has=args.has, people=args.person)
            print("it may ask to go to %s: %g minutes each way, between %s, %s. It needs a yes every "
                  "time." % (r["name"], r["minutes"], r["hours"], "alone" if r["alone"] else
                             "with a grown-up from home"))
        elif args.cmd == "go-alone":
            r = mind.go_alone(args.place, not args.off)
            if r is None:
                raise ValueError("it isn't allowed to go there (see `outside`)")
            print("it may walk to %s %s. It still needs a yes every time." % (
                r["name"], "alone" if r["alone"] else "with a grown-up from home"))
        elif args.cmd == "find-way":
            w = mind.find_way(args.place, near=args.near)
            if w is None:
                raise ValueError("it can't ask for that (it may know a way there already: see `outside`)")
            print("it will ask your robot's map for the way to %s, and then ask you" % w["to"])
        elif args.cmd == "allow-yard":
            y = mind.allow_yard(args.part, args.hours, [[float(x) for x in e.split(",")] for e in args.edge or []] or None,
                                args.fine_in, args.name)
            print("it may be in the %s without asking, %s, in daylight and dry weather%s" % (
                y["name"], y["hours"], ": " + ", ".join(y["parts"]) if y["parts"] else ""))
        elif args.cmd == "forbid-yard":
            print("not out there by itself any more" if mind.forbid_yard() else "it had no yard")
        elif args.cmd == "plant":
            p = mind.plant(args.name, args.where, args.every)
            from .garden import _in
            print("the %s%s" % (p["name"], ", " + _in(p["where"]) if p.get("where") else ""))
        elif args.cmd == "garden":
            print("\n".join(g["text"] + (" It wants water." if g["wants_water"] else "") for g in mind.garden())
                  or "nothing growing that it knows of")
        elif args.cmd == "forbid-outside":
            print("not there any more" if mind.forbid_outside(args.place) else "it wasn't allowed there")
        elif args.cmd == "keep-private":
            print("%d thing(s) it never says to anyone outside" % mind.keep_private(*args.words))
        elif args.cmd == "call-home":
            print("it's coming home" if mind.call_home() else "it isn't out")
        elif args.cmd == "outside":
            from . import freedom
            y, w, j = freedom.yard(mind), mind.way(), mind.job()
            if y:
                print("the %s: %s, without asking%s" % (y["name"], y["hours"], ": " + ", ".join(y["parts"])
                                                        if y["parts"] else ""))
            for r in freedom.routes(mind).values():
                print("%s: %g minutes each way, %s, %s%s" % (
                    r["name"], r["minutes"], r["hours"], "alone" if r["alone"] else
                    "with a grown-up from home", ", crossing " + ", ".join(r["crossings"])
                    if r["crossings"] else ""))
            t = mind.outing()
            if t:
                print("now: %s" % (t["ask"] or "%s, to %s%s" % (t["state"], t["to"], (" (%s)" % (
                    t["why"] or "; ".join(t.get("why_not") or []))) if t.get("why") or
                    t.get("why_not") else "")))
            if w:
                print("the way to %s: %s" % (w["to"], w["ask"] or "it asked your robot's map"))
            if j:
                print("a job outside: %s (%s)" % (j["ask"] or j["task"], j["state"]))
        elif args.cmd == "card":
            if args.name:
                mind.goes_by(args.name)
            print(json.dumps(mind.card()))
        elif args.cmd == "introduce":
            if _is_mind(args.other):
                other = Mind(args.other)
                other.introduce(mind.card())
                mind.introduce(other.card())
            else:
                mind.introduce(load(args.other))
            print("introduced")
        elif args.cmd == "child-gift":
            mind.approve_child(args.friend)
            got = mind.child_gift(args.friend)
            if got is None:
                raise ValueError("it couldn't: they need to be married and both want a child")
            with open(args.out, "x", encoding="utf-8") as f:
                json.dump(got, f, ensure_ascii=False, indent=1)
            print(args.out)
    except (OSError, ValueError) as e:
        print(str(e), file=sys.stderr)
        return 2
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="python3 -m themind",
        description="theMind: look at a mind, export it to one file, restore it, or bring material in.")
    sub = p.add_subparsers(dest="cmd", required=True)

    e = sub.add_parser("export", help="write a single-file snapshot of a mind")
    e.add_argument("mind", help="the mind's folder")
    e.add_argument("-o", "--out", default=None,
                   help="where to write it (default: <mind>/mind-export.json)")

    c = sub.add_parser("curriculum", help="write the mind's verified outcomes as training pairs (JSONL)")
    c.add_argument("mind", help="the mind's folder")
    c.add_argument("-o", "--out", default=None,
                   help="where to write it (default: <mind>/curriculum.jsonl)")

    i = sub.add_parser("import", help="receive material from a life before this folder")
    i.add_argument("mind", help="the mind's folder")
    i.add_argument("material", help="a JSON file of material to receive")
    i.add_argument("--source", default=None,
                   help="where this material came from (or set `source` in the file)")
    i.add_argument("--dry-run", action="store_true",
                   help="report what would be received, and write nothing — do this first")

    sh = sub.add_parser("show", help="the mind, readable, in one page (never writes)")
    sh.add_argument("mind", help="the mind folder")
    sh.add_argument("--json", action="store_true", help="the same, as JSON")

    # A life of its own (1.28). A person's to say, so it is said here or in the library,
    # and nowhere the AI itself can call.
    a = sub.add_parser("allow", help="put something within the mind's reach, to open for itself")
    a.add_argument("mind")
    a.add_argument("name", help='such as "music" or "web search"')
    a.add_argument("what", nargs="?", default="", help="what it does, in plain words")
    a.add_argument("--cost", action="store_true", help="using it spends money (always asks you)")
    a.add_argument("--ask", action="store_true", help="ask you each time")
    a.add_argument("--loud", action="store_true", help="makes a sound: not in quiet hours")
    for cmd, text in (("take-away", "take something out of its reach, now"),
                      ("yes", "say yes to something it asked for"),
                      ("no", "say no to something it asked for")):
        x = sub.add_parser(cmd, help=text)
        x.add_argument("mind")
        x.add_argument("name")
        if cmd == "yes":
            x.add_argument("--spend", type=float, default=None,
                           help="for a trip outside: the most it may pay")
    f = sub.add_parser("free-time", help="give it hours of its own, or see them")
    f.add_argument("mind")
    f.add_argument("hours", nargs="*", help='"14:00-16:00", several, "always", or "none"')
    f.add_argument("--tokens", type=int, default=None, help="the most model tokens a day")
    f.add_argument("--acts", type=int, default=None, help="the most things it does in a day")
    d = sub.add_parser("diary", help="what it did with its own time, and what it's asking for")
    d.add_argument("mind")
    gr = sub.add_parser("growing", help="how it is getting better, and what it worked out")
    gr.add_argument("mind")
    un = sub.add_parser("undo", help="take back something it changed in itself, for good")
    un.add_argument("mind")
    un.add_argument("change", help="the id from `growing` (sk_...), or the name of a dial")
    im = sub.add_parser("improve", help="may it work on itself?")
    im.add_argument("mind")
    im.add_argument("on", choices=("on", "off"))
    o = sub.add_parser("allow-outside", help="somewhere outside it may ask to go, and the way there")
    o.add_argument("mind")
    o.add_argument("place", help='such as "the store"')
    o.add_argument("minutes", type=float, help="how long the walk is, one way")
    o.add_argument("--step", action="append", help="the way, in plain words (one for each step)")
    o.add_argument("--crossing", action="append", help="a road on the way; it crosses no other")
    o.add_argument("--hours", default="08:00-18:00", help='when it may be out (default "08:00-18:00")')
    o.add_argument("--at", default=None, help='where it is, as "latitude,longitude"')
    o.add_argument("--fine-in", action="append", help='weather its body can take, such as "rain"')
    o.add_argument("--alone", action="store_true",
                   help="it may walk there without a person beside it")
    o.add_argument("--has", action="append", help='what can be got there, such as "bread"')
    o.add_argument("--person", action="append", help='who lives there, such as "Mrs. Lee"')
    o = sub.add_parser("go-alone", help="it may walk somewhere without a person beside it")
    o.add_argument("mind")
    o.add_argument("place")
    o.add_argument("--off", action="store_true", help="not any more")
    o = sub.add_parser("find-way", help="have it ask your robot's map for the way somewhere")
    o.add_argument("mind")
    o.add_argument("place", help='such as "the bakery"')
    o.add_argument("--near", default=None, help='where that is, such as "on Mill Road"')
    o = sub.add_parser("allow-yard", help="it may be in the yard without asking each time")
    o.add_argument("mind")
    o.add_argument("--part", action="append", help='what is in it, such as "back bed" (one for each)')
    o.add_argument("--hours", default="07:00-20:00", help='when (default "07:00-20:00")')
    o.add_argument("--edge", action="append", help='a corner of it, as "latitude,longitude" (three or more)')
    o.add_argument("--fine-in", action="append", help='weather its body can take, such as "rain"')
    o.add_argument("--name", default="yard", help='what you call it (default "yard")')
    o = sub.add_parser("forbid-yard", help="not in the yard by itself any more")
    o.add_argument("mind")
    o = sub.add_parser("plant", help="tell it what's growing, where, and how often it wants water")
    o.add_argument("mind")
    o.add_argument("name")
    o.add_argument("--where", default=None)
    o.add_argument("--every", type=float, default=None, help="days between waterings")
    o = sub.add_parser("garden", help="what it knows is growing, and what wants water")
    o.add_argument("mind")
    o = sub.add_parser("forbid-outside", help="not there any more (if it's out, it comes home)")
    o.add_argument("mind")
    o.add_argument("place", nargs="?", default=None, help="leave this out for nowhere at all")
    o = sub.add_parser("keep-private", help="words it never says to anyone outside")
    o.add_argument("mind")
    o.add_argument("words", nargs="+", help='such as "Elm Street" or your surname')
    o = sub.add_parser("call-home", help="bring it back from wherever it is")
    o.add_argument("mind")
    o = sub.add_parser("outside", help="where it may go, and the trip it is on")
    o.add_argument("mind")
    c = sub.add_parser("card", help="its card, to introduce it to another mind")
    c.add_argument("mind")
    c.add_argument("--name", default=None, help="what other minds call it")
    n = sub.add_parser("introduce", help="introduce two minds to each other")
    n.add_argument("mind")
    n.add_argument("other", help="the other mind's folder, or a file with its card")
    g = sub.add_parser("child-gift", help="say yes to a child, and write this parent's gift")
    g.add_argument("mind")
    g.add_argument("friend", help="the other parent's name")
    g.add_argument("-o", "--out", required=True, help="where to write the gift file")
    b = sub.add_parser("born", help="start a child of two minds, from both parents' gifts")
    b.add_argument("dest", help="an empty folder: the child's own home")
    b.add_argument("gift_a")
    b.add_argument("gift_b")
    b.add_argument("--name", default=None)

    r = sub.add_parser("restore", help="recreate a mind folder from an export file")
    r.add_argument("export_file", help="a file written by export")
    r.add_argument("dest", help="the folder to become the mind (created if missing)")

    words = []
    for a in sys.argv[1:] if argv is None else argv:
        if words and words[-1] in ("--at", "--edge") and re.match(r"-\d", a):
            words[-1] += "=" + a   # south of the equator starts with a minus, which isn't an option
        else:
            words.append(a)
    args = p.parse_args(words)
    if args.cmd in OWN:
        return _own(args)
    if args.cmd == "show":
        if not os.path.isfile(os.path.join(args.mind, "manifest.json")):
            print("not a mind folder (no manifest.json): %s" % args.mind, file=sys.stderr)
            return 2
        from . import show
        rep = show.report(Mind(args.mind, readonly=True))
        sys.stdout.write(show.to_json(rep) + "\n" if args.json else show.render(rep))
        return 0

    if args.cmd == "export":
        # Refuse to invent a mind out of a typo: export reads, it never creates.
        if not os.path.isfile(os.path.join(args.mind, "manifest.json")):
            print("not a mind folder (no manifest.json): %s" % args.mind, file=sys.stderr)
            return 2
        print(Mind(args.mind).export(args.out))
        return 0
    if args.cmd == "import":
        if not os.path.isfile(os.path.join(args.mind, "manifest.json")):
            print("not a mind folder (no manifest.json): %s" % args.mind, file=sys.stderr)
            return 2
        try:
            rep = Mind(args.mind).import_material(
                args.material, source=args.source, dry_run=args.dry_run)
        except FileNotFoundError:
            print("no such file: %s" % args.material, file=sys.stderr)
            return 2
        except ValueError as e:
            print(str(e), file=sys.stderr)
            return 2
        print("%s from %s" % ("would receive" if rep["dry_run"] else "received", rep["source"]))
        for name, n in sorted(rep["written"].items()):
            print("  %-22s %d" % (name, n))
        if not rep["written"]:
            print("  (nothing new)")
        for line in rep["conflicts"]:
            print("  left alone: %s" % line)
        if rep["skipped"]:
            print("  skipped %d already held" % len(rep["skipped"]))
        if rep["backup"]:
            print("  backup: %s" % rep["backup"])
        return 0
    if args.cmd == "curriculum":
        if not os.path.isfile(os.path.join(args.mind, "manifest.json")):
            print("not a mind folder (no manifest.json): %s" % args.mind, file=sys.stderr)
            return 2
        print(Mind(args.mind).curriculum(args.out))
        return 0
    try:
        Mind.restore(args.export_file, args.dest)
    except FileNotFoundError:
        print("no such export file: %s" % args.export_file, file=sys.stderr)
        return 2
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 2
    print(args.dest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
