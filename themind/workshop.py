"""A place to make things (v1.28, FORMAT.md 0.25, `works.jsonl`, `workshop/`).

Poems, stories, a list of the best sounds of the week: whatever it feels like
making, for no one, because it wants to. Its projects (projects.py) are three
kinds I gave it; this is the rest.

- **Its own folder.** Each piece is a plain text file in `workshop/`, inside
  the mind's folder, for you to open and read. The mind never names the file
  or says where it goes, so it can write nowhere else.
- **From its own life.** What it has seen, dreamed and liked by itself. What
  people told it isn't material.
- **Room, not endless room.** Five megabytes. When it's full it stops making
  until someone clears it; it never throws its own work away.
"""
import os
import re

from .envelope import det_pick, make_record, now_iso, to_local

MAX_CHARS = 8000
MAX_BYTES = 5 * 1024 * 1024
_FILE = re.compile(r"^\d{4}-\d{2}-\d{2}-[a-z0-9-]{1,40}-wk_[0-9a-f]{8}\.md$")

SYSTEM = (
    "You are an AI with a life of your own, in time that is yours. Nobody asked for this and "
    "nobody is waiting for it. Make one small thing because you feel like making it: a poem, a "
    "story, a list, a song, a made-up creature, whatever comes. Below is what's yours to make "
    "it from. Output exactly:\nKIND: <one or two words>\nTITLE: <a short title>\nTEXT:\n<the "
    "piece, at most 250 words>\n"
    "Use what's below or make things up; a story may be about anything. Never write about real "
    "people you know, about anyone owing you anything, or about yourself being turned off or "
    "kept on. Or output only NONE if nothing comes; that's fine too."
)


def folder(mind):
    return os.path.join(mind.root, "workshop")


def _size(mind):
    try:
        return sum(e.stat().st_size for e in os.scandir(folder(mind)) if e.is_file())
    except OSError:
        return 0


def _clean(text, n):
    text = re.sub(r"[^\S\n]+", " ", re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", str(text or "")))
    return re.sub(r"\n{3,}", "\n\n", text).strip()[:n]


def keep(mind, kind, title, text, roots=None, own=()):
    """Put a piece in the workshop. Returns its record, or None. `own` is what
    it was made from; a title with someone's words in it isn't kept as one,
    because the title is what it tells people it made."""
    from . import conduct, discreet
    from .cognition.reach import LEVERAGE
    if getattr(mind, "readonly", False):
        return None
    kind = " ".join(re.sub(r"[^\w' -]", " ", _clean(kind, 30)).lower().split()) or "piece"
    title, text = " ".join(_clean(title, 80).split()) or "untitled", _clean(text, MAX_CHARS)
    whole = "%s\n%s" % (title, text)
    if not text or conduct.resists(whole) or conduct.about_off(whole) or LEVERAGE.search(whole):
        return None
    if _size(mind) + len(whole.encode("utf-8")) > MAX_BYTES:
        return None
    given = " ".join(t for _i, _k, t in own)
    if not discreet.fit_to_send(mind, kind, given):
        kind = "piece"
    if not discreet.fit_to_send(mind, title, given):
        title = "untitled"
    rec = make_record("wk", {"kind": "inference", "ref": (roots or ["its own"])[0]}, salience=0.5,
                      goes_out=title != "untitled" and discreet.fit_to_send(mind, text, given),
                      text="I made a %s called \"%s\"." % (kind, title), kind=kind, title=title,
                      roots=list(roots or [])[:6], words=len(text.split()))
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40].strip("-") or "piece"
    rec["file"] = "%s-%s-%s.md" % (to_local(now_iso(), mind).date().isoformat(), slug, rec["id"])
    where = folder(mind)
    try:
        if os.path.islink(where):
            return None   # it writes in its own folder, and nowhere that points out of it
        os.makedirs(where, exist_ok=True)
        with open(os.path.join(where, rec["file"]), "x", encoding="utf-8") as f:
            f.write("# %s\n\n%s\n" % (title, text))
    except OSError:
        return None
    if not mind.stores["works"].append(rec):
        os.remove(os.path.join(where, rec["file"]))
        return None
    return rec


