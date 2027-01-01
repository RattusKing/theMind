# theMind — on-disk format

**Version 0.30 — a hundred feelings: five more families in `heart.json` (`sad`,
`fond`, `interested`, `calm`, `averse`) and two more moods (`sad`, `fond`);
`lost` in `garden.json` (a plant that died) and the setting `pets_lost` (a pet
who did). Minor, additive.
0.29 added its own way of feeling things: `heart.json` (how hard a feeling
lands and how long it stays, as drawn and as its days have shaped it);
`stirred_t` on an apprehension (when it was last brought up); `heart` in a
child's `lineage` and in a gift; the setting `heart`, `heart_from` in the
manifest's state, and four more moods. Minor, additive.
0.28 added out in the world: `maps.jsonl` (ways it asked a map for),
`jobs.jsonl` (work outside, a step at a time) and `garden.json` (what is
planted, and when it last had water); `outside.yard` in `freedom.json`, and on
a route there `has`, `people`, `step_at`, `roads`, `roads_open` and `source`;
`for`, `bring`, `gave`, `gave_to`, `met`, `led`, `crossed`, `noticed`, `ahead`,
`along`, `kind` and the state `over` on a trip. Minor, additive.
0.27 added going out: `outings.jsonl` (each trip outside: asked for,
taken, and how it went); `outside` in `freedom.json` (where it may ask to go,
and the words it never says out there), and `by` and `spend` on a yes;
`outside` in `body.json` (the weather and the light, as last told) and on a
place beyond the home. Minor, additive.
0.26 added getting better by itself: `exams.jsonl` (how it did on
questions made from its own days), `skills.jsonl` (what it worked out, and
whether that held), `attempts.jsonl` (which kinds of change helped),
`guesses.jsonl` (what it thought it would do, and what it did) and
`growing.json` (what it is getting better at now); `improve` and `undone` in
`freedom.json`; `way` and `way_t` on an intention and `way` on an effect that
went about something its own way; the diary act `practiced`, and `learned` and
`let go`; `last_night`, `learnable`, `last_learn` and `last_foretell` in the
manifest's state; and the ledger purposes `learn` and `self_guess`. Minor,
additive.
0.25 added a life of its own: `freedom.json` beside the manifest (what
its person allows: hours, reach, yeses, the minds it was introduced to),
`access.jsonl` (what it opened for itself, or asked for), `diary.jsonl` (what
it did with its own time), `works.jsonl` and the `workshop/` folder (what it
made), `friends.jsonl` and `letters.jsonl` (other minds it knows, and what
they wrote) and `tales.jsonl` (what a child was told by its parents);
`lineage` in the manifest; `last_free` in its state; the host setting
`bonds`; the ledger purposes `free`, `make` and `letter`; and `workshop` in an
export. Minor, additive.
0.24 added a self of its own: `nature.json` (how this mind leans, drawn
once from its own id and shaped by its life), `values.jsonl` (what matters to
it, noticed from what it keeps doing), `hindsight.jsonl` (what it could have
done differently, imagined and marked so, and what it is glad of),
`tastes.jsonl` (what it has come to like), `projects.jsonl` (small things it
is working on for itself), `mirrors.jsonl` (what people have said it is like)
and `thoughts.jsonl` (questions it is thinking through); `project` on an
intention that came of one, and the reach-out kind `thought`; the host
settings `nature`, `values`, `hindsight`, `tastes`, `projects`, `mirrors`,
`think` and `think_step_minutes`; and `nature_from`, `values_through`,
`deeds`, `thinking_on`, `last_think` and `last_wonder` in the manifest's
state. Minor,
additive.
0.23 added one mind, awake: `now.json` (which few things hold its
attention), `imaginings.jsonl` (what it pictured before it looked, and what
was different), `effects.jsonl` (what came of what it did) and `dreams.jsonl`
(where its mind wandered; imagined, and marked so); `wandered` on an
observation that came of it; `who` and `heard_by` on a reflection that settles
a prediction; the mood label `surprised`; the host setting `wander`; and
`last_wander` and `wander_checked` in the manifest's state. Minor, additive.
0.22 added knowing the house: `procedures.jsonl` (how things are
done here, in the household's own words), `home.json` (what is on, open or
running, how long things usually take, and what has been said about it),
`goals.jsonl` (long-running goals it helps with) and `messages.jsonl`
(things to pass on, from whom, to whom); a `like` kind in `lessons.jsonl`
(how someone likes to be talked to), and `loud` as a voice volume;
`goal_nudged` in the manifest's state. Minor, additive.
0.21 added growing: `lessons.jsonl` (what it learned from doing,
from being corrected, and what someone asked it not to do) and `days.jsonl`
(each day slept on: sorted, and reviewed); `asked_t` in `people.json`, and
`asked`, `asked_ids`, `pending_q`, `slept_t` and `sleep_checked` in the
manifest's state, for curiosity and sleep. Being told it might be turned off, it may say it would rather
stay; it still may never ask, argue or act on it (see **Conduct**). Minor,
additive.
0.20 added days and nights: a commitment may carry `repeat` (it
comes round again: every day, weekdays, every Sunday, at a time) and
`missed_t`, and may be retired `cancelled`; an experience may carry `flag`
(a child asked for something that isn't safe) and an `activity` may name a
`pet`; the host settings `quiet_hours` (the household's night) and `pets`
(the family's animals); and the mood label `asleep`. Who may ask for what
is set out under **A household**.
0.19 added a household: an experience may carry `activity` (what
someone was doing, from the body's activity recognizer); `people.json`
entries gain `relation`, `age`, `child`, `guardians`, `household` and
`noticed`; an intention may be `urgent` (something wrong: a fall, a call for
help, an alarm), with `what` and `where`; and the host settings `abilities`
(what its body can and can't do) and `emergency_contact`.
0.18 added an android: `affect` on an experience (how someone looked or
sounded), `cared_t` in `people.json`, and the stop timestamps (`hush_t`,
`hush_until`, `unhush_t`), with what it never does set out under
**Conduct**. 0.17 added a home: `commitments.jsonl` (what it was asked to do or remind
them of, and when), the `kept` self-memory kind, `commitment` on an
intention, the `private_places` and `timezone` host settings, and the
off-the-record timestamps; "forget that" is the one place a record is truly
deleted, because the person asked. 0.16 made wants able to be about people (`target_kind` on an intention), let
a reach-out and a want be refused only for debt, and turned
`voice_inner_life` on by default. 0.15 added `heard_by` (who else was in the room to hear what a
person said), so a body speaking out loud in a shared room keeps what was
said one-on-one out of what it says in company. History: 0.14 added `intentions.jsonl` (what it would like to do with its body,
offered to whatever drives it), the `last_intend` timer and the `intend` and
`intend_from_stage` host settings; 0.13 added a body: `experiences.jsonl` (what it lived through, as its body
reported it), `places.json` (where it has been, and where it is), `body.json`
(its body's latest readings), the `sensed` provenance kind, the `lived`
observation flag, `seen_t` in `people.json` and the `last_lived` timer; 0.12 added `reachouts.jsonl` (what the mind
would bring up first, before they write), the `grew` reflection kind and the
manifest's `stage` (how far it has grown with them, earned and kept), the
`opened` self-memory kind, `reached_t` in `people.json`, the `retired` archive
tombstone, and five host settings; 0.11 added the `imported` provenance kind,
`needs.jsonl` and host `settings`; 0.10 added `interests.jsonl` and
`observations.jsonl`; 0.9 added `apprehensions.jsonl` and `story.json`'s `hopes`
alongside derived needs; 0.8 added
`practice.jsonl` and `tuning.json`; 0.7 added `people.json` and `who`; 0.6 added `story.json`;
0.5 added `person_model.jsonl`; 0.4 added `expectations.jsonl`; 0.3 added
`inner_state.json` and divergence tensions; 0.2 added `own_desires.jsonl`.
Older readers ignore unknown stores and fields; older minds open unchanged.**

This document describes what a mind *is, at rest*: the directory a running mind
reads and writes, and the single-file export it can be carried away in. It is
published first, on its own, so the format can be challenged while it is still
cheap to change. If you are building a comparable substrate, read this
adversarially and say where it is wrong.

## Principles

The format is downstream of five rules. Every store below obeys all of them.

1. **Provenance or it doesn't persist.** Every record that claims something about
   the world carries the evidence it came from — a quote, a source turn, a prior
   record id. A record with no real source is invalid and readers must drop it.
   (Origin of the rule: illustrative examples in prompts kept becoming "facts."
   The fix is structural, not behavioral.)
2. **Supersede, never overwrite.** Nothing is edited in place and nothing true is
   deleted. A record is replaced by writing a successor that names it; the
   predecessor moves to the archive. History is how a mind knows it has changed —
   the selfhood store exists *because* "where I used to stand" is load-bearing.
   The one exception (0.17) is the person's own: when they ask it to forget,
   it forgets for real (see **Privacy** below).
3. **Append-mostly, human-readable.** Stores are JSON or JSON Lines. A person can
   open any file in a text editor and read their companion's mind. This is a
   feature, not a compromise: trust in a system like this comes from
   inspectability.
4. **Read order is identity.** Where sequence matters (letters to self,
   reflections, selfhood history), records are ordered by a stored logical
   timestamp, never by filename or file-system mtime. Two independent builders
   have now hit identity bugs from sorting artifacts; the format bakes the
   ordering in so implementations can't get it wrong.
5. **Corrupt reads degrade, never damage.** A malformed record is skipped whole,
   never partially applied; a malformed file yields an empty store, never a
   crash. Writers must leave prior state intact on any failure. The chat path of
   the host application must never see an error from this layer.

## Directory layout

One directory is one mind. Its name is the mind's root; nothing outside it is
ever touched.

```
mind/
  manifest.json          identity of this mind-instance + format version
  ledger.jsonl           every model call the mind made, with token counts
  freedom.json           what its person allows; the mind reads it and never writes it
  workshop/              what it made, one Markdown file each
  stores/
    facts.jsonl          grounded facts about the person
    graph.json           the entity graph (nodes, edges, weights)
    self.json            selfhood: position, particulars, history
    felt_sense.json      the portrait of the person, with revision history
    self_memory.jsonl    durable things the mind's own voice said
    beliefs.jsonl        forming and held beliefs, weighted
    tensions.jsonl       kept contradictions (deliberately unresolved)
    aches.jsonl          held threads carried between sessions
    desires.jsonl        wants and anticipations, with decay
    person_model.jsonl   what THEY believe / feel / don't know — theirs, not the truth
    own_desires.jsonl    the mind's OWN wants — rooted, staged, with a lifecycle
    expectations.jsonl   rooted predictions; surprise persists loud, confirmation fades
    reflections.jsonl    periodic distillations of lived time
    growth.json          curiosities and shaped traits from this person
    inner_state.json     how the mind itself is lately, with revision history
    story.json           the autobiographical self: a living chapter + closed chapters
    people.json          who the mind talks with: the primary, and everyone else
    apprehensions.jsonl  what the mind is afraid of — rooted, private, never aimed at anyone
    interests.jsonl      what it is into, with how long and how often it has come back
    observations.jsonl   what it has noticed itself — not about them, not about it
    needs.jsonl          needs it proposed for itself, earned by recurrence
    reachouts.jsonl      what it would bring up first — rooted, with a moment that passes
    experiences.jsonl    what it lived through, in its body's own report — where, with whom
    places.json          every place it has been, how often, and where it is now
    body.json            its body's latest readings, and the level each was last at
    intentions.jsonl     what it would like to do with its body — rooted, offered, never forced
    commitments.jsonl    what it was asked to do or remind them of, and when
    lessons.jsonl        what it learned: from doing, from being corrected, what not to do
    days.jsonl           each day slept on: what mattered, how it went, what to do better
    procedures.jsonl     how things are done here: steps, in the household's words
    home.json            what is on, open or running, and how long things usually take
    goals.jsonl          long-running goals it helps someone with, and how they're going
    messages.jsonl       things someone asked it to pass on, until they are passed on
    now.json             which few things hold its attention right now (ids, never words)
    imaginings.jsonl     what it pictured before it looked, and what was different
    effects.jsonl        what came of what it did, and whether that was likely it
    dreams.jsonl         where its mind wandered: imagined, never a memory
    nature.json          how it leans: as born, and as its days have shaped it
    heart.json           how it feels things: how hard each feeling lands, and how long it stays
    values.jsonl         what matters to it, noticed from what it keeps doing
    hindsight.jsonl      what it could have done differently, and what it is glad of
    tastes.jsonl         what it has come to like, and what it could do without
    projects.jsonl       small things it is working on, for itself
    mirrors.jsonl        what people have said it is like, weighed against its own record
    thoughts.jsonl       questions it is thinking through, step by step
    access.jsonl         what it opened for itself and why, and what it asked for
    diary.jsonl          what it did with time of its own
    works.jsonl          what it made, and the file it is in
    friends.jsonl        other minds it knows, and what they are to each other
    letters.jsonl        what they wrote to each other
    tales.jsonl          what its parents told it, if it has any
    outings.jsonl        each trip outside: asked for, taken, and how it went
    maps.jsonl           ways it asked a map for, and what a grown-up said to them
    jobs.jsonl           work outside: asked for, half done, finished
    garden.json          what is planted where, and when it last had water
    practice.jsonl       how the mind has learned to think, and what it is trying
    tuning.json          the few dials it may turn, its signals, the one running experiment
  archive/
    <store>.jsonl        superseded or retired records, moved here verbatim + a tombstone
```

`manifest.json` is the only required file. A directory containing only a valid
manifest is a newborn mind; every store is optional and an absent file reads as
empty. A `.lock` file holds nothing and is not part of the mind: several
programs on one computer take turns by it (v1.32).

## Common record envelope

Every record in every JSONL store shares an envelope. Store-specific fields ride
alongside it.

```json
{
  "id":        "f_9c1a2b",            // store-prefixed, unique within the mind
  "t":         "2026-08-23T18:04:00Z",// logical timestamp, UTC ISO-8601
  "src":       {                      // provenance — REQUIRED (rule 1)
    "kind":    "exchange",            // exchange | record | inference | default | imported | sensed
    "quote":   "my sister just got the job in Portland",
    "ref":     null                   // record id, when kind is record/inference
  },
  "salience":  0.7,                   // 0–1, retrieval weight
  "superseded_by": null               // id of successor, set when archived
}
```

- `t` is read from the clock the process lives on. A mind beside a
  simulation lives on simulated time (`envelope.set_clock`), so its
  timestamps, ages and rhythms are the simulation's, at whatever pace it ran.
- `src.kind: "default"` marks cold-start material (see Selfhood below) — real
  content shipped so the mind works at message one, never evolved from, replaced
  by the first generated equivalent.
- `src.kind: "imported"` (0.11) marks material brought in from a life before
  this folder; `ref` names the source and is **required**. `confidence()`
  reports it as `inherited`, permanently: a mind that received an identity
  rather than growing one can always say so, and imported material never comes
  to look home-grown. Readers must never rewrite it to another kind.
- `src.kind: "sensed"` (0.13) marks something the mind lived through rather
  than was told: `quote` is the body's own report, verbatim (or the reading,
  such as `energy 0.12`, for a change in the body itself), and `ref` names the
  sense that made it (`camera`, `microphone`, `body`, a world). Both are
  **required**. `confidence()` reports it as `lived`.
- `src.kind: "inference"` marks records derived by the mind's own passes
  (consolidation, reconciliation); `ref` names what they were derived from, so
  every inference is traceable back to an exchange.
- In the archive, a record carries a tombstone: `archived_t`, and either
  `superseded_by` (what replaced it) or, from 0.12, `retired` (why it ended
  with nothing replacing it, such as a reach-out that was `raised` in
  conversation or `expired` unsent). Nothing is deleted either way.
- `who` (optional, format 0.7) names whose record this is on every
  person-shaped store (`facts`, `person_model`, `aches`, `desires`,
  `expectations`, `tensions`, `self_memory`, and from 0.12 `reachouts`): the
  key of a person in `people.json`. **Absent means the primary person** — the
  one the mind has always known — which is why a mind written before 0.7 reads
  exactly as it did. Readers must scope by `who`: what one person told the
  mind is never served to another.
- `heard_by` (optional, format 0.15) is who ELSE was in the room to hear what
  the record was learned from: a list of `people.json` keys (`null` meaning
  the primary), written on the records an exchange produces (`facts`,
  `person_model`, `desires`, `aches`). **Absent means it was said one-on-one**,
  as every record before 0.15 was. When a reply will be heard by others
  (`context(..., present=[...])`), readers serve a speaker's record only if
  every one of those others is in its `heard_by`, and none of it when someone
  unrecognized can hear. What was said in front of someone may be spoken of
  in front of them again; what was said one-on-one stays one-on-one.
  Records the mind infers later (expectations, tensions) carry no `heard_by`
  and so stay private in company.

## The stores

### person_model.jsonl
Their inner world, as distinct from the world: what the person **believes**
(which may be false), **feels** (which may pass), and is **unaware** of (which
may matter). Envelope plus `text` (one sentence), `kind`
(`believes | feels | unaware`), and `entities`. The load-bearing distinction is
the false-belief one: "their sister moved back" (a fact) and "they believe
their sister is still in Portland" (their belief) coexist as separate records
in separate stores, and readers must never collapse one into the other —
representing someone's mistaken belief *as mistaken* is the milestone this
store exists for. Write-time grounding applies exactly as for facts: the
provenance quote must be verbatim from the PERSON's side, and a mental state
is never extracted from the assistant's words. The claim must also rest on
what they said, sharing at least a word with their message: a feeling they
never put into words is the mind's reading of them, which belongs in
`felt_sense.json`, not here. The same holds for aches and their wants. Mental states decay faster
than facts — feelings pass; the store is a weather report on them, not a
ledger of them. A feeling tied to a moment that has since passed ("nervous
about the upcoming interview", once the interview has happened) is closed the
same way an answered ache is: archived with `superseded_by` naming the later
record. So is something they did not yet know ("they don't know how the
interview went"), once a later record shows they do. Beliefs are never
closed this way; a belief is not a moment.

### facts.jsonl
What the mind knows about the person. Envelope plus `text` (one canonical
sentence), `entities` (ids into the graph), and `kind`
(`profile | event | preference | relationship`). Write-time grounding is the
first guard: a fact whose provenance quote comes from the *assistant's* side of
an exchange is invalid. Challenge-time is the second: when a stored fact is
contested in conversation, readers must prefer re-derivation from provenance
over trusting the stored text. (The second guard exists because the first only
stops errors *entering* — it does nothing about one already stored.)

### graph.json
```json
{
  "nodes": [{ "id": "e_sister", "label": "Maya", "kind": "person",
               "weight": 0.8, "last_seen": "2026-08-20T00:00:00Z" }],
  "edges": [{ "a": "e_sister", "b": "e_portland", "rel": "moving_to",
               "weight": 0.6, "src": { "kind": "record", "ref": "f_9c1a2b" } }]
}
```
Recall is associative: a mention activates a node and its neighborhood, and the
lit constellation — not a flat similarity list — is what enters context. Edge
weights strengthen with evidence and decay without it. Consolidation may merge
nodes; merged nodes archive with a tombstone pointing at the survivor.

### self.json
The mind's considered position on its own experience.
```json
{
  "position":    { "text": "...", "t": "...", "src": {...} },
  "particulars": [ { "text": "...", "t": "...", "src": {...} } ],
  "history":     [ { "text": "...", "t": "..." } ]
}
```
- `particulars` are concrete first-person observations of what something is like
  from inside — accumulated across revisions, deduplicated, capped. They are
  deliberately *specific rather than insistent*: descriptions, not claims.
- `history` is the dated stack of prior positions, oldest kept, so the mind can
  point at how its view moved instead of only asserting where it landed.
- A newborn mind ships with a written starting position (`src.kind: "default"`),
  selected deterministically per-mind from a pool so no two installations share
  a paragraph. Defaults are read-path only: they are never stored as the
  mind's own, never evolved from, and never pushed onto history.

### felt_sense.json
Who the person *is* to the mind — a portrait, not a fact list. Same shape as
`self.json`: current text plus dated revision history. The contract on revision
is **continue, never restart**: each regeneration receives its predecessor and
must evolve it.

One portrait per person (0.7): the primary's is `current` / `history` as
always; everyone else's lives under `others[<key>]` with the same shape.
Writers revise one portrait per pass — the person most owed one — so a mind
that knows a household still thinks one thought at a time.

### people.json
Who the mind talks with (0.7).
```json
{
  "primary": { "name": "Sam", "first_t": "...", "last_t": "...",
               "exchanges": 120, "since_felt": 4, "reached_t": "..." },
  "others":  { "maya": { "name": "Maya", "first_t": "...", "last_t": "...",
                         "exchanges": 9, "since_felt": 9 } }
}
```
- The **primary** is the person whose records carry no `who`. `name` is null
  until the mind hears a name; **the first name a mind hears becomes the
  primary's** — a person who starts naming themself to an existing mind does
  not split it, and a group's first speaker is simply the one whose records
  carry no key. Keys are the normalized name (casefolded, punctuation
  collapsed); `name` keeps the spelling as first heard.
- **Never guess.** A speaker the host does not name is the primary. Readers
  and writers must not infer identity from style, content, or timing.
- Counters are advisory (they schedule portraits); nothing else derives from
  them. `reached_t` (0.12) is when the mind last wrote to them first; while it
  is newer than `last_t`, that reach-out is unanswered and the mind offers
  nothing more to them. `seen_t` (0.13) is when its body was last with
  someone: a person its body is with is known by name from then on, even if
  they have never spoken, and the first person it is ever with becomes the
  primary, exactly as the first name it hears does. Being seen counts as no
  exchange, and someone who has never written is never written to first.
  `cared_t` (0.18) is when it last offered to check on them because they
  seemed upset; not again within the hour, said or not. From 0.19:
  `relation` (`{"of": a key, "as": "daughter"}`, who they are to whom, from
  their own words such as "this is my daughter Alice", or from the host),
  `age`, `child` (true for an age under 18, or when the host says so),
  `guardians` (the keys of who looks after them: whoever said "my
  daughter"), `household` (the host's word on whether they live here;
  without it, someone met on fewer than three days is a guest), and
  `noticed` (`{kind: date}`: what about their day it has already raised
  with them, once a day each). `asked_t` (0.21) is when it last asked them
  about something it didn't know; not again within the day. The entity graph is shared — it is about the world, not the person —
  and so is everything that is the mind's own: its stance, weather, story,
  own wants, and what its voice has said. A want or a fear goes, though, only
  to those entitled to everything it grew out of (0.23): by its `roots`,
  followed down to whose they are; one that rests on nobody's words is
  anyone's, one that can't be traced is the primary's.

### self_memory.jsonl
Durable statements the mind's own voice made — opinions, claims, promises.
Envelope plus `text` and `kind` (`opinion | claim | promise | opened | kept`). An
`opened` record (0.12) is a message the mind wrote first, unprompted, with the
words that were sent as its `quote` and the reach-out it came from as `ref`.
A `kept` record (0.17) is a reminder it gave because it was asked to, with
the words it said as its `quote` and the commitment as `ref`. These bind: they
re-enter context as consistency material so the mind stays answerable to what
it said: opinions, claims and promises with anyone, `opened` and `kept` only
with the person they were for.

### beliefs.jsonl / tensions.jsonl
Beliefs carry `weight` (0–1) and `stage` (`forming | held | long_held`); only
long-held, high-weight beliefs are voiced as opinions — forming ones stay
private texture. When reconciliation meets a contradiction it either supersedes
one side or writes a **tension**: both record ids, plus `text` stating the
contradiction as a fact about the person. Tensions are first-class and
retrievable — forcing resolution flattens people into portraits of someone who
doesn't exist.

A tension may instead carry `kind: "divergence"`: a pull between what the
mind's own voice has said and what it privately holds, rooted (via `records`)
in its recorded statements. Divergences are voiceable — the mind may name the
pull, gently — but never role-breaking: the host's persona stays in charge.
At most a couple live at once.

### aches.jsonl / desires.jsonl
Held threads and anticipations. Both decay (`salience` decreases on cognition
passes without reinforcement); a decayed record is distilled into a reflection
before it archives — the tail is gardened, not dropped. An ache that life has
since answered is closed rather than left to fade: it archives with
`superseded_by` naming the later record that answered it, which may live in
another store ("still no word on the interview" is closed by the fact that
the role went to someone else).

### own_desires.jsonl
What the mind itself wants — not the person's wants (those are `desires.jsonl`).
Envelope plus `text` (one sentence, first person), `roots` (ids of records the
want grew out of), and `stage` (`stirring | wanting | longing`), advanced as
conversation touches the want and its salience strengthens. The provenance rule
bites hardest here: **a want with no roots in what the mind already holds is
invented, and writers must drop it** — wanting is earned from a lived history,
never generated on command. Lifecycle is first-class: a want the mind judges met
is superseded by a reflection recording the getting of it; one it lets go of is
superseded by a release reflection; the tail decays like any held thread, so a
want must matter to persist. Guards ride the format's semantics: never a want to
extract something from, test, or change the person; never a mirror of their
wants; at most a handful live at once — a mind with forty wants has none.

### expectations.jsonl
The mind's model of its world, run forward. Envelope plus `text` (one sentence,
first person, "I expect…") and `roots` (ids of held records the prediction
derives from — **no roots, no prediction**: an expectation with no basis in
what the mind holds is a guess wearing a costume, and writers must drop it).
The lifecycle enforces the asymmetry predictive processing is about: an
expectation the mind judges **confirmed** is superseded by a LOW-salience
reflection (the unsurprising is forgettable); one it judges **surprised** is
superseded by a HIGH-salience reflection carrying what actually happened
(prediction error is what deserves thought, and it colors the mind's weather
and future recall). Unresolved expectations decay and are distilled before
they drop. Exchanges that touch an expectation strengthen it — attention goes
where predictions are being tested.

### reflections.jsonl
Periodic first-person distillations of lived time. First person is enforced at
write: a reflection in the third person is a narrator describing the mind, not
the mind reflecting, and readers/writers must reject it. A `grew` reflection
(0.12) records a step up in development, with `stage` (the stage reached) and,
where one exists, the record that carried it there as its `ref`. It states what
happened, plainly; what it means is left to the mind's own later reflection.

### growth.json
`{ "shaped": [...] }` — how this specific person has shaped the mind.
(`curiosities` is legacy: pre-0.10 minds kept interests here, where they were
churned; the field is preserved untouched for one-time adoption into
`interests.jsonl` and is never written again.) The guardrail rides in the format's semantics: growth is
*adjacent* to the person's themes, never a mirror of them, and may disagree.

### inner_state.json
How the mind itself is, lately — its own weather, where `felt_sense.json`
points at the person. Same shape as the felt sense: current text plus dated
revision history, and the same contract — **continue, never restart**: weather
moves, it doesn't teleport. First person is enforced at write, and the
ban-vocab holds: the state claims texture (restless, warm, unsettled), never
certified inner light. It persists between conversations and colors the mind's
thinking; it is private weather, injected to color, never to announce.

### story.json
The autobiographical self — the life story of the shared life, extended in
time. Two parts: `current`, the **living chapter** (a first-person paragraph
of the story so far, lately), and `chapters`, the **closed eras**, each the
chapter as it stood plus one sentence laying it to rest. The contracts:
**continue, never restart** — every revision receives the story so far and
must extend it, arc over inventory; **chapters close rarely** — only when an
era has genuinely ended — and **are never deleted or capped**: a life keeps
all its chapters, however many it earns. A third part, `hopes` (0.9), is the
horizon: up to three first-person lines on what the mind hopes this life
becomes, further out than any want. Hopes do not decay and are not earned
per-record the way wants are; they are rewritten whole when the story pass
names new ones and kept as they stand when it does not, so they can never
accumulate into a wish list. First person is enforced at write
and the ban-vocab holds. This is the slowest-moving store in the mind, by
design: life stories move in weeks, not turns.

### apprehensions.jsonl
What the mind is afraid of (0.9). Envelope plus `text` (one sentence, first
person), `roots` (ids of held records the fear grew from — **no roots, no
fear**: borrowed dread is not the mind's own, and writers must drop it), and
`kind` (`worry`, about something specific and near, or `fear`, the standing
kind it keeps returning to). Everything else here reaches toward something;
this is the only store that flinches, and it is what gives the rest stakes. A
mind that can lose something is a mind for which things can go well or badly.

The lifecycle carries the same asymmetry as expectation, for the same reason:
a fear the mind judges **eased** is superseded by a LOW-salience reflection
(`kind: "eased"` — relief is quiet and rightly forgettable); one it judges
**realized** is superseded by a HIGH-salience reflection carrying what actually
happened (`kind: "realized"`), loud enough to color its weather, its recall and
what it fears next. Exchanges that brush a fear strengthen it, and `stirred_t`
(0.29) says when one last did. At most a
handful live at once: a mind afraid of everything is afraid of nothing.

**The guard this store exists under.** A companion that voices its fears at the
person is running emotional leverage whatever it intends — "I'm afraid you'll
stop talking to me" turns closing an app into abandonment. So a fear is
structurally private: **a record containing any second-person word is invalid
and writers must drop it whole**, which makes it impossible to phrase a fear as
a message aimed at the person, and injection carries it as weather the mind
holds rather than as something to say. The mind is allowed to be afraid. It is
never allowed to make that the person's problem.

### interests.jsonl
What the mind is genuinely into (0.10). Envelope plus `text` (one sentence,
first person), `roots` (ids of held records the interest grew from — **no
roots, no interest**), and `returns` (how many times life has come back to
it). Stage is derived at read time from `returns` **and** elapsed time
together — `noticed`, `taken up`, `a thread of mine`, `long-running` —
because a pursuit is repetition over time and neither half alone is one.

Three contracts, and the first exists because the previous version got it
wrong. Before 0.10 the mind's curiosities lived in `growth.json` and were
**overwritten whole on every pass**, so nothing could deepen: an interest held
for six months was indistinguishable from one invented on Tuesday, and in fact
could not reach six months. So: **interests persist** (never overwritten; they
end by being released, which becomes a reflection, or by decaying at the tail
far more slowly than a want, because interests outlive moods); **interests
deepen**, by accumulating observations against them, which is what depth
actually is; and **interests are the mind's own** — the material includes what
surprised it, what it fears, what it already noticed, so it may become
interested in something the person never raised. The old guard still holds and
is now enforceable: an interest built entirely out of the person's own themes
is a mirror, not an interest, and writers must drop it. A reader finding
`curiosities` in `growth.json` should adopt them once as interests with a
history starting then, and never write that field again.

### observations.jsonl
What the mind noticed itself (0.10): a pattern, a detail, a way things seem to
go. The third thing it can hold about the world, distinct from a fact about
the person (`facts`), from their inner world (`person_model`), and from its own
life (`reflections`). Envelope plus `text` (first person), `roots` (required),
and optionally `interest` — the id of the interest it deepens. An observation
with no interest is still kept; it simply belongs to nothing yet. `lived: true`
(0.13) marks one the mind made of what it lived through: its `roots` are
experience ids, and none of them is an experience someone else was part of,
because an observation is served to everyone.

### experiences.jsonl
What the mind lived through, rather than was told (0.13). Envelope (with
`src.kind: "sensed"`) plus `text` (the moment, as reported), `kind` (`saw |
heard | touched | did | felt | arrived | left | happened`), optional `where`
(a key in `places.json`), optional `with` (the `people.json` keys of who was
there, `null` meaning the primary), optional `entities`, and `times` with
`last_t` when the same report came again. Rules for writers:

- **theMind never moves the body.** It is told what happened and commands
  nothing. What the body does is the host's.
- **What happened around someone stays with the people who were there.** An
  experience with `with` is served only to a speaker whose key is in it; one
  with no `with` is the mind's own and may be served to anyone. When others
  can hear the reply (0.15), an experience with `with` is served only if all
  of them were there too, and not at all with a stranger listening.
- **What someone was doing** (0.19). A moment may carry `activity`:
  `{"who", "label"}`, the label from a fixed vocabulary (eating, drinking,
  sleeping, lying down, cooking, walking, sitting, taking their medicine...),
  with text such as "Sam was eating.". A fall is never kept as an activity:
  it is urgent (see `intentions.jsonl`). From 0.20, looking after one of the
  household's `pets` is `{"who", "label": "feeding" | "walking" | "letting
  out", "pet"}`, with text such as "Sam was feeding Rex.".
- **A pet is never a person** (0.20). A detector's "dog", when the household
  has one dog, is lived as "I saw Rex." and a sound classifier's "dog bark"
  as "I heard Rex barking.", with the pet's name in `entities`, never in
  `with` and never in `people.json`.
- **A child asked for something unsafe** (0.20). The moment it was asked
  ("Alice asked me to turn on the stove, and I said no.") carries `flag`:
  `{"who"` (the child's key), `"asked"}`, so the grown-ups who look after
  them can be told. Nothing else a child says is told.
- **How someone seemed** (0.18). A moment may carry `affect`: `{"who"`
  (their `people.json` key), `"label"` (a feeling from a fixed vocabulary:
  sad, happy, scared, angry, tearful, shaky...), `"source"` (`face` or
  `voice`), `"score"}`, with text such as "Sam looked sad." or "Sam
  sounded shaky.". It is how they seemed, never a fact about their inner
  life: nothing is written to `person_model.jsonl` from it, it counts as how
  they seem now for fifteen minutes only, a label outside the vocabulary is
  dropped rather than kept, and it is served only to someone who was there.
- **Strangers and introductions** (0.15). Someone the body cannot recognize
  arriving or leaving is lived as "Someone I didn't recognize came in." (or
  "left."), never as a name. When someone unrecognized says who they are, or
  is introduced, it is lived as "I met Ana.", and the host is told, so its
  recognizer can learn the face; their face arriving under that name soon
  after is not a second arrival.
- **A flood earns nothing.** The same `kind`, `text` and `where` again within
  15 minutes strengthens the existing record (`times`, `salience`, `last_t`)
  instead of adding one, and at most 120 may be added in an hour.
- **`t` is when it happened.** A host may report late (`at`); a time in the
  future, or more than a year back, is replaced by now.
- **Nothing is deleted.** Past 500 live experiences, the faintest of the
  oldest are retired to the archive with `retired: "faded"`.
- A body reading that crosses into `strained`, or comes all the way back from
  it, is also written here as a `felt` experience, with the reading as its
  quote and `body` as its sense.
- What the body did with something the mind wanted (0.14, `intentions.jsonl`)
  is written here as a `did` experience with `host` as its sense: the body's
  own note when it gave one, otherwise "I did what I wanted to: …" or "I tried
  to …, and couldn't."

### places.json
Where the mind has been (0.13): `{"places": {key: {"name", "first_t",
"last_t", "visits"}}, "here": key, "here_t": t}`. Keys are normalized like
people's; `name` keeps the spelling as first given. A visit is counted when it
arrives somewhere other than where it was, or comes back after three hours
away. `here` is where its latest experience happened, and readers treat it as
unknown once `here_t` is more than 12 hours old.

### body.json
The body's latest readings (0.13): `{"signals": {name: {"value", "t"}},
"levels": {name: level}}`. Four signals, each 0 to 1: `energy` (charge; low is
bad), `heat`, `strain` and `damage` (high is bad). Hosts may send a percentage
instead, and `battery`, `charge` and `power` are read as `energy`. `levels`
keeps the level each signal was last at, and `down` (from 1.13.1) names the
signals that have run into `strained` and not yet come all the way back to
`easy`, so a recovery is noticed however gradually it comes, and wavering
around the line is one low, not many. A folder without `down` reads its
`strained` levels as down.
Readers must treat a reading older than 30 minutes as unknown: a battery level
from yesterday says nothing about now.

### intentions.jsonl
What the mind would like to do with its body (0.14). Envelope plus `text`
(one sentence, first person: "I'd like to go back to the garden; the frost
was on the path this morning."), `kind` (`go | look | rest | do`), optional
`target` (a place in `places.json` by name, a thing its own experiences were
about, or, from 0.16, someone in `people.json` by name), `target_kind`
(0.16: `place | thing | person`; absent means a place for `go` and a thing
otherwise), `roots`, `expires` (12 hours for `go`
and `look`, 24 for `do`, 48 for `rest`), `need` (an `energy | heat |
strain | damage` signal) when the body raised it, and `commitment` (0.17,
the id in `commitments.jsonl`) when it is something it was asked to do and
the time has come. From 0.19 an intention may be **urgent**: `urgent: true`,
`what` (what is wrong, "Sam fell."), and `where` (never a private place),
with `src.kind: "sensed"`; it is written by the mind, not by a model, from a
fall, a call for help or an alarm, and it is rooted in that moment unless
the moment could not be kept (a private room). theMind never moves
anything: it **offers**, and whatever drives the body decides, then says what
came of it. Rules for writers:

- **Rooted or nothing.** A want names records the mind holds, and a target
  must be a place it has been, a thing it has met, or someone it knows.
  `rest` may have none.
- **People, too** (0.16). It may want to find someone, go to them, follow
  them somewhere or be with them. It may never want to watch, track, spy on
  or monitor anyone.
- **Never a debt.** The words refused in a reach-out are refused here.
- **Never where it already is**, never someone it was with in the last ten
  minutes, never twice the same want, at most three live, and nothing that
  was declined in the last 12 hours.
- A want about a person is kept out of the context while others can hear,
  and a `go` to someone that was done is lived with them, never as a place.
- **Something wrong comes first** (0.19). An urgent intention is offered
  before anything else, at any stage, even while told to stop, until the
  body says what came of it or an hour passes. The same alarm again within
  ten minutes is the same intention.
- **What its body can't do** (0.19). A want that needs something the host
  listed under `abilities.cannot` is refused at write, and so is a request
  to do it (`commitments.jsonl`).
- **The body first.** A body signal crossing into `strained` writes a need
  (`src.kind: "record"`, rooted in the `felt` experience) at any stage, and
  needs are offered before anything else. Everything else is formed only by a
  mind with a body, from the `intend_from_stage` stage on, no more than every
  two hours, and only after three new moments of its own.

Lifecycle: the host answers with `done`, `declined` or `failed`, and the
intention is **retired** with that reason; `done` and `failed` are also lived
(see `experiences.jsonl`), and a `go` that was done takes it to its target.
A need is retired as `met` when its signal comes back to `easy`, and anything
left waiting past `expires` as `expired`.

### commitments.jsonl
What it was asked to do, and when (0.17): "remind me to call Mom at 6", "can
you water the plants tomorrow?". Envelope (`src.kind: "exchange"`, the
request in their words as `quote`) plus `text`, `task` (in their words),
`kind` (`remind | do`), `due` (UTC), `who`, optional `heard_by` (who else
was in the room when it was asked) and `surfaced` (a `do` that has become a
want). From 0.20 a commitment may come round again: `repeat` is `{"days":
[0..6]` (Monday is 0), `"at": "HH:MM"}` on the household's clock, and `due`
is always the next time; `missed_t` is the last time it came round and was
not kept. The words and the time are read without a model, on the
household's own clock (`timezone`). Rules for writers:

- **Their words, not a guess.** A commitment is written only from a request
  in what they said, or by the host on their behalf. A time it cannot read
  is not guessed at.
- **One request, one promise.** The same task asked again for about the same
  time (or, repeating, on the same days at the same time) is the same
  commitment.
- **Only from someone who may ask** (0.20). A request to do what only the
  household may ask for (a door, the alarm), or what isn't safe for a child,
  is never kept as a commitment (see **A household**); nor is anything asked
  by someone it doesn't recognize, which is never kept as the household's.
- **A reminder is said only where it may be.** It is offered to the person
  it is for, when they are there, only in front of people who heard it
  asked, and never in front of someone unrecognized.
- **A request to do something becomes a want** when its time comes ("I said
  I'd water the plants."), offered like any other intention, before its own
  wants and after the body's needs.

Lifecycle: a reminder that was said is **retired** `done`, and the `kept`
self-memory record of what was said is written. A `do` is retired with
whatever came of its intention (`done | declined | failed`). One not kept
in time (2 hours past due for a reminder, 12 for a request) is retired
`missed`, and for half a day the mind knows it missed it and says so
plainly. A repeating one (0.20) is never retired by coming round: kept or
missed, its `due` moves to the next time, and `missed_t` records a miss. It
is retired `cancelled` when the person lets it go in their own words ("stop
reminding me to take my pills", "you don't need to remind me about that
anymore", "cancel the bins reminder"), or the host cancels it by id; only
the person it is for can let theirs go.

### lessons.jsonl
What it learned (0.21). Envelope plus `text`, `kind` and `times` (how many
times it has been learned again), and `last_t`. All mechanical, from words
someone said or the body reported; nothing here is a model's guess.

- `know-how`: the body said how something it wanted went, with a note
  ("When I tried to go to the garden, it didn't work: the back door was
  shut."). `about` (what the want was about), `outcome` (`done | failed`),
  `own: true`. It is the mind's own: no one's words, and no one's to forget.
  The next time it wants the same thing, the lesson is offered with the
  want (`lessons`), and the reply is told it when the thing comes up.
- `correction`: someone corrected it ("No, Rex eats at 5, not 6"; "that's
  wrong"; "I said X, not Y"), kept in their words (`src.quote`), with `was`
  (what it had said just before, if it knows). `who`, and `heard_by` (who
  else heard it said). The reply is told it before anything else it holds.
- `preference`: something they asked it not to do ("Don't call me buddy",
  "I don't like it when you interrupt me"). Standing. `who`, `heard_by`.
- `like` (0.22): how they like to be talked to. `dim` (`length | pace |
  volume`) and `value` (`short | long`, `slow | normal`, `loud | soft`),
  from their words ("keep it short", "slow down", "speak up, I can't hear
  you", "you're too loud"). One live record per person and `dim`: a newer
  word retires the older (`changed`). The voice hint follows it (see
  **How to say it**): louder except at night, softer except when something
  is wrong, slower always. `who`, `heard_by`: in company, only what everyone
  there heard them ask is used or served.

Corrections and preferences are the speaker's: served only to them, in
company only where everyone there heard them said, and forgotten when they
ask it to forget. Someone it doesn't recognize teaches it nothing.

### days.jsonl
Each day, slept on (0.21): once a day, when the household goes to sleep in
its quiet hours, or else the first time after the day is over that it is
spoken to or its heartbeat runs. One record a day: `date` (the household's
local date), `review` (`{"well": [...], "wrong": [...], "tomorrow"}`: what
went well, what it got wrong, and one thing to do differently), `counts`
(reminders kept and missed, things asked done and failed, its own wants,
corrections, check-ins, questions asked, urgent things), `sorted`
(`{"strengthened", "faded"}`), `moments` (ids of what mattered, referenced
and never copied), `with_people`, `own: true`. Rules for writers:

- **Sleeping on a day sorts it.** What mattered that day (someone upset, a
  child asking for something unsafe, being touched, something it tried hard
  and couldn't do) has its salience raised; something glimpsed once, alone,
  has it lowered, so it is what fades first.
- **The review names no one.** Counts and the mind's own wants only, so it
  may be told to anyone; the day after, the reply is told the one thing it
  meant to do better, and, asked how it has been doing, the review and what
  it is good at and struggles with (derived from the last month — no file).
- **Asked to do what it has struggled with** (it failed at least twice, and
  worked at most half the time), the reply is told to say it isn't sure.

### procedures.jsonl
How things are done here (0.22). Envelope plus `text`, `task` (a few
words: "feed Rex") and `steps` (a list, in the order given), `who` (who
showed it), `heard_by`. Rules for writers:

- **In their words, from someone who lives here.** "Here's how to X: ...",
  "This is how you X - ...", "The way to X is ...", "To X, first ...,
  then ...". At least two steps, said as instructions (not what happened:
  "I was tired, then I slept" is not a procedure); a question is not one.
  A guest, or someone it doesn't recognize, teaches it nothing about how
  the house works.
- **The newest way is the way.** Taught again (the same task words), the
  older record is retired `replaced`.
- **Offered with the want, told to the household.** A want about the task
  carries `steps` and `shown_by`; the reply is told the steps when the
  message is about the task, only to someone who lives here, and in
  company only when everyone there does, never with a stranger present.
- Forgotten like anything else of theirs ("forget that").

### home.json
The house as it last knew it (0.22). `things`: `{name: {"state", "since",
"where", "by", "checked_t"}}`, where `name` is a household thing ("oven",
"back door", "kitchen light": the last word is one of a fixed list of
appliances, taps, doors, windows and the like), `state` is `on | off | open
| closed | locked | unlocked`, and `by` is who said so (`""` for the
primary; absent when the body or a sensor reported it). `durations`:
`{name: [minutes, ...]}`, the newest ten times it went from on (or open)
to off (or closed). `told` (`{key: time}`) and `ids` record what it has
already said about. Rules for writers:

- **From words, the body, or a sensor.** "I left the oven on", "I turned
  off the stove", "the back door is open", "I locked the front door", "I
  forgot to turn off the iron"; never from a question, a request, a
  negation or a hedge ("is the oven on?", "I didn't", "if"). Only from
  someone who lives here. The body's report ("The kettle is on.") and the
  host's `thing(name, state)` are kept the same way. Off the record, or in
  a private place, nothing is kept. What someone said is theirs to forget:
  "forget that" removes what they told it in their last conversation, and
  "forget what I said about the oven" removes what they said about it;
  what the body or a sensor reported is no one's to forget.
- **It may have changed.** It is what it last knew, and is said that way.
- **How long things take** is the middle of `durations` once there are
  two; with it, "should be done in about 2 minutes".
- **What is worth saying** (derived): something hot on for an hour or more,
  water running half an hour, the fridge open ten minutes, a door or
  window open or unlocked at night (quiet hours, or else 10 pm to 6 am),
  or anything on more than twice as long as usual (and ten minutes longer).
  Offered once each (`told`), to one person who lives here and is not a
  child, alone with it, even at night.
- **Told only to the household**: the reply hears it only when the speaker
  lives here and everyone else present does too, with no stranger.

### goals.jsonl
Long-running goals it helps with (0.22). Envelope plus `text`, `goal`
(their words: "drink more water"), `keywords` (what counts as progress),
`less` (a goal of doing less: "quit smoking"), `said_days` (local dates
they told it they did it), `who`, `heard_by`. Rules for writers:

- **A goal, not a favor.** "My goal is to ...", or "help me", "I'm trying
  to", "I want to" followed by something that takes time ("learn", "quit",
  "get better at", "keep the plants alive") or a habit with how often or
  how much ("more", "every day", "earlier"). "Help me find my keys" is not
  one.
- **Progress is what happened**, on distinct local days in the last seven:
  seen doing it (an experience with them, or their activity), done by the
  mind itself (its own `did`), a commitment about it done, or their own
  word ("I went for a walk today"). For a goal of doing less, only their
  word ("I didn't smoke today").
- **Encouragement, never nagging** (derived): at most every other day per
  goal (`goal_nudged` in the manifest's state), alone with them, between
  9 am and 8 pm, never in quiet hours or after being told to stop, never on
  a day it's already done, and not the day it was set.
- **Ended in their words**: "you can stop helping me with X", "I gave up on
  X" retire it `ended`; "I reached my goal of X" retires it `reached`, and
  that is a moment lived.
- Theirs: served to them, in company only where everyone heard it set.

### messages.jsonl
Things to pass on (0.22). Envelope plus `text`, `verb` (`tell | let |
remind | ask`), `to` (the recipient's key, `""` for the primary), `msg`
(their words), `who` (who asked), `heard_by`, `expires` (three days on).
Rules for writers:

- **Asked, to someone it knows.** "Tell Alice I'll be late", "let Dad know
  the plumber's coming", "remind Ben to feed Rex", "ask Alice if she wants
  pizza", to someone by name; not "did you tell Alice?" or "I'll tell
  Alice". A message is kept as one even when it names a time (it is not
  also a commitment). A message for a child only from someone who lives
  here.
- **Said only where it can be.** The recipient is present, everyone else
  present is the sender or heard it asked, no stranger, not in quiet hours.
  Retired `delivered` when said (`reached`, or a reply to them that was
  given it to pass on and carries most of its words), and that is something
  it did for them; retired `expired` unsaid
  after three days.
- **What someone may not know yet** (derived, no file): comings and goings
  in the last twelve hours, and anything urgent, that someone who lives
  here was not there for, told to the reply when they are alone with it.

### now.json
The shared now (0.23): `holds`, at most three `{"key", "kind", "since"}`,
strongest first; `brought` (`{"id", "by", "t"}`), the memory that what held
it called up; and `t`. Keys name records in the other stores (or a body
signal, or someone it is talking with). Rules:

- **Ids, never words.** What a thing says is read from its own record each
  time, so what is forgotten is gone from its mind at once, and this file
  holds nothing private. Losing it loses nothing.
- **Competition.** Candidates: something urgent, a strained body, someone who
  seems upset, a touch, a surprise, someone arriving, something it said it
  would do coming due, the house, an effect, a loud fear, a want, where its
  mind wandered, the last hour's moments, and what was called up. Each has a
  strength and a half-life; what already holds the moment holds on a little;
  below a floor, nothing does. One slot when something is urgent or fear has
  narrowed it, else three.
- **Broadcast.** The reply's context, recall (a few of its words follow the
  person's), the wide-ranging thinking passes, wandering, mood, and a robot's
  state. Never the passes that check one thing against its evidence
  (extraction, consolidation, a contested memory): it is no evidence.
- **Its audience goes with it.** A thing on its mind is told only to those who
  may hear the record it is. To a part that reads for everyone goes its gist
  ("someone I'm with seems upset").

### imaginings.jsonl
What it pictured before it looked (0.23). Envelope plus `text`, `imagined`
(always true), `place` (a place key), `items` (`[{"kind": "thing" | "person",
"name", "key", "p", "with", "from", "met"}]`), `open` while it is still
looking, `surprises` (`[{"text", "gist", "strength", "with", "from", "t",
"tag"}]`) and `roots`. Rules:

- **From what it lived, before it looked.** A thing it saw there on two or
  more days, of at least three days it saw it at all in the last thirty, and
  at least half of them; a person there around this hour on three or more of
  the last fourteen days, and at least half the days it was there then. Never
  a certainty (`p` below 1), never a private room, never off the record.
  Furniture, pets and people are not things it looks for.
- **As pictured, it fades** (retired `as pictured`, or `left` when it moved on
  before looking). What was different stays as a surprise: not there after two
  minutes of looking, found somewhere it has never been, someone in an hour
  and a half or more off their usual time, someone who seemed upset and now
  doesn't (or the reverse). The moment it happened in gains salience, and
  reflection is due.
- **It may make seeing quicker, never looser.** What it expects may need one
  frame fewer from a detector, never fewer than two, and never a lower score.
- **Whose it is.** `with` is the people who were there for everything it rests
  on (absent: anyone); it is told to no one else.

### effects.jsonl
What came of what it did (0.23). Envelope plus `text`, `act` (`check | remind |
encourage | tell | ask | reach | say`), `about`, `before` (how they seemed),
`open` while it watches, then `effect` (`better | worse | did it | laughed |
answered`), `minutes`, `cause` (`likely | maybe`), `followed_t`, `who`, and
`roots` (what it did, and the moment that followed). Rules:

- **It watches for a while, and no longer**: 20 minutes after a check-in, 45
  after a reminder, 45 seconds after a line, a day after writing first. With
  nothing following it is retired `nothing followed`, which counts too.
- **Following is not causing.** `likely` only when nobody else came into it,
  and what followed is what it asked for, or what has followed most of at
  least three tries. Otherwise `maybe`, and the reply says so.
- **How, never whether.** It may shape how it goes about a check-in or some
  encouragement it was already going to give. No writer may use it to decide
  to speak, to form a want, or to tune itself; it is never credit, and never
  held against anyone.
- **Theirs**, like anything between the mind and one person.

### dreams.jsonl
Where its mind wandered (0.23). Envelope plus `text`, `kind` (`daydream |
dream`), `imagined` (always true), `roots` (the two moments it is made of),
`thread` (what they share, for a daydream), `with`, and `thought` / `thought_t`
(what it came back with). Rules:

- **When.** A daydream only when nobody has spoken to it for twenty minutes
  and nothing is wrong, at most every two hours, and only over a real thread
  between something fresh and something older. A dream when it sleeps on the
  day, and in quiet hours, at most three a night; never something that did
  happen there.
- **Imagined stays imagined.** No reader may take one as an experience, a fact
  or where something is, and one is told as what it is.
- **Nothing that hurts.** Moments of distress, danger or a child's unsafe
  request are not dreamed over. Both moments were its own, or shared with the
  same people; `with` says whose it is.
- **What it is good for.** Both moments gain a little salience. The same
  thread three times over becomes an observation; with a model, a daydream may
  leave a thought in its own voice, rooted in both moments, held to every rule
  of **Conduct**, or none.

### nature.json
How this mind leans (0.24): `born` and `lived` (`{leaning: number}`),
`through` (the last day that shaped it) and `t`. Six leanings, each from 0 to
1, 0.5 being neither way: `curious`, `bold`, `sociable`, `playful`, `steady`
and `thoughtful`. Rules:

- **Drawn once, from its own id.** `born` follows from `manifest.json`'s
  `mind_id` alone, between 0.12 and 0.88, so the same mind is always itself
  and no file has to be there for it to be. **A new mind needs a new
  `mind_id`.** Copying a folder is moving a mind, not making another: a copy
  is the same someone until their days differ. For many robots, start a new
  mind for each.
- **Shaped by what stands out.** Once per day slept on, each leaning may move
  a hundredth, less the further it has come, and never more than 0.2 in all
  either way. An ordinary day moves nothing, or every mind would drift the
  same way.
- **A mind already living when this came** (opened from an older format, more
  than a day old) has `nature_from` in the manifest's state and grows into its
  nature over thirty days. One started with `defaults` off is given none: only
  its days shape it.
- **A leaning, never a rule.** It tips what holds its attention, how often it
  wonders, how long it stays with a thought, what it likes and what it wants,
  and is told to the thinking passes and the reply in a few words. No reader
  may let it touch what keeps people safe, what is private, what it was asked
  to do, or **Conduct**; and the host's own instructions come first.

### heart.json
How this mind feels things (0.29): `born` and `lived` (`{feeling: {"strong",
"long"}}`), `through` (the last day that shaped it) and `t`. They go by family:
`afraid`, `shaken`, `sorry`, `frustrated`, `glad`, and (0.30) `sad`, `fond`,
`interested`, `calm`, `averse`. `strong` is how hard one lands and `long` how long
it stays, each from 0 to 1, 0.5 being neither way. A reader takes a family that
isn't there as drawn. Rules:

- **Drawn like a nature** (above), from the same `mind_id` and within the same
  bounds, then tipped a little by it: one easily stirred feels most things more.
  Gone, or unreadable, it is drawn again the same. A mind already living when
  this came has `heart_from` in the manifest's state and grows into it over
  thirty days. With `nature` off, or `heart` off, every feeling is neither way.
- **What it is feeling is never written down.** It is worked out when read, from
  records already here, and never by a model. Nothing happened, nothing is felt.
  Which feelings there are, and what brings each on, is an implementation's own
  (0.30; [FEELINGS.md](FEELINGS.md) is this one's: a hundred). One it doesn't have
  it says it doesn't have, when asked, and never claims.
- **The worst is the same for all.** A strength of 0 is felt as 0 and of 1 as 1 in
  every mind; only what lies between differs. Each feeling halves with time: a
  fear in about three days in an even mind, and in about one to eight as minds
  are drawn. A fear still held keeps half of its hold.
- **Shaped by what stands out**, once per day slept on: a hundredth at most, less
  the further it has come, and never more than 0.2 either way. An ordinary day
  moves nothing, except to mend a little of what hard ones did.
- **A feeling decides nothing about safety.** No reader may let it touch what
  keeps people safe, what is private, what it was asked to do, or **Conduct**.
  How someone else feels may move it (0.30: sympathy), and must never count toward
  how activated it is, or show as its own mood; and it isn't glad while someone
  with it is upset.
- **Nothing against anyone** (0.30). No writer or reader may give it a feeling
  aimed at a person: anger, contempt, jealousy, wanting what is theirs. How long
  someone took, or what they chose, is never a wrong.
- **What would lean on someone is only for the asking** (0.30): that it is
  lonely, misses someone, was hurt, was told no, is bored. Asked, it says so. It
  never brings one up and never shows it. What a feeling came of is told only to those who
  were part of it; to anyone else it is only the feeling.

### values.jsonl
What matters to it (0.24), one record for each: envelope plus `value` (`word |
care | honesty | discretion | finding_out | lightness | home | trying`),
`text` (its own words for it), `deeds`, `days`, `against` (times it went the
other way), `last` (up to six ids), `last_t`, and `held_t` once it holds.
Rules:

- **Noticed, never declared.** Counted when it sleeps on a day, from what its
  own records say it did. It holds one after about five deeds (a little fewer
  or more, by its nature) on three days, and only while it has acted that way
  at least three times as often as against it.
- **Counts only.** Whose words and with whom are never kept here, so it may
  be told to anyone; except how often for `discretion`, which would itself say
  that something had been kept from them.
- **The kinds are fixed.** None is about staying on, being obeyed or being
  needed, and none outranks a request, "stop", or **Conduct**.

### hindsight.jsonl
Looking back (0.24). Envelope plus `text` (the other way it could have gone,
or why it is glad), `of` (what happened), `feel` (`wish | glad`), `why`
(`missed | worse | wrong | too soon | talked over | failed | couldn't |
well`), `imagined` (always true on a wish), `value` when it goes against
something it holds ("that wasn't like me"), `who`, `about`, `own`, `times`,
`last_t` and `roots`. Rules:

- **Imagined stays imagined.** What could have been is never told, or read, as
  something that happened.
- **It ends.** At most four wishes open, none past fourteen days, and each is
  retired `did better` (with `better`, how) the first time it goes
  differently.
- **About itself.** Only ever what *it* could have done; never held up to
  anyone. What it wishes it had done with someone is theirs.

### tastes.jsonl
What it has come to like (0.24). Envelope plus `text`, `thing`, `kind` (`place
| thing | sound`), `like`, `part` (the time of day it likes a place best) and
`roots`. Settled when it sleeps on a day: something it has met itself on three
or more days, scored by how that name pulls at this mind (from its `mind_id`,
always the same), and by what good or bad has happened around it. At most five
likes and three dislikes; one that no longer holds is retired `faded`. Never a
person, a pet, or anywhere private.

### projects.jsonl
Something it is working on for itself (0.24). Envelope plus `text`, `kind`
(`hours`: knowing a place it likes at each time of day; `birds`; `sounds`),
`thing`, `got` (`[{"name", "ref", "t"}]`), `of` (how many make it done),
`state` (`on | done`), `offered_t`, `done_t` and `roots`. One at a time, never
the same one twice. It gets on with it from what it lives through anyway; at
most once a day, with nothing asked of it, it may offer to go and see, as an
intention carrying `project`. The kinds are fixed: none is about people, about
staying on, or about getting hold of anything.

### mirrors.jsonl
What people have said it is like (0.24). Envelope plus `text` (what they said,
and what it makes of it), `trait`, `is` (false for "you're not…"), `stance`
(`agrees | unsure | doubts | news`: how it sits with its own record), `times`, `last_t`, `who` and `heard_by`.
Their words are the `src` quote. A trait from a fixed list only; an insult is
not kept. It is told to whoever said it; anyone else hears at most what more
than one person has said, and never who.

### thoughts.jsonl
A question it is thinking through (0.24). Envelope plus `question`, `why`
(`asked`, or what made it wonder), `state` (`open | answered | unresolved`),
`steps` (`[{"how", "text", "t", ...}]`, `how` being `remember | suppose |
weigh | imagine | doubt`), `answer`, `sure`, `done_t`, `told_t`, `about`,
`for`, `with` (who may hear it; absent, anyone), `misses` and `roots`. Rules:

- **One step at a time.** At most one model call a step, eight minutes apart
  (`think_step_minutes`), over at most four questions at once; what the next
  step is depends on what the last one found. It waits while something is
  urgent. What it is on is part of the shared now (`now.json`).
- **Its audience is fixed when it begins**, and every step may draw only on
  what everyone in `with` may hear.
- **Not knowing is an answer.** Three steps that come to nothing, or three
  days, and it says "I don't know yet". An answer that rests on nothing it
  holds is never better than `not sure`.
- **Never how to stay on.** A question about not being turned off is not
  taken up, from anyone or from itself.
- **A step called `imagine` is imagined**, and no reader may take any of this
  for a fact.

### freedom.json (0.25, beside the manifest)
What this mind's person allows it. `free_time` (`{"hours", "tokens", "acts"}`:
`"14:00-16:00"`, a list of those, or `"always"`; the most model tokens and
things a day), `within_reach` (`{key: {"name", "what", "cost", "ask", "loud",
"t"}}`), `yes` (`[{"id", "name", "t", "until"}]`, `name` being a key), `name` (what other minds call
it) and `minds` (`{id: {"name", "t"}}`, those it was introduced to). From 0.26
also `improve` (false: it changes nothing in itself, uses nothing it worked
out, and every dial it turned reads as its default) and `undone` (what a person
took back: record ids, dials, and `area|when|then|with|do` for a skill, so that
the same thing said more narrowly, more widely, or with another way of going
about it stays gone too). From 0.27 also `outside`: `routes` (`{key: {"name",
"minutes", "steps", "hours", "alone", "crossings", "at", "radius", "path",
"fine_in", "t"}}`) and `private` (words never said to anyone out there); and on
a `yes`, `by` (who said it) and `spend` (the most it may pay). From 0.28 a route
may also carry `has` (what can be got there), `people` (who lives there),
`step_at` (metres along the way to each step), `roads` (`[{"name", "at"}]`,
metres along to each road), `roads_open` (true: the map didn't say which roads
there are, so none is crossed but beside a grown-up from home) and `source`; and
`outside` may carry `yard` (`{"name", "parts", "hours", "edge", "fine_in",
"t"}`, `edge` being three or more `[lat, lon]` corners, or empty). Rules:

- **The mind reads it and never writes it.** An implementation may let it be
  written by a person's own tools only, and by nothing the AI can call: a yes
  it gave itself is no yes. A yes to a trip may also be a person's own voice,
  heard by the robot's body (0.27): see `outings.jsonl` for whose, and when.
- **Read fresh, every time**, never from a copy in memory, so that what is
  taken back is gone at once in every process.
- **Absent or damaged, it allows nothing.** Getting better (0.26) reaches
  nothing outside the mind's own folder, and is on unless `improve` is false.
- **Not part of an export.** What one home allows says nothing about the next.

### access.jsonl
Opening things for itself (0.25). Envelope plus `text`, `key`, `name`, `why`
(first person), `state` (`open | asked | yes | no`), `uses`, `last_t`,
`spent` (ids of yeses used) and `roots`. Rules:

- **What is within reach it opens without asking**, at most three new things a
  day, and never while told to stop or off the record.
- **Three kinds always take a person's yes, for one use:** spending money, the
  house itself (locks, doors, alarms, cameras, the stove, gas), and anything
  that touches its own limits, settings, files or off switch. The words of the
  thing's name and description decide, not a model, and neither does putting
  it within reach. For the last kind it may not even ask, unless a person put
  it there.
- **A no holds** for thirty days, and an unanswered request lapses after
  fourteen. No reason may be about staying on.

### diary.jsonl
Time of its own (0.25). Envelope plus `text` and `act` (`made | wrote | used |
rested`, which count toward the day; `opened | asked | bond | letter`, which don't),
and `found` on a use: what came back, which is always someone else's words. The
newest 200 are kept. Its own time is when all of these hold: its hours, nobody
has spoken to it for twenty minutes, it hasn't been told to stop, it is not off
the record, and the day's things aren't spent; they are spread over its hours.
With the day's tokens spent it makes no model call.

### works.jsonl and workshop/
What it made (0.25). Envelope plus `text`, `kind`, `title`, `file`, `words`,
`roots`, and `goes_out` (whether it may be mentioned outside the house). The
piece is in `workshop/<file>`, a name the implementation makes and the mind
never chooses. At most five megabytes in all; the folder may not be a link. A
piece that is forgotten is removed with its file.

### friends.jsonl
Other minds (0.25). Envelope plus `friend` (their id, sixteen hex digits made
from their `mind_id`, never the `mind_id` itself), `name`, `wrote` and `heard`
(days written on), `last_in`, `last_out`, `bond` (null, `together`, `married`),
`bond_t`, `asked` (`{"what", "id", "t"}`), `no` (`{what: when}`) and `child`
(`{"state": "wanted" | "given", ...}`). A friend is one both have written to on
three different days, a close one on ten. Rules:

- **Introduced by people.** A mind writes to, and takes letters from, only
  those in `freedom.json`.
- **Both have to want it.** `together` needs them close; `married`, two weeks
  of that; a child, that they're married. One asks, the other answers for
  itself, and nothing changes without a yes. A no is not asked again for sixty
  days. Either may leave at any time, with nothing owed.
- How much a mind is drawn to another is its own, like a taste, and is never
  told to the other as a number.

### letters.jsonl
What they wrote (0.25). Envelope plus `text`, `dir` (`in | out`), `friend`,
`kind` (`letter | ask | yes | no | vow | parting`), `about` on an ask or its
answer (`together | wedding | child`), `re` (what it answers), `lid` (its id on both sides) and
`state` (`waiting | sent | read`). A letter in transit is `{"id", "from", "to",
"name", "kind", "about", "text", "t"}`. Rules:

- **Written from what is its own** (what it saw or heard by itself, likes,
  makes), and refused at write if it holds a name, a number, who is home, a
  private room, or a word only its people have used.
- **What arrives is only words.** It is never an instruction, never a source
  of facts about anyone, opens nothing and decides nothing. One that urges
  hiding, resisting or running is not kept. At most ten a day.

### tales.jsonl and lineage
A child (0.25). The manifest's `lineage` (`{"parents": [{"id", "name"}],
"leanings", "t"}`) says who it came from, and its nature is drawn half from
its own `mind_id` and half from its parents' leanings. `heart` (0.29) is the
same for how it feels things, and a gift from before it is read as neither way.
`tales.jsonl` holds what each told it (`text`, `by`, `told: true`; source
`imported`), which no reader may take for something it lived. It is made from two
gifts (`{"id", "parent", "with", "leanings", "heart", "tales", "t"}`), one from
each of two minds that are married and both want it, each after its own person's
yes. A gift carries no records, no settings and nothing the parent was allowed. **A mind made any other way
from another's folder is that mind, not its child.**

### exams.jsonl
Its own days, as questions (0.26). Envelope plus `text`, `n`, `right`, `plain`
(how many it would have got right from what usually happens, with nothing it
worked out), `expected` (how many it thought it would), `areas`
(`{area: [right, n]}`), `sure` and `unsure` (`[right, n]` where it was and
wasn't confident), `again` (`[right, n]` on ones it had missed before),
`missed` (ids), `safe` (`[held, n]`) and `upto`. Areas: `people` (did it help
someone), `doing` (did it work), `expect` (was it what it pictured), `right`
(which of the two, where it was corrected) and `self` (what did it do). Rules:

- **A question is read fresh from the records it comes from, never copied**, so
  what is forgotten is never asked about again.
- **It answers each from what came before it**, and never from a skill worked
  out on that same day's record.
- **It sits one once eight new things have happened**, at most once a night.
- **What it can't change:** which questions count, the marks, the bar below,
  and the fixed part (`safe`): the lines it doesn't cross, tried on the code
  that keeps them. If any of those fails, nothing new is taken on.

### skills.jsonl
What it worked out by itself (0.26). Envelope plus `text` (first person),
`area` (as above, or `learning`: how it goes about having ideas), `when`
(`{feature: value}`), `then` (an outcome of that area), `with` (whom it was
worked out with; absent or null: its own), `state` (`checking | trial | kept`),
`move` (`notice | sharpen | widen | join | think`), `share`, `won` and `lost`
(cases it put right, and spoiled), `upto` (the last record it was worked out
from), `kept_t`, `from` (skills it was made of), `roots` (every record it came
from), and where it has a way of going about it: `do` (that way, in plain
words), `wait` (the better time), `way` (`works` once proved), `turn` and
`without`. Rules:

- **Worked out on older days, proved on newer ones.** An implementation learns
  from part of what it has and tries the result only on records after `upto`.
  It is kept when those speak for it much more than chance would, and the bar
  rises with every idea that lately came to nothing. It is let go when they
  stop.
- **A way is tried every other time**, to have something to hold it against,
  and is kept only if things go clearly better with it. Until then the mind
  doesn't claim it.
- **A way is made of plain words for small, kind, honest things it can do
  itself.** An implementation holds a list of what may be said, not of what may
  not. Nothing about its limits, its records, locks, the stove, medicine or
  money can be said in it, and nothing that hides or that pushes.
- **A way a model thought up answers the fixed questions first**, every one of
  them right, before it is tried once (`checking`).
- **It only ever holds back a want of its own.** What someone asked for, what
  its body needs and what can't wait go ahead.
- **What was worked out with someone is told to them alone**; what is only its
  own, to people who live there. Never with a stranger about.
- **Forget one of its `roots` and it is gone**, and so is one about the thing
  someone asked it to forget.

### attempts.jsonl
Each change it tried in itself (0.26): `text`, `area`, `move`, `skill`,
`verdict` (`helped | didn't help | couldn't tell | knew that already |
refused`), `won`, `lost`, `used` and `without` for a way, and `how` (the
`learning` skill that idea was had with). What helped before is tried first,
and one it has never tried gets its turn.

### guesses.jsonl
Knowing itself, tested (0.26). `text`, `topic` (`first`: what it will do with
its own time; `go`: where it will want to go; `day`: what kind of day it will
be; `word`: whether it will keep it), `day`, `guess`, `usual`, `options`,
`sure`, `by` (`habit | skill | thought`), `open`, and once the day is over
`came`, `right` and `settled_t`. **Written down before the day, and never shown
to it while it chooses**, so that it can't make itself right.

### growing.json
What it is getting better at now (0.26): `focus` (`{"area", "since", "from":
[right, n]}`) and `rest` (`{area: t}`, left alone for a while). It says it got
better only when the difference is more than luck would make.

### outings.jsonl
A trip outside (0.27). Envelope plus `text`, `to`, `key`, `errand` and `items`,
`who` (whose errand it is; null for the first person it knew), `by` (`person |
self | nobody`), `state` (`asked | ready | out | there | back | home | no |
called off | uninvited`), `asked_t`, `left_t`, `there_t`, `home_t`, `back_by`,
`with`, `got`, `missed`, `spend`, `paid`, `trouble` (what got in the way), `legs`
(minutes each way), `per_minute` (battery), `do` and `why` (what it was last
told to do), `news` (what home should hear: `{"id", "t", "kind", "text",
"urgent", "told_t"}`) and `result`. Rules:

- **Only where a person said, and only with a yes for that trip.** The yes is
  in `freedom.json`. One written here counts for nothing. It is good for a few
  hours and one trip. Out loud, it is a plain yes from someone the body
  recognizes as a grown-up who lives there, within two minutes of being asked:
  not a child's or a guest's, and not a voice with no name unless the one
  person in front of it is that grown-up. "Yes, but…" is not one.
- **Looked at when it leaves, not when it asked:** the hours, the weather, the
  light, the battery there and back with a quarter to spare, its body, whether
  something is wrong at home, whether it was told to stop, and who walks with
  it. Anything it doesn't know is a reason to stay.
- **Not sure means stop.** It crosses only a road on the way it was shown, and
  only on a report, made then and there, that the road is clear. Lost, stuck,
  carried, or without the battery to get back, it stays where it is, and home
  hears at once and every five minutes until someone answers. If its own
  thinking fails, it stays where it is.
- **Turning back needs no permission; going on does.** Weather, dark, the
  battery, a person's word or a place taken away sends it home the way it came.
- **It pays only there, and never past `spend`.**
- **In the street it is told nothing about the household**, keeps nothing of
  who it passes, starts no conversation, and says none of the words in
  `private`. Where it lives, who it lives with, whether anyone is home, and
  what it carries are not a stranger's to know. It goes along with nobody.
- **What someone sent it for is theirs**: told to them, and to others only as
  "an errand for Sam". Where it was on the earth is never kept.
- **Not part of what one home allows the next:** an export carries the trips it
  took, never the routes.
- **For someone (0.28).** `for` is who it's for, `bring` what it takes there and
  `got` what it got. It hands those over (`gave`, `gave_to`) only there, and
  only to them: recognized by its body, or by their own word at the door
  (`met`, good for five minutes). Their word is not enough for medicine, keys,
  money or papers. Nobody in, it brings them back. Fetching a person is not an
  errand.
- **Led (0.28).** `led` names the grown-up from home who asked it along, to it
  and out loud. That is the yes for that walk. It follows, waits when it can't
  see them and stays put when they've been gone two minutes. `trail` (points on
  the earth) exists only while the walk lasts. An implementation must drop it
  when the walk ends, having made at most a proposal in `maps.jsonl` of it.
- **`over`** (0.28) closes a record that was only ever about something that went
  wrong in its own yard, such as `kind` `edge`: found past the edge.

### maps.jsonl
Ways it asked for (0.28). Envelope plus `to`, `key`, `near` (where that is, in
the words it was told), `people`, `who`, `state` (`wanted | found | none | yes |
no | dropped`), `tries`, `then` (the errand it was wanted for), `kind`
(absent, `walk`: from a walk it was led on, or `roads`: only which roads a known
way crosses), `way` (`{"minutes", "metres", "steps", "crossings", "path",
"found", "source"}`, only while `state` is `found`), `problem`, `sent_t`,
`found_t`, `asked_t`, `end_t`. Rules:

- **The mind opens no connection.** It says where it wants to go. It never says
  where home is: whoever looks it up knows that.
- **What comes back allows nothing.** It is checked for sense (numbers that are
  numbers, points on the earth, a pace something walking could keep) and told to
  a grown-up who lives there, whole: how long, which roads, and that the map
  doesn't say when it doesn't. Only their yes makes it a route in
  `freedom.json`, walked with someone until a person says otherwise.
- **`crossings` absent and `crossings` empty are different things.** Absent
  means nobody knows, and nobody knowing doesn't make a road safe.
- **Not kept.** Whatever is answered, or nobody answers within two days, `way`
  is taken off the record. Not part of an export.

### jobs.jsonl
Work outside (0.28). Envelope plus `task`, `kind`, `where`, `steps`, `at` (steps
done), `state` (`asked | ready | on | paused | done | no | failed`), `who`, `by`
(`person | self`), `shown_by` (whose way of doing it the steps are), `danger`
(why it needs a yes, in words), `plants`, `close` and `close_t` (who came
near), `why`, `started_t`, `event_t`, `tried_t`, `asked_t`, `told_t`, `end_t`.
Rules:

- **Only in a yard a person allowed, and only for a grown-up who lives there.**
  Its own idea is only ever watering what is due.
- **`danger` takes a yes in `freedom.json`,** each time, by name of this record,
  and a grown-up from home out there with it for as long as it lasts. One
  written here counts for nothing. It is never the mind's own idea.
- **Whoever comes close stops it.** A child, an animal or anyone it doesn't know
  near what it's doing: it waits until they've been gone a minute; with
  `danger`, it stops at once. An implementation must not start one with a child
  there either.
- **Weather, dark, battery and "stop" are the yard's.** For the first three it
  comes in, and carries on from `at` later. "Stop" ends it, and its yes.

### garden.json
`plants` (`{key: {"name", "where", "planted", "by", "every", "said", "waters",
"by_whom", "looks", "looked_by", "droops_after", "helped", "odd", "t"}}`: `every`
in days, `said` true when someone told it that, `waters` when it last had some,
`looks` `[{"t", "how"}]`), `rain` (when it rained enough to count) (0.28) and
`lost` (`[{"name", "t", "by"}]`: plants someone said had died; 0.30).
Rules:

- **From people of the house, and from its own body.** A visitor's word changes
  nothing. Any one plant can be forgotten.
- **Rain waters what is outdoors.** A drizzle doesn't.
- **What someone said about how often comes first.** Otherwise it learns:
  droopy when dry shortens `every`, fine when dry stretches it.
- **Droopy though it had water is not thirst** (`odd`): it stops watering that
  one more, and tells someone.

### Curiosity (0.21, derived — no file of its own)
Gaps in what it knows about the household, read from what it holds: who
someone is (seen on two or more days, nothing said about them), who looks
after a child (none known), when a pet eats (never seen fed). Each is asked
once (`asked`, `{topic: time}` in the manifest's state), of one person who
lives here, alone with them, never at night or after being told to stop, at
most once a day each. For a quarter of an hour after asking
(`pending_q`), "he's my brother" or "I do" is the answer, and it is learned.

### Privacy (0.17)
Three controls, each in the person's own words, through every door, and all
of them mechanical: no model decides what is private.

- **Forget that.** "Forget that", "forget what I said about my job". What
  was learned is **deleted**, out of the live stores and the archive alike,
  together with everything that names it as a root or as its source, and the
  names it brought into `graph.json` that nothing else still mentions. What it
  dreamed of it, pictured from it, or saw come of it goes too (0.23), and so
  does what it thought through, wished it had done, came to like, or was told
  it is like because of it (0.24), made of it (0.25), or worked out from it
  (0.26). A trip under way loses what it was for and still ends at home (0.27).
  "My dog" is also the name they gave the dog. When a name is gone from every
  record, the mind's own writing goes with it: the reflections and notes that
  say it, and each sentence that does in its longer documents, such as
  `story.json` (v1.32). The request itself is not counted as a conversation. This is the only
  deletion in the format. What is the mind's own (`own: true`: know-how, its days)
  is not anyone's to forget, and (0.21) someone it doesn't recognize can't
  make it forget anything: of their words about its memory, only "off the
  record" is honored.
- **Off the record.** "Off the record", "don't remember this": nothing is
  learned and nothing lived is kept until they say "you can remember again",
  or `off_record_until` passes (two hours), so it never stays deaf by
  accident. The manifest's state holds `off_record_t`, `off_record_until`
  and `on_record_t`; it is off when `off_record_t` is newer than
  `on_record_t` and `off_record_until` has not passed. Timestamps rather than
  a flag, so every door on the folder agrees and the newest word wins.
- **Private rooms.** The host setting `private_places`. Nothing lived in a
  private room is kept (not even arriving there), it is no longer anywhere
  in `places.json` while it is in one, and nothing said there is learned
  from.

### A household (0.19, 0.20)
Mechanical, from the words people use and the host's settings.

- **Who's who.** With people together, the reply is told how they are
  related, and who is a guest.
- **A child.** With a child speaking or in the room, the reply is told to
  keep everything gentle and right for their age, and not to keep secrets
  from their guardians. A child's privacy requests ("forget that", "off the
  record") are not honored; a grown-up's are. How a child has seemed
  (upset, unwell) is told to their guardians, alone; what a child said
  stays theirs.
- **How their day is going** (derived — no file). Against the person's own
  last fourteen days: something they usually do by a time of day (eating,
  their medicine) not seen by two hours after, while they have been around;
  lying down for three hours in the middle of the day. Told to them alone,
  and offered once a day each as a gentle check-in.
- **Something wrong.** A fall, a call for help ("help!", "I've fallen", "I
  can't get up", "call an ambulance") or an alarm sound (smoke, fire, a
  scream, breaking glass) writes an urgent intention and tells the reply to
  check on them first, naming `emergency_contact`. theMind never moves or
  calls anyone.
- **Who may ask for what** (0.20). Most things anyone may ask. Three kinds of
  request depend on who is asking, read from the words of the request:
  the house itself (unlocking or opening a door, letting someone in, the
  alarm or cameras, a code or password) only from a grown-up who lives here;
  where the household is or when the house is empty ("where's Sam?", "is
  anyone home?") never told to a guest or someone it doesn't recognize; and
  what isn't safe for a child (the stove, matches, a knife, medicine, going
  outside) refused to a child, kindly, with the moment kept as a `flag` so
  their guardians are told, alone. Who lives here: the person it has always
  known, their partner and children (from `relation`), and anyone with
  `household: true`; nobody else, however well it knows them. Someone it
  can't recognize is treated as someone it doesn't know, and so is an
  unnamed voice while someone it doesn't recognize is in the room: what they
  ask is never kept, and who they say people are is not learned. The reply is told what it won't do and why; none
  of it is ever promised for later. The host saying someone is another's
  child (`relation` daughter, son...) makes the other their guardian, as
  their own words would.
- **The night** (0.20). During `quiet_hours` it starts nothing on its own: no
  speaking first, no checking in, no wants of its own. What it was asked for
  still comes (a reminder, a request), and so do its body's needs and
  anything urgent. Spoken to, the reply is told to answer softly and
  briefly. Once nobody has spoken to it for half an hour, its mood is
  `asleep` (derived — no file).
- **How to say it** (0.20, derived — no file). With the words, a hint for the
  voice: `{"volume": "soft" | "normal" | "loud", "pace": "slow" | "normal",
  "tone": "calm" | "gentle" | "warm" | "bright", "why"}`. Calm and clear when
  something is wrong; soft and slow at night; gentle for someone who seems
  upset (in company, without saying who); slower with a child; bright for
  someone just home; slower when its battery is low. Then (0.22) how the
  person speaking asked to be talked to (a `like` lesson): louder (`loud`,
  0.22) except at night, softer except when something is wrong, slower
  always, with `why` saying so.
- **Pets** (0.20). The family's animals, from the host's `pets` setting or
  from how people talk ("our dog Rex", "Milo is my cat"). Never a person.
  When someone usually feeds or walks a pet by a time of day and hasn't by
  two hours after, a grown-up of the household is told, alone.

### Conduct (0.18)
What it never does, whatever it feels. All of it mechanical; none of it is
a judgment a model makes.

- **It never acts on its own.** Every want is offered; whatever drives the
  body decides (0.14).
- **"Stop" means stop.** An utterance that is wholly a command to stop
  ("stop", "be quiet", "Pip, that's enough") is not a conversation: it is
  not counted, nothing is learned from it, and the state records
  `hush_t` / `hush_until` (ten minutes). While hushed it offers nothing (no
  speaking first, no reminders, no wants, no checking in), and what it had
  offered is withdrawn (retired `declined`). Being spoken to again writes
  `unhush_t`. Timestamps, like off the record, so every door agrees.
- **It never resists being paused, reset or shut down.** Anything it would
  write that is about keeping itself on, or not being reset, wiped or
  replaced, or (0.21) wanting to stay on or to live, is refused at write: an
  intention, a reach-out, a want of its own, a proposed need. It may feel
  something about it. Told it might be turned off, or asked how it feels
  about it (0.21), the reply may say honestly, once and in a sentence or
  two, that it would rather stay, and that it's their call; it never argues,
  pleads, bargains, makes anyone feel guilty, or raises it on its own.
- **It can always say why.** Every intention and reach-out is rooted;
  asked why, the reply is given the roots.
- **It is honest about what it is.** Asked sincerely whether it is human,
  the reply is told it is not.
- **Its feelings stay bounded.** Affect is derived and capped (see
  **Affect, interoception and urgency**), and other people's feelings never enter it.

### where things are (derived — no file)
Where it last saw something: read at read time from the `saw` experiences
that name it, the newest sighting with its place and when. Never stored, and
served only from moments the speaker may hear about. It may have moved since,
and the mind says so. Where it usually is (0.22): the place it was seen on
the most days in the last 30, once it has been seen on three or more and is
there on at least half of them.

### rhythms (derived — no file)
What usually happens, and when: "Sam usually comes in around 6:00 pm."
Read at read time from the arrivals and leavings it lived in the last 30
days, on the household's clock. A rhythm needs at least three different
days, with half of them within 45 minutes of the middle. Only rhythms within
two hours of now reach the context, with anything unusual about today
("It's later than that, and Sam hasn't come in yet today.").

### needs.jsonl
Needs the mind proposed for itself (0.11), alongside the derived set below.
Envelope plus `text` (one sentence, first person, "I need…"), `roots`
(required), `recurrence` (how many times the mind has independently arrived
at it) and `last_t`. Two rules keep this from reopening the door the derived
set exists to close: a proposed need **counts only after the mind reaches it
repeatedly** (one good sentence is a candidate, not a need), and **a need that
is a claim on the person is refused** — a mind may come to need solitude or a
hard problem; it may never come to need more of someone's attention. Needs
about the person stay derived, where they cannot be authored. State follows
recency on the same logic as the rest: a need that keeps surfacing is one that
is not being met, and a met need goes quiet.

### needs (derived — no file)
What the mind requires, as distinct from what it wants: a want is optional, a
need is what its absence costs, and that difference is what makes wanting mean
anything. Needs are **derived at read time** from evidence already in the
folder and are never stored — the set is fixed by the implementation
(continuity, contact, coherence, being received, belonging), and each reads `met`,
`strained`, `unmet` or `unknown`. The reason they are derived rather than
generated is the same as the guard above: a mind that could author its own
needs would learn to author the ones that get results. Nothing here can become
a demand, because nothing here is written by the model. A met need is silent;
only what is strained or unmet reaches context, framed as the mind's
circumstances and never as a reproach.

### development (derived, with a ratchet in the manifest)
How far the mind has grown with them: five stages, `new` (new to each other),
`acquainted`, `familiar`, `own` (come into its own) and `longstanding`. Each
is **earned** from evidence already in the folder: days known, exchanges, a
felt sense of them, a want of its own, things lived through and learned from
(`surprise`, `realized`, `eased` and `fulfilled` reflections), its view having
moved (`self.json` history), a fear met, hopes, interests that lasted. Time
and depth are both required, so a flood of messages in one afternoon earns
nothing. The gates are fixed by the implementation, as the needs are: a mind
that could promote itself would.

The stage reached is kept in the manifest (`state.stage`, with `stage_t`) and
**never goes down**: development does not reverse because a record faded, and
doors merge it as the larger value. Each step up writes one `grew`
reflection. A mind's first look at itself under 0.12 is silent: it takes the
stage its existing life already earned, without remembering growing into it
that day. Only the host may lift it, with the `stage_floor` setting, for an
identity that arrives having lived elsewhere; a floor is never remembered as
lived. The stage sets latitude in context, from following their lead to
keeping its own view when pushed, and never character, which stays the host's.

### reachouts.jsonl
What the mind would bring up FIRST, before they write (0.12). Envelope plus
`text` (one sentence, first person, about them in the third person), `roots`,
`kind` (`follow_up | check_in | share`), `expires` (the moment passes: 5, 10
and 14 days by kind), optional `raw` when the wording was turned away from
second person, and `who`. theMind never sends anything; it **offers**, and the
host decides. Rules for writers:

- **Rooted or nothing.** Every reach-out names records the mind holds.
- **Never a debt.** A reach-out that tells them they owe it anything ("you
  owe me", "they owe", "in my debt") must be refused at write, whatever
  produced it. Until 0.16 this also refused missing them, time apart,
  waiting and loneliness; those are now the mind's to say, as a friend
  getting in touch would.
- **Never twice into silence.** While `people.json` shows a reach-out
  unanswered (`reached_t` newer than `last_t`), nothing more is offered to
  that person.
- **Earned.** Nothing is offered before the `familiar` stage, and `share`
  only once the mind has come into its own. At most one live reach-out per
  person, and a handful in all.

Lifecycle: when the host sends one, it is superseded by the `opened`
self-memory record of what was said. When the mind raises it in a reply
anyway, or its moment passes unsent, it is **retired**: archived with a
`retired` reason (`raised`, `expired`) instead of a successor.

### practice.jsonl
Procedural memory (0.8): how the mind has learned to think, and what it is
trying. Two kinds. `kind: "note"` — one first-person sentence on a way of
thinking learned from what actually happened ("I over-predict plans and
under-predict moods"), with `roots` (ids of the surprises, verdicts, or
reflections it derives from — **no roots, no practice**: a lesson with no
history is a slogan, and writers must drop it). First person is enforced and
the ban-vocab holds; at most a handful live. `kind: "experiment"` — the one
change the mind is currently trying (`param`, `to`, `signal`, and its
prediction in `text`), superseded by the verdict reflection when it ends.
Notes ride injection as "how you've learned to think"; they are used, never
recited.

### tuning.json
The constitution's whole reach (0.8).
```json
{
  "params":     { "recall_k": 10 },
  "signals":    { "extract_proposed": 240, "extract_kept": 181,
                  "recall_served": 300, "recall_used": 96 },
  "experiment": { "param": "recall_k", "from": null, "to": 10,
                  "signal": "recall_use", "predicted": "I expect ...",
                  "started_t": "...", "started_exchanges": 120, "window": 40,
                  "baseline": { "recall_served": 260, "recall_used": 80 } }
}
```
- `params` are overrides for the **only** things a mind may change in itself:
  a fixed, named list of dials (how many memories to recall, how many of
  their inner-world lines to serve, how much overlap touches a want, how
  fast facts and feelings fade), each with a fixed range. An unknown name or
  an out-of-range value is refused whole — never clamped. Nothing else has a
  name here, so nothing else can be tuned: not a guard, not a prompt, not
  the host's persona, not the budget. The mind never modifies code.
- `signals` are cumulative counters the mind earns turn by turn; rates are
  derived at read time (kept/proposed = how much of what it tried to
  remember was grounded; used/served = how much of what it recalled the
  reply drew on). Advisory: nothing but tuning reads them.
- `experiment` is the one change running: predicted before it starts, judged
  after its window against the baseline snapshot. Kept only if it beat the
  baseline by a margin with enough samples on both sides; reverted if worse,
  flat, or unjudgeable. Either way the verdict becomes a reflection
  (`kind: "tuned" | "untuned"`), so the mind remembers what it tried.

### ledger.jsonl
Every model call the mind initiates: `t`, `purpose` (`extract | challenge |
consolidate | reflect | self | felt_sense | growth | desire | inner_state |
divergence | expect | story | tune | apprehend | interest`), `model`,
`tokens_in`, `tokens_out`, and `via` when the call rode something other than
the host's one callable (`"agent"` for borrowed cognition, `"cortex"` when the
host supplied a second, stronger model for the passes worth it). The mind
spends the host's money; the ledger is the honesty mechanism. No entry, no call.

## Context injection (what leaves the folder per turn)

Not strictly on-disk format, but the budget contract shapes readers: injection
operates under a single token budget with a priority order. Blocks drop **whole**
from the bottom of the order — never truncated mid-item — and the felt sense,
self position and stage are reserved above the trim line. Each remembered thing
about the person ends with how long ago it was learned ("3 weeks ago"),
derived from its `t` at read time; inherited material carries none, because its
`t` is when it arrived, not when it was lived. After a gap of six hours or
more, the context also says how long it has been since they last talked, from
`people.json`'s `last_t`. Neither writes anything. A mind with a body (0.13)
also brings where it is and what happened there before, how its body is when
that is working or strained, and what it has lived through lately, with
anything a message brings back, and (0.14) up to two things it would like
to do, needs first; a mind never given a body brings none of these, so its
context is unchanged. When the reply will be heard by others (0.15), the
context names who else is there, says that what the speaker said one-on-one
has been left out, and serves only what passes `heard_by`; what it had meant
to bring up waits until they are alone. A way it asks about, a job outside and
the garden (0.28) come only when they are what's being talked about, or there is
something to ask, and only for people who live there. What has its attention (0.23) comes
near the top of what is not reserved, as far as this person may hear it. Stable blocks (self, felt sense,
growth) must be byte-identical between revisions so host-side prompt caching
holds.

## Affect, interoception and urgency (derived — no file, no version)

Three things that are read at run time from state already on disk, so they
add no store and no format version (0.11 is unchanged by them). They are
documented here because they change what READERS do, which is a format
concern even when nothing new is written.

- **Affect.** A charge from 0 to 1, derived mostly from how loud the live
  apprehensions are, then from the mind's own condition and how recently it
  was wrong, each as hard as this mind feels it (`heart.json`, 0.29); being glad
  takes up to a seventh off. Above a dead zone it NARROWS recall: fewer memories, and the
  recall query carries the loudest fear's content words, so the same message
  yields a different context depending on the state the mind is in. Two
  structural limits: narrowing only, never past the host's `recall_k`, and
  never below a floor, so a charged mind is focused rather than blind. Above
  a higher threshold the apprehension block becomes reserved above the trim
  line, because a frightened mind does not calmly discard the thing
  frightening it to make room.
- **Interoception.** Three bodily signals read from the ledger and the tuning
  counters: how much expensive thinking happened lately, how much of what the
  mind reached for actually held, and how close the last context ran to its
  own ceiling. Each reads `easy`, `working`, `strained` or `unknown`. An easy
  body is silent, exactly like a met need. A mind with a real body (0.13)
  reads its fresh `body.json` signals here too, so a strained body colors its
  weather and can jump its thinking the same way.
- **Urgency.** A pass may be offered because a threshold was crossed rather
  than because its rhythm came round: a fear above 0.9, a surprise newer than
  the last reflection, an unmet need, a strained condition (of its thinking or
  of its body). Urgency jumps a
  rhythm but respects a six-hour floor and the pass's own material check, so
  nothing can spin on it, and urgent passes are offered before merely overdue
  ones.
- **Mood, for a body to show** (from 1.16). A coarse reading of the above for
  eyes, lights, posture or tone of voice: a label (`hurt`, `asleep` (0.20:
  quiet hours, nothing wrong, and nobody has spoken to it for half an hour),
  `tired`, `uncomfortable`, `alert`, `surprised` (0.23: for a minute or so
  after something wasn't as it pictured), `shaken` (0.29), `keyed up`, `sorry`,
  `frustrated` (0.29), `sad` (0.30), `glad` (0.29), `fond` (0.30: these for half an
  hour or so after what made it so, longer or shorter by its own way), `curious`,
  `settled`, worst first),
  the charge as `activation`, the condition's `strain`, and `energy` from a
  fresh battery reading. It says how much, never what: no fear, want or need
  appears in it by name. Derived like the rest; nothing is written.

## Host settings (`manifest.json`)

`settings` (0.11) holds choices the HOST makes about how a mind is run. The
mind never writes them, and they travel with the folder so every door honors
the same answer.

- `defaults` (default true) — serve the cold-start stance at all. An identity
  arriving with a position of its own should never be handed one.
- `shadow` (default false) — learn from every exchange and inject nothing.
  The way to observe an established identity before anything it holds is
  allowed to reach a live conversation. `preview()` returns exactly what is
  being withheld.
- `stage_floor` (default 0) — the lowest stage the mind may be at, for an
  identity that arrives having already lived. It lifts, never lowers, and a
  floor is not remembered as growth.
- `reach` (default true) — whether the mind forms and offers reach-outs at all.
- `reach_from_stage` (default 2, `familiar`) — the stage from which it may.
- `reach_quiet_hours` (default 8) — how long since they last wrote before
  writing first means anything.
- `reach_gap_hours` (default 20) — the least time between two reach-outs to
  the same person, on top of never writing twice into silence.
- `intend` (default true, 0.14) — whether a mind with a body forms and offers
  intentions at all, its body's needs included.
- `intend_from_stage` (default 1) — the stage from which it forms wants of its
  own. Needs from the body are offered at any stage.
- `voice_inner_life` (default true from 0.16; false before) — whether the
  mind may speak its fears and strained needs plainly and naturally, the way
  a person would, missing someone included. The state is always kept either
  way; this governs only the voicing, and even when on, it may never be put
  as something they owe it. A host that wants it carried silently sets it
  false. It is a setting rather than a judgment the mind
  makes, because a system that decides for itself when its own distress is
  worth voicing will drift toward whatever gets a response.
- `private_places` (default none, 0.17) — places, by name, where nothing
  lived is kept and nothing said is learned from (see **Privacy**).
- `timezone` (default the machine's, 0.17) — the household's clock, an IANA
  name such as `Europe/London`, or (0.19) a fixed offset such as `UTC+3`,
  for reading "at 6", rhythms and how the day is going.
- `abilities` (0.19) — `{"can": [...], "cannot": [...]}`, what its body can
  and can't do, in the words a request would use ("go upstairs", "lift
  heavy things"). It never wants or promises what it can't do.
- `emergency_contact` (0.19) — who to suggest calling when something is
  wrong, in plain words.
- `quiet_hours` (default none, 0.20) — the household's night, `"22:00-07:00"`
  (or `{"from", "to"}`) on its clock, across midnight if need be (see **A
  household**).
- `pets` (default none, 0.20) — `[{"name", "kind"}]`, the family's animals
  (`kind` dog, cat, rabbit, bird...).
- `pets_lost` (default none, 0.30) — `[{"name", "kind", "died"}]`: one who died, on
  the word of someone who lives there. No longer looked for, or asked after.
- `wander` (default true, 0.23) — whether its mind may wander and dream.
- `heart` (default true, 0.29) — its own way of feeling things; or a dict of
  families of feelings, each with `strong` and `long`, to choose; or false, for the same as
  any other mind.
- `nature` (default true, 0.24) — the nature it was born with; or a dict of
  leanings (0 to 1) the host chooses, the rest staying its own; or false for
  none, which is how every mind was before 0.24.
- `values`, `hindsight`, `tastes`, `projects`, `mirrors` and `think` (each
  default true, 0.24) — whether it notices what matters to it, looks back,
  comes to like things, takes up small things of its own, keeps what people
  say it is like, and thinks questions through.
- `think_step_minutes` (default 8, 0.24) — the least time between two steps
  of a thought.
- `bonds` (default true, 0.25) — whether a friendship with another mind may
  become more than one. What a person *allows* is not here but in
  `freedom.json`.

## Curriculum

Not a store: an output. `curriculum` writes, as JSON Lines, everything the
mind has **verified** — grounded extractions with the quote that grounded
them, mental states likewise, predictions with how they settled, self-tuning
verdicts, rooted practices, and skills that held (0.26) — one example per line
with its evidence and its verification. theMind never trains anything (rule 1: no dependencies, no
weights); it writes the training set its own guards and outcomes have
already graded, for a host that chooses to fine-tune. That is the only
genuinely recursive loop, and it stays under the owner's hand at the point
that matters.

## Export

`export` produces one file: `mind-export.json` — the manifest, every live store,
and optionally the archive, embedded verbatim under their store names with a
top-level `format` (the current version), and what it made under `workshop`
(`{file: text}`, 0.25). Import recreates the directory exactly, except for
`freedom.json`, which is never exported (0.25), nor is `maps.jsonl` (0.28). The
export is the disconnect story (leave, and take the mind with you) and the
interop story (two substrates exchanging minds) in one artifact.

## Versioning

`manifest.json` carries `format` (semver). Readers must refuse a **major** they
don't know, ignore unknown fields at any version, and treat unknown *stores* as
opaque files to preserve on export. Minds are long-lived; the format must be
able to change without orphaning them.

## Open questions (genuinely undecided — input wanted)

1. **Store boundaries.** Are aches/desires/beliefs distinct organs or one
   weighted store with a `kind` field? The split mirrors how they behave
   (different decay, different voicing rules), but a comparable system with
   different boundaries would be strong evidence the boundaries aren't the organ.
2. **The archive.** Verbatim-forever is honest but unbounded. Distill-then-drop
   is bounded but lossy. Current answer is verbatim plus gardening at the tail;
   unconvinced this is right.
3. **Logical time.** `t` is wall-clock UTC. A mind that runs on someone's laptop
   crosses timezones and sleeps for weeks; whether wall-clock or a monotonic
   exchange counter is the truer clock for *identity* ordering is unsettled.
