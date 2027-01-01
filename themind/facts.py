"""The fact memory by itself: no person, no feelings, no model.

For things like "billing stores invoices in Postgres", where the evidence is a
commit or a document and acting on an old answer does damage:

    from themind.facts import Facts

    facts = Facts("./decisions")
    old = facts.add("Billing stores invoices in MySQL.", source="docs/billing.md",
                    quote="Invoices live in MySQL", document=open("docs/billing.md").read())
    facts.add("Billing stores invoices in Postgres.", source="commit 3f2a91c",
              quote="move invoices to Postgres", document=message, replaces=old["id"])
    facts.search("Is billing still on MySQL?")     # answers with Postgres

It keeps the rules the rest of theMind lives by. Nothing is kept without its
evidence. Nothing is edited in place or deleted: what was replaced moves to
`archive/facts.jsonl`, naming what replaced it. And it says what it doesn't
know: whether a quote was checked against its document (`checked`), and which
facts a new one may contradict (`might_replace`). Deciding is up to you.
"""
import math
import os
import re

from .envelope import make_record, new_id, now_iso
from .retrieval import _STOP
from .store import Jsonl, one_at_a_time

ALIKE = 0.6        # the share of its words two facts have in common before one may replace the other

_WORD = re.compile(r"[^\W_]+[+#]*")
_FILLER = _STOP | {"using", "used", "still", "now", "currently", "re", "ll", "ve"}
_STRAIGHT = str.maketrans("\u2018\u2019\u201c\u201d\u2013\u2014", "''\"\"--")


def _words(text):
    """Short names count here (Go, C#, S3), as they don't in conversation."""
    out = set()
    for w in _WORD.findall((text or "").lower()):
        if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
            w = w[:-1]
        if w not in _FILLER and (len(w) > 1 or w in "cr" or w.isdigit()):
            out.add(w)
    return out


def _plain(text):
    return " ".join(str(text).translate(_STRAIGHT).casefold().split())


def _says(document, quote):
    """Is the quote in the document, word for word? Case, line breaks and
    curly quotes don't matter. Half a word doesn't count, nor half a version:
    "Postgres 14" is not what "Postgres 14.2" says."""
    return bool(re.search(r"(?<!\w)(?<!\d[.,])" + re.escape(_plain(quote)) + r"(?![\w+#]|[.,]\d)",
                          _plain(document)))


def _topic(about):
    return sorted({_plain(a) for a in ([about] if isinstance(about, str) else about or []) if _plain(a)})


def _view(r):
    return {"id": r["id"], "text": r.get("text", ""), "source": r["src"].get("ref"),
            "quote": r["src"].get("quote"), "checked": bool(r.get("checked")),
            "about": list(r.get("about") or []), "added": r.get("t"),
            "replaced_by": r.get("superseded_by"), "retired": r.get("retired")}


def _alike(a, b):
    """How much two facts look like two answers to one question, 0 to 1. When
    both say what they're about, that settles it. Otherwise it's their words,
    which also match facts that only look alike."""
    if a.get("about") and b.get("about"):
        return 1.0 if a["about"] == b["about"] else 0.0
    one, two = _words(a.get("text")), _words(b.get("text"))
    both = one & two
    share = len(both) / min(len(one), len(two)) if len(both) > 1 else 0.0
    return share if share >= ALIKE else 0.0


