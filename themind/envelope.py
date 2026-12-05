"""Record envelope — ids, timestamps, provenance. See FORMAT.md, "Common record envelope".

Every persisting record carries provenance or it is invalid (FORMAT.md rule 1).
Readers drop invalid records whole; writers refuse to create them.
"""
import hashlib
import os
import re
from datetime import datetime, timezone

VALID_SRC_KINDS = ("exchange", "record", "inference", "default", "imported", "sensed")


_clock = None


def set_clock(fn=None):
    """Where this process's minds read the time. `fn` returns an aware UTC
    datetime; None goes back to the real clock. A simulated robot lives on
    simulated time, which may run faster or slower than the wall, and a mind
    beside it must live on the same time or everything it knows about when
    breaks at once: how long ago, how fresh a reading is, how much an hour
    may add, when a rhythm is due. One clock for the whole process, because
    every timestamp it writes and every age it reads must agree."""
    global _clock
    _clock = fn


def now():
    """The time, by whichever clock this process lives on."""
    if _clock is not None:
        try:
            t = _clock()
            if t is not None:
                return t
        except Exception:
            pass
    return datetime.now(timezone.utc)


def now_iso():
    return now().strftime("%Y-%m-%dT%H:%M:%SZ")


def local_zone(name=None):
    """The household's time zone: an IANA name (the host setting `timezone`),
    else this machine's own. "Remind me at 6" and "Sam comes home around 6"
    mean 6 where the robot is, not 6 in UTC."""
    if name:
        import re
        m = re.match(r"^\s*(?:UTC|GMT)?\s*([+-])\s*(\d{1,2})(?::?(\d{2}))?\s*$", str(name), re.I)
        if m and int(m.group(2)) <= 14 and int(m.group(3) or 0) < 60:
            from datetime import timedelta as _td, timezone as _tz
            sign = 1 if m.group(1) == "+" else -1
            return _tz(sign * _td(hours=int(m.group(2)), minutes=int(m.group(3) or 0)))
        if str(name).strip().upper() in ("UTC", "GMT", "Z"):
            return timezone.utc   # needs no time-zone database
        try:
            from zoneinfo import ZoneInfo
            return ZoneInfo(str(name))
        except Exception:
            pass
    return datetime.now().astimezone().tzinfo


def local_now(mind=None):
    zone = local_zone(mind.manifest.setting("timezone") if mind is not None else None)
    return now().astimezone(zone)


def to_local(t, mind=None):
    """An ISO timestamp as a time on the household's clock, or None."""
    dt = parse_iso(t) if isinstance(t, str) else t
    if dt is None:
        return None
    zone = local_zone(mind.manifest.setting("timezone") if mind is not None else None)
    return dt.astimezone(zone)


def clock_words(dt):
    """6:00 pm, as people say it."""
    h, m = dt.hour, dt.minute
    return "%d:%02d %s" % ((h % 12) or 12, m, "am" if h < 12 else "pm")