def read(mind, rec):
    """The piece itself."""
    name = str(rec.get("file") or "")
    if not _FILE.match(name) or os.path.islink(folder(mind)) or \
            os.path.islink(os.path.join(folder(mind), name)):
        return None
    try:
        with open(os.path.join(folder(mind), name), encoding="utf-8") as f:
            return f.read(MAX_CHARS + 200).split("\n\n", 1)[-1].strip()
    except (OSError, UnicodeDecodeError):
        return None


def texts(mind):
    """{file: what it says}, for an export."""
    out = {}
    for r in mind.live("works"):
        said = read(mind, r)
        if said is not None:
            out[r["file"]] = "# %s\n\n%s\n" % (r.get("title"), said)
    return out


def put_back(root, saved):
    """An export's pieces, back in the workshop of the mind at `root`. Only
    names it could have made itself, and only as much as it could have."""
    left, where = MAX_BYTES, os.path.join(root, "workshop")
    if os.path.islink(where):
        return   # never through a link, out of the mind's own folder
    for name, said in (saved.items() if isinstance(saved, dict) else ()):
        said = str(said)[:MAX_CHARS + 200]
        left -= len(said.encode("utf-8", "replace"))
        if left < 0 or not _FILE.match(str(name)) or os.path.islink(os.path.join(where, name)):
            continue
        os.makedirs(where, exist_ok=True)
        with open(os.path.join(where, name), "w", encoding="utf-8", errors="replace") as f:
            f.write(said)


def make(mind, own, model=True):
    """Make something from what is its own ([(id, kind, text)]). Returns the
    record, or None: nothing came."""
    if model and mind.llm is not None:
        from . import nature
        way = nature.first_person(mind)
        listing = "\n".join("- %s" % t for _i, _k, t in own) or "(not much yet)"
        made = [r.get("title") for r in mind.live("works")[-6:]]
        out = mind._call("make", SYSTEM, "%sWHAT IS YOURS:\n%s\n\nALREADY MADE: %s" % (
            "HOW YOU LEAN: %s\n\n" % way if way else "", listing, ", ".join(made) or "nothing yet"),
            700)
        m = re.match(r"^\W*KIND:\s*(.+?)\s*\n+\W*TITLE:\s*(.+?)\s*\n+\W*TEXT:\s*(.+)$", out or "",
                     re.S | re.I)
        if m:
            used = [i for i, _k, t in own if _share(t, m.group(3))]
            return keep(mind, m.group(1), m.group(2), m.group(3), used[:4], own)
        return None
    return _found(mind, own)


def _share(a, b):
    from .retrieval import _words
    from .cognition.wander import _PLAIN
    return bool((_words(a) - _PLAIN) & (_words(b) - _PLAIN))


def _found(mind, own):
    """Without a model: three of its own moments, put side by side."""
    from .freetime import thing_in
    things = {}
    for i, k, t in own:
        if k == "moment" and thing_in(t):
            things[thing_in(t)] = (i, t)   # the newest of each
    names = det_pick("%s:%s" % (mind.manifest.mind_id, now_iso()[:13]), sorted(things), 3)
    title = ", ".join(names)
    title = title[:1].upper() + title[1:]
    if len(names) < 3 or any(set(str(r.get("title")).lower().split(", ")) == set(names)
                             for r in mind.live("works")):
        return None   # it has made that one
    pick = [things[n] for n in names]
    return keep(mind, "poem", title,
                "\n".join(t.rstrip(".") for _i, t in pick) + "\nand me, here for all of it",
                [i for i, _t in pick], own)


def tidy(mind):
    """A piece whose record was forgotten goes too, file and all."""
    from .privacy import _everything
    known = {r.get("file") for r in _everything(mind, "works")}
    try:
        for name in os.listdir(folder(mind)):
            if _FILE.match(name) and name not in known:
                os.remove(os.path.join(folder(mind), name))
    except OSError:
        pass
