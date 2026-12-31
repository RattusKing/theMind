"""On-disk stores — JSON Lines for record stores, JSON docs for singletons.

Implements FORMAT.md rules 2 (supersede, never overwrite), 3 (append-mostly,
human-readable) and 5 (corrupt reads degrade, never damage): a malformed line
is skipped whole; a malformed file reads as empty; writes are atomic
(tmp + rename) so a crash leaves prior state intact.
"""
import contextlib
import json
import os
import time

from .envelope import now_iso, valid_record

try:
    import fcntl
except ImportError:       # Windows
    fcntl = None
    try:
        import msvcrt
    except ImportError:
        msvcrt = None


def _hold(f):
    """Take the lock on an open file, or say it's taken (OSError)."""
    if fcntl:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    elif msvcrt:
        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)


@contextlib.contextmanager
def one_at_a_time(root, wait=5.0):
    """Two windows of an app can each run a server of their own on the same
    mind. Whoever holds this has the folder to itself, so neither writes over
    what the other just learned. The lock goes when the file is closed, even
    by a crash. A folder that can't be locked (some network drives), or one
    held longer than `wait`, is used all the same: a conversation is never
    kept waiting on it."""
    f = None
    try:
        os.makedirs(root, exist_ok=True)
        f = open(os.path.join(root, ".lock"), "ab+")
        until = time.monotonic() + wait
        while True:
            try:
                _hold(f)
                break
            except OSError:
                if time.monotonic() >= until:
                    break
                time.sleep(0.01)
    except OSError:
        pass
    try:
        yield
    finally:
        if f is not None:
            with contextlib.suppress(OSError):
                f.close()


def _atomic_write(path, text):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


_failing = {}      # path: (why, when), until that file can be written again


def _wrote(path, e=None):
    if e is None:
        _failing.pop(path, None)
    else:
        _failing[path] = (getattr(e, "strerror", None) or type(e).__name__, time.monotonic())
    return e is None


def trouble(root):
    """Why something under this folder couldn't be written in the last ten
    minutes, or None. A full disk, or a file it may not write to, breaks
    nothing, but whoever looks after it should hear that it isn't remembering
    (the ROS 2 node says so)."""
    root = os.path.join(os.path.abspath(root), "")
    return next((why for path, (why, t) in list(_failing.items())
                 if time.monotonic() - t < 600 and os.path.abspath(path).startswith(root)), None)


def _append_line(path, rec):
    """One more line. A power cut or a full disk can leave half a line at the
    end: this starts on a fresh one, so that costs one record and not two."""
    line = (json.dumps(rec, ensure_ascii=False) + "\n").encode("utf-8")
    with open(path, "ab+") as f:
        if f.seek(0, os.SEEK_END):
            f.seek(-1, os.SEEK_END)
            if f.read(1) != b"\n":
                line = b"\n" + line
        f.write(line)


class Jsonl:
    """One JSONL record store, with its archive twin (FORMAT.md `archive/`)."""

    def __init__(self, path, archive_path=None, validate=True):
        self.path = path
        self.archive_path = archive_path
        self.validate = validate

    def load(self):
        recs = []
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        rec = json.loads(line)
                    except Exception:
                        continue  # skipped whole, never partially applied
                    if self.validate and not valid_record(rec):
                        continue
                    recs.append(rec)
        except FileNotFoundError:
            pass
        except Exception:
            return []
        return recs

    def append(self, rec):
        if self.validate and not valid_record(rec):
            return False
        try:
            _append_line(self.path, rec)
            return _wrote(self.path)
        except Exception as e:
            return _wrote(self.path, e)

    def rewrite(self, records):
        try:
            _atomic_write(
                self.path,
                "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records),
            )
            return _wrote(self.path)
        except Exception as e:
            return _wrote(self.path, e)

    def supersede(self, old_id, successor_id):
        """Move `old_id` to the archive with `superseded_by` set. Nothing true
        is deleted; history is how a mind knows it has changed."""
        recs = self.load()
        keep, gone = [], []
        for r in recs:
            (gone if r.get("id") == old_id else keep).append(r)
        if not gone:
            return False
        for r in gone:
            r["superseded_by"] = successor_id
            r["archived_t"] = now_iso()
            self._archive(r)
        return self.rewrite(keep)

    def retire(self, rec_id, reason):
        """Move a record to the archive that nothing replaced: it ended
        rather than being superseded (a reach-out that expired unsent, or one
        raised in conversation). The tombstone says why; nothing is deleted."""
        recs = self.load()
        keep, gone = [], []
        for r in recs:
            (gone if r.get("id") == rec_id else keep).append(r)
        if not gone:
            return False
        for r in gone:
            r["retired"] = str(reason)[:40]
            r["archived_t"] = now_iso()
            self._archive(r)
        return self.rewrite(keep)

    def _archive(self, rec):
        if not self.archive_path:
            return
        try:
            _append_line(self.archive_path, rec)
            _wrote(self.archive_path)
        except Exception as e:
            _wrote(self.archive_path, e)


class JsonDoc:
    """A single JSON document store (graph, self, felt_sense, growth)."""

    def __init__(self, path):
        self.path = path

    def load(self, default=None):
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default if default is not None else {}

    def save(self, obj):
        try:
            _atomic_write(self.path, json.dumps(obj, ensure_ascii=False, indent=1))
            return _wrote(self.path)
        except Exception as e:
            return _wrote(self.path, e)