def parse_iso(t):
    try:
        return datetime.strptime(t, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except Exception:
        return None


def age_days(t):
    dt = parse_iso(t or "")
    if dt is None:
        return 0.0
    return max(0.0, (now() - dt).total_seconds() / 86400.0)


def ago(t):
    """How long ago, the way a person would say it: "just now", "5 hours
    ago", "3 days ago", "2 weeks ago", "4 months ago". Derived from the
    record's own timestamp at read time, never stored. A memory that says
    "today" means nothing three weeks later unless it also says when it was
    today. Empty if there is no timestamp to read."""
    if parse_iso(t or "") is None:
        return ""
    days = age_days(t)
    hours = days * 24.0
    if hours < 1:
        return "just now"
    if hours < 36:
        n = int(round(hours))
        return "%d hour%s ago" % (n, "" if n == 1 else "s")
    if days < 14:
        n = int(round(days))
        return "%d days ago" % n
    if days < 60:
        n = int(round(days / 7.0))
        return "%d weeks ago" % n
    if days < 730:
        n = int(round(days / 30.4))
        return "%d months ago" % n
    n = int(round(days / 365.25))
    return "%d years ago" % n


def when(rec):
    """ " (3 days ago)": when this was learned, to sit after its text.
    Inherited material gets nothing, because its timestamp is when it
    arrived in this folder, not when it was lived."""
    if ((rec or {}).get("src") or {}).get("kind") == "imported":
        return ""
    a = ago((rec or {}).get("t"))
    return " (%s)" % a if a else ""


def new_id(prefix):
    return "%s_%s" % (prefix, os.urandom(4).hex())


def valid_src(src):
    if not isinstance(src, dict):
        return False
    kind = src.get("kind")
    if kind not in VALID_SRC_KINDS:
        return False
    if kind == "exchange" and not (src.get("quote") or "").strip():
        return False
    if kind in ("record", "inference", "imported") and not src.get("ref"):
        return False  # imported material must always name where it came from
    if kind == "sensed" and not ((src.get("quote") or "").strip() and src.get("ref")):
        return False  # the body's own report, and the sense that made it
    return True


def make_record(prefix, src, salience=0.5, **fields):
    if not valid_src(src):
        raise ValueError("record without valid provenance")
    rec = {
        "id": new_id(prefix),
        "t": now_iso(),
        "src": src,
        "salience": max(0.0, min(1.0, float(salience))),
        "superseded_by": None,
    }
    rec.update(fields)
    return rec


def valid_record(rec):
    return (
        isinstance(rec, dict)
        and bool(rec.get("id"))
        and bool(rec.get("t"))
        and valid_src(rec.get("src"))
    )


def confidence(rec):
    """Epistemic status of a record — DERIVED at read time, never stored.
    Metacognition rides what the envelope already carries: provenance says
    how a thing was known (their words vs. the mind's own inference vs.
    shipped material), and wear says how well it's still held.

      remembered  exchange provenance: their actual words exist
      inferred    the mind's own derivation (inference/record provenance)
      given       cold-start material (src.kind "default")
      inherited   brought in from a life before this folder (src.kind "imported")
      lived       something it went through itself, as its body reported it
                  (src.kind "sensed")
      hazy        worn thin (salience < 0.3), whatever its origin

    `inherited` never decays into looking home-grown. A mind that received an
    identity rather than growing one should be able to say so forever.
    """
    try:
        if float(rec.get("salience", 0.5)) < 0.3:
            return "hazy"
    except Exception:
        pass
    kind = (rec.get("src") or {}).get("kind")
    if kind == "imported":
        return "inherited"
    if kind == "default":
        return "given"
    if kind == "sensed":
        return "lived"
    if kind in ("inference", "record"):
        return "inferred"
    return "remembered"


def det_pick(seed_text, pool, n=1):
    """Deterministic per-mind selection. hashlib, never builtin hash() —
    that one is salted per process, so a restart would hand the same mind
    a different pick."""
    if not pool:
        return []
    seed = int(hashlib.sha1((seed_text or "x").encode("utf-8")).hexdigest()[:8], 16)
    out = []
    items = list(pool)
    for i in range(min(n, len(items))):
        out.append(items.pop((seed + i * 7919) % len(items)))
    return out


def norm_key(text, width=60):
    return "".join(ch for ch in (text or "").lower() if ch.isalnum() or ch == " ").strip()[:width]


# "I" alone; the rest in their ordinary or sentence-start spelling, so that
# "US" or "ME" as abbreviations never pass for the mind speaking.
_FIRST_PERSON = re.compile(r"\bI\b|\b(?:[Mm]e|[Mm]y|[Mm]ine|[Mm]yself|[Ww]e|[Uu]s|[Oo]urs?|[Oo]urselves)\b")


def first_person(text):
    """Is this the mind speaking for itself? Anywhere in the sentence, not only
    at its start: "The job went to someone else, so my promise no longer
    holds" is the mind's own voice; "The job went to someone else" is a
    narrator's. A live model writes the first kind as often as "I ...", and
    the outcome it carries is the most valuable thing the mind will ever
    remember, so the check must be about voice, not word order."""
    return bool(text) and bool(_FIRST_PERSON.search(text))