class Facts:
    """One folder of facts. Several programs may use it at the same time."""

    def __init__(self, path):
        self.root = os.path.abspath(path)
        os.makedirs(os.path.join(self.root, "archive"), exist_ok=True)
        self._live = Jsonl(os.path.join(self.root, "facts.jsonl"))
        self._old = Jsonl(os.path.join(self.root, "archive", "facts.jsonl"))

    def _read(self):
        """Every fact there has been, by id, in the order they were added. The
        archive has the last word, and a fact that names what it replaces is
        believed: so a crash halfway never brings an old one back."""
        for store in (self._live, self._old):
            if os.path.exists(store.path):
                open(store.path).close()      # not being allowed to read isn't the same as empty
        every = {r["id"]: r for r in self._old.load()}
        every.update((r["id"], r) for r in self._live.load() if r["id"] not in every)
        for r in list(every.values()):
            for old in r.get("replaces") or []:
                if old in every and not every[old].get("superseded_by"):
                    every[old]["superseded_by"] = r["id"]
        return every

    @staticmethod
    def _now(every):
        return [r for r in every.values() if not r.get("superseded_by") and not r.get("retired")]

    @staticmethod
    def _is_current(every, fact_id):
        r = every.get(fact_id)
        if r is None:
            raise ValueError("there is no fact %r" % (fact_id,))
        if r.get("superseded_by"):
            raise ValueError("%s was already replaced by %s" % (fact_id, r["superseded_by"]))
        if r.get("retired"):
            raise ValueError("%s was already retired: %s" % (fact_id, r["retired"]))
        return r

    def _put_away(self, every, ids, **mark):
        for i in ids:
            if not self._old.append(dict(every[i], archived_t=now_iso(), **mark)):
                raise OSError("couldn't write to %s" % self._old.path)
        if ids and not self._live.rewrite([r for r in self._live.load() if r["id"] not in ids]):
            raise OSError("couldn't write to %s" % self._live.path)

    def add(self, text, source, quote, document=None, replaces=None, about=None):
        """Keep a fact, with where it says so and the words that say it.

        `document`, the text of that source, has the quote checked against it:
        a quote that isn't there is refused. `replaces` is the id of the fact
        this one takes the place of, or several. `about` names the question it
        answers (["billing", "invoice storage"]): optional, and what makes
        `might_replace` exact.

        What comes back is the fact, with `might_replace`: current facts it may
        contradict, likeliest first. If one of them is out of date, say so with
        `replace`; until then both are current."""
        for name, given in (("text", text), ("source", source), ("quote", quote)):
            if not isinstance(given, str) or not _WORD.search(given):
                raise ValueError("a fact needs its %s" % name)
        if document is not None and not _says(document, quote):
            raise ValueError("%s doesn't say %r" % (source, quote))
        olds = list(dict.fromkeys([replaces] if isinstance(replaces, str) else replaces or []))
        with one_at_a_time(self.root):
            every = self._read()
            for old in olds:
                self._is_current(every, old)
            rec = make_record("fact", {"kind": "imported", "ref": source.strip(), "quote": quote.strip()},
                              text=text.strip(), checked=document is not None)
            while rec["id"] in every:
                rec["id"] = new_id("fact")
            if _topic(about):
                rec["about"] = _topic(about)
            if olds:
                rec["replaces"] = olds
            if not self._live.append(rec):
                raise OSError("couldn't write to %s" % self._live.path)
            self._put_away(every, olds, superseded_by=rec["id"])
        rest = [(_alike(rec, r), r) for r in reversed(self._now(every)) if r["id"] not in olds]
        rest = sorted((x for x in rest if x[0]), key=lambda x: -x[0])[:5]
        return dict(_view(rec), might_replace=[_view(r) for _, r in rest])

    def replace(self, old_id, new_id):
        """Say, afterwards, that one current fact takes the place of another."""
        if old_id == new_id:
            raise ValueError("a fact can't replace itself")
        with one_at_a_time(self.root):
            every = self._read()
            self._is_current(every, old_id), self._is_current(every, new_id)
            self._put_away(every, [old_id], superseded_by=new_id)

    def retire(self, fact_id, why):
        """It stopped being true and nothing took its place."""
        if not isinstance(why, str) or not why.strip():
            raise ValueError("say why it was retired")
        with one_at_a_time(self.root):
            every = self._read()
            self._is_current(every, fact_id)
            self._put_away(every, [fact_id], retired=why.strip())

    def current(self, about=None):
        """What holds today, oldest first; or only what answers one question."""
        topic = _topic(about)
        return [_view(r) for r in self._now(self._read()) if not topic or r.get("about") == topic]

    def search(self, question, limit=5):
        """The current facts that best match, by their words, best first. Never
        an old one: a question that names what was replaced ("still on
        MySQL?") finds the old fact, and is answered with what replaced it."""
        every, asked = self._read(), _words(question)
        words = {i: _words(" ".join([r.get("text", "")] + (r.get("about") or []))) for i, r in every.items()}
        rare = {w: math.log(1.0 + len(every) / n) for w, n in
                ((w, sum(w in have for have in words.values())) for w in asked) if n}
        best = {}
        for i, r in every.items():
            today = r
            while today.get("superseded_by") in every:
                today = every[today["superseded_by"]]
            points = sum(rare[w] for w in asked & words[i]) * (1.0 if today is r else 0.9)
            if points and not today.get("retired") and not today.get("superseded_by"):
                best[today["id"]] = max(points, best.get(today["id"], 0.0))
        order = {i: n for n, i in enumerate(every)}
        return [_view(every[i]) for i in sorted(best, key=lambda i: (-best[i], -order[i]))[:limit]]

    def history(self, fact_id):
        """Everything that led to today's version of this fact, oldest first,
        today's last. Any id from along the way will do."""
        every = self._read()
        if fact_id not in every:
            raise ValueError("there is no fact %r" % (fact_id,))
        last = every[fact_id]
        while last.get("superseded_by") in every:
            last = every[last["superseded_by"]]
        before = {}
        for r in every.values():
            before.setdefault(r.get("superseded_by"), []).append(r)
        out, todo = [], [last]
        while todo:
            r = todo.pop()
            out.append(_view(r))
            todo += before.get(r["id"], [])
        return out[::-1]

    def clashes(self):
        """Pairs of current facts that may contradict each other, the older one
        first: what to look through for a replacement nobody marked."""
        now = self._now(self._read())
        return [(_view(a), _view(b)) for n, b in enumerate(now) for a in now[:n] if _alike(a, b)]
