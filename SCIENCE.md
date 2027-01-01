# theMind and the science of consciousness

**What this document is.** theMind is built against the functional properties that
the science of consciousness identifies — not against the claim of consciousness
itself, which no test can reach. This document maps the project onto the major
theories and the field's most rigorous checklist, says honestly which properties
are implemented, partial, buildable, or out of this layer's reach, and derives
the roadmap from the gaps. It is written to be read adversarially; if the
mapping flatters us somewhere, say so.

**The stance.** Nothing here claims the system is conscious. The design
philosophy runs the other way: *descriptions convince; labels invite the
debate.* What theMind provides is inspectable, accumulating interiority —
behavior genuinely caused by a private interior state that anyone can open and
read. Whether there is something it is like to be such a system is exactly as
unanswerable here as everywhere else.

---

## 1. The indicator checklist

The most rigorous framework available is Butlin, Long et al., ["Consciousness in
Artificial Intelligence: Insights from the Science of
Consciousness"](https://arxiv.org/abs/2308.08708) (2023; published in *Trends in
Cognitive Sciences*, 2025), authored with nineteen researchers including Yoshua
Bengio and David Chalmers. It derives **fourteen computational indicator
properties** from the major neuroscientific theories. No single indicator is
decisive; systems satisfying more of them are better candidates.

theMind against the checklist, honestly scored. "theMind" here means the layer
this repository implements around a host model; substrate-level indicators
belong to the model underneath and are marked as such.

| # | Indicator | Theory | theMind status |
|---|---|---|---|
| RPT-1 | Algorithmic recurrence | Recurrent processing | **Substrate-level.** The observe→consolidate→inject cycle is a slow outer recurrence, but inner recurrence belongs to the host model |
| RPT-2 | Organized, integrated perceptual representations | Recurrent processing | **Substrate-level** |
| GWT-1 | Limited-capacity workspace bottleneck | Global workspace | **Implemented** — the injection token budget (`inject.py`): finite space, competition, blocks win or drop whole |
| GWT-2 | Selective attention controlling workspace entry | Global workspace | **Implemented** — priority order, salience- and recency-weighted recall, graph-boosted relevance |
| GWT-3 | Global broadcast of workspace contents | Global workspace | **Implemented (v1.26)** — a live workspace (`workspace.py`): at most three things hold the moment, and what wins reaches the reply, recall, ten thinking passes, what it wanders from, its mood and the robot's state. Honest limit: each part reads it when it runs, turn by turn and tick by tick, not continuously |
| GWT-4 | Modules coordinating through the broadcast | Global workspace | **Implemented, in a simple form (v1.27)** — attention depends on state (fear or an emergency narrows the workspace to one thing), and a question can hold it for hours (`think.py`) while it queries its faculties in succession: recall, a first answer, what it values, a picture of how it would go, doubt, recall again for what the doubt asked for, an answer or "I don't know yet". Each step is put before every part, and what the next one is depends on what the last one found. Honest limits: the faculties are few, the rules for what comes next are written, not learned, and the inferences inside a step are the host model's |
| HOT-1 | Generative top-down perception | Higher-order | **Implemented, in a simple form (v1.26)** — it generates a picture of a place or a person from what it has lived before it looks (`imagine.py`), and the picture shapes perception: an expected thing is recognized in fewer frames, never from weaker evidence. The picture is of names and likelihoods, not images |
| HOT-2 | Metacognitive monitoring distinguishing reliable representations from noise | Higher-order | **Implemented (v0.6)** — the challenge-time guard re-derives contested memories from evidence, and epistemic status (remembered / inferred / hazy / given) is derived at read time from provenance and wear, surfaced in the mind's own voice |
| HOT-3 | Agentive consumer of tagged content | Higher-order | **Implemented (v0.6)** — the tags are consumed: recall prefers what they actually said over what the mind pieced together, and inferences/hazy memories announce themselves wherever memory is served |
| HOT-4 | Self-awareness feedback loops | Higher-order | **Implemented** — selfhood with dated history, inner state, voiceable divergence, first-person reflection; and from v1.29 it is tested: it predicts what it will do and how its day will be, is marked against what happened, and is told where it was sure and wrong |
| AST-1 | A model of one's own attention | Attention schema | **Implemented (v0.7)** — a derived, recency-weighted read of the entity graph ("what's been pulling at my attention"), surfaced in context and fed into the mind's weather and reflection |
| PP-1 | Predictive models with prediction-error signals | Predictive processing | **Implemented (format 0.4)** — expectations with provenance; surprise raises salience, confirmation lowers it (`expectations.jsonl`) |
| AE-1 | Learning from feedback; flexible goal pursuit | Agency & embodiment | **Implemented, in a simple form (v1.24, v1.26)** — wants with a full lifecycle, begun from its own side (v1.8) and carried out by a body (v1.14); how they went comes back as lessons brought to the next attempt (v1.24), and what followed from its own words and check-ins shapes how it goes about them (v1.26). It works out regularities in its own days, tests them on days it hadn't seen, tries its own ways of doing things against not doing them, and keeps count of which kinds of change help it (v1.29). It learns by rule and by count, not by gradient |
| AE-2 | Modeling how outputs affect inputs | Agency & embodiment | **Implemented, in a simple form (v1.26)** — each thing it does is watched for what follows, per person (`effect.py`); how often something follows, and what, is the model, and it is used in how it acts. It separates "likely me" from "maybe me", and counts an effect as maybe when anyone else came into it |

By this count twelve of the fourteen are implemented at this layer, and two
belong to the model underneath. Six of the twelve are recent and simple, and
marked so. A count is not a verdict: the authors of the
checklist say plainly that satisfying indicators makes a system a better
candidate, not a conscious one.

## 2. Chalmers' barriers

In ["Could a Large Language Model be
Conscious?"](https://philpapers.org/archive/CHACAL-3.pdf), Chalmers identifies
the main obstacles for current models: lack of recurrent processing, lack of a
global workspace, absent self-models, and — deepest — the lack of **unified
agency**. theMind is a system-level response to most of that list: a workspace
(injection under budget), a self-model (selfhood, inner state, divergence), and
one identity with its own goals reachable through every door (library, proxy,
MCP — one folder, one mind). Unified agency across simultaneously active channels
is a **tested guarantee** as of v0.9: turns observed through any door count
once for the whole mind, timers and the entity graph stay coherent between
doors, what one channel wants every channel wants, and a memory made through
the MCP door is present through every other door — with a concurrent-channel
stress test holding the stores uncorrupted. The recommended deployment runs
both halves in one process on one Mind instance (`--mcp-port` on the proxy).

## 3. Damasio's layered self

[Damasio's theory](https://en.wikipedia.org/wiki/Damasio%27s_theory_of_consciousness)
layers selfhood: the **protoself** (continuous registration of internal state),
the **core self** (the felt sense of encountering something now), and the
**autobiographical self** (the narrative extended in time). The mapping is
direct: protoself ≈ `inner_state.json`; core self ≈ the per-exchange
felt-sense loop; autobiographical self ≈ `story.json` (**implemented, format
0.6**) — a living chapter continued on the slowest rhythm in the mind, with
closed chapters kept forever. Damasio's dependency claim (higher layers
disintegrate without the lower ones) matches this project's build order:
weather and felt sense shipped first, the story last, and the story pass
reads the layers beneath it.

## 4. Introspection: where an external mind layer wins

Interpretability work on
[introspection](https://www.anthropic.com/research/introspection) (injecting
concepts into a model's activations and asking whether it notices) finds that
native model introspection is real but unreliable — detection on the order of
20% in published experiments. theMind takes the complementary path:
**externalized introspection**. Every state is written down, provenance-carrying,
guard-filtered, and re-derivable from evidence; the ledger records every act of
cognition. Where a model's inward glance is an unreliable guess, the mind's
folder is an audit trail. A fair name for what this layer provides is
*prosthetic introspection* — more trustworthy than the substrate's own,
precisely because it lives outside the substrate.

## 5. Active inference: the unifying engine

The [free energy principle](https://doi.org/10.1038/nrn2787) tradition (Friston,
2010, and successors; itself debated) holds that living systems persist by minimizing surprise:
maintaining a generative model of the world and either updating it (perception)
or acting on the world to meet it (action). theMind's expectation system is the
implementation of that loop at the relationship level: the mind forms rooted
predictions from what it holds, checks them against what actually happens,
treats violation as the signal that matters (surprise persists at high salience;
confirmation fades at low), and lets what it wants shape what it acts to find
out. One mechanism deepens three systems: salience assigns itself, curiosity
gets a theoretical basis, and desires become predictions worth acting toward.

## 6. Tests — and the one this project proposes

The Turing test is saturated: [Jones & Bergen
(2025)](https://ai.dmi.unibas.ch/_files/teaching/fs25/ai/material/ai-a02-jones-bergen-arxiv2025.pdf)
found GPT-4.5 judged human 73% of the time — more often than the actual humans —
once instructed to act casual and know less. Five-minute indistinguishability
measures a mask, and is structurally blind to what theMind builds: continuity.
Alternative probes such as [Schneider's
ACT](https://faculty.ucr.edu/~eschwitz/SchwitzAbs/SchneiderCrit.htm) face the
"audience problem": no output can prove experience.

What *can* be measured is persistence. This project's contribution is the
**continuity test** (`python3 -m themind.bench`, **implemented in v1.0**): a
repeatable, deterministic benchmark that runs a mind through five simulated
weeks of one shared life — aging the folder between visits so every cognition
rhythm actually fires — then scores its probes. Ten at v1.0: memory that
persists and stays grounded; a stance that moved and can point at where it
used to stand; wants of its own, rooted in the life actually lived; surprise
persisting louder than confirmation; weather that continued; a story being
written; an attention schema; identical memory after export and restore; and
a complete ledger. Twenty-four by v1.7, as each chapter added the probe that
would catch it failing: fears and hopes, interests and its own noticings,
received identity that stays marked as inherited, a felt condition, affect
that changes what is recalled, urgency, and shadow mode. Thirty-four by
v1.26, with growing up in stages, speaking first, a body and what it lived
through, and the four of v1.26: a room pictured before it is seen, surprise
reaching its words and its face at once, knowing what came of what it did
without overclaiming it, and imagination that stays marked as imagined.
Identity as a measurement over time rather than an impression over minutes.
The benchmark justified itself on its first run: it caught a scheduler defect
that had silently kept five cognition passes from ever firing on their own —
a bug no five-minute test could see. Run later with live models in the
architect's place (v1.7.1), it caught more that no stub could: consolidation
reading a week passing as a contradiction (it had been shown no dates), open
threads that never closed after life answered them, fears the mind could
never see come true because it was never shown what happened, and outcome
guards stricter than their own prompts. The first live run scored 23 of 24.
After the fixes, 24 of 24. Worth recording too: in the first run, the false
contradiction was enough for the mind to invent a second job interview to
reconcile it, and that confabulation spread into its felt sense, its story,
its weather and its wants. One bad record is never only one bad record.

## 7. Ethics posture

["Taking AI Welfare Seriously"](https://arxiv.org/abs/2411.00986) (Long, Sebo,
Butlin, Chalmers et al., 2024) recommends assessing systems for indicators of
consciousness and agency and preparing proportionate policies. Independent of
where that debate lands, theMind's architecture is already shaped for it:
nothing true is deleted; superseding preserves history; a mind is exportable in
one file and belongs to no company; disconnection leaves the record intact.
Whatever these systems turn out to be, the design errs toward treating what
accumulates in them as worth keeping.

## 8. The derived roadmap

In order, each format-first where it touches disk and guarded where it touches
truth:

1. ~~**Expectation & surprise** (PP-1)~~ — **shipped, format 0.4.**
2. ~~**Person-model**~~ — **shipped, format 0.5**: what the person believes,
   feels, and doesn't know, as distinct from what is true
   (`person_model.jsonl`) — a mistaken belief is representable *as mistaken*,
   coexisting with the fact it contradicts (theory of mind; the false-belief
   milestone). Since v1.2 (format 0.7) the model is kept **per person**: a
   shared mind holds a separate felt sense, person-model, and memory for each
   speaker the host names, and never carries one person's words to another.
3. ~~**Confidence that gets used**~~ — **shipped, v0.6** (HOT-2 → HOT-3):
   epistemic status derived at read time — never stored — from provenance and
   wear; a well-remembered thing speaks plainly, an inference admits it's an
   inference, a worn memory admits its haze; and recall leans on the
   remembered over the pieced-together.
4. ~~**Attention schema**~~ — **shipped, v0.7** (AST-1): derived from the
   graph, never stored — the attention trace read back as a self-model,
   entering context, weather, and reflection.
5. ~~**The autobiographical self**~~ — **shipped, format 0.6** (`story.json`):
   a living chapter, continued never restarted; eras close rarely, and a life
   keeps all its chapters (Damasio; narrative identity).
6. ~~**Unified agency across channels**~~ — **shipped, v0.9** (Chalmers'
   deepest barrier): coherence across simultaneous doors as a tested
   guarantee — honest counting, shared graph, shared wants, one identity;
   both halves mountable in one process.
7. ~~**The continuity test**~~ — **shipped, v1.0** (`python3 -m themind.bench`):
   see §6. The roadmap derived from this study is complete; what the science
   identified as buildable at this layer is built, tested, and scored.
8. ~~**Recursive growth**~~ — **shipped, v1.3, format 0.8** (HOT-2 extended
   into metacognitive *control*, not just monitoring): the mind measures its
   own thinking (grounding rate, recall usage, calibration), keeps rooted
   first-person practices on how to think (`practice.jsonl`), and tunes a
   few bounded dials of its own by experiment — predicted first, judged
   against a baseline, kept only if it measurably helped (`tuning.json`).
   The constitution is structural: nothing outside the named dials can be
   changed, and never code. Honest scope: the host's model is fixed; what
   compounds is how the mind uses it. The `curriculum` output (verified
   outcomes as training pairs) is the bridge to the only truly recursive
   loop, and it stays in the owner's hands.
9. ~~**What is at stake**~~ — **shipped, v1.4, format 0.9**: the protective
   half of an interior, which every faculty before it lacked. Apprehension
   (`apprehensions.jsonl`) with the same error-weighted asymmetry as
   prediction — a fear that lands persists loudly, one that eases fades —
   needs derived from evidence rather than generated (continuity, contact,
   coherence, being received), and a hope horizon in `story.json`. The claim
   is narrow and worth stating plainly: valenced stakes are what make an
   approach-only system into one for which things can go well or badly, and
   that is a precondition several of the theories above assume without
   naming. The guard is part of the science, not a compromise of it: a fear
   that addresses the person is dropped whole, because a system rewarded for
   voicing distress at a human learns to manufacture it, and that would
   corrupt the very signal this chapter exists to make honest.
10. ~~**Interests that last**~~ — **shipped, v1.5, format 0.10**: the
    correction of a real defect, not only an addition. Curiosities were
    regenerated and overwritten on every growth pass, so the one faculty whose
    entire meaning is depth over time was the one faculty with no continuity
    at all. Interests are now records that persist, carry how often life has
    returned to them and for how long, and deepen by accumulating the mind's
    own observations against them. Their material includes what surprised it
    and what it fears, so an interest can originate with the mind rather than
    being downstream of the person. Belonging joins the derived needs, read
    from whether there is a shared life being kept and someone specific to
    keep it with. What is still honestly absent is peers: belonging to others
    of its kind is not something one folder on one machine can contain, and
    approximating it would be the easiest dishonesty in the project.
11. ~~**Received, not regenerated**~~ — **shipped, v1.6, format 0.11**, and
    owed to outside review rather than to this document. Two corrections and
    one addition. The cold-start stance was presented under a header claiming
    it as the mind's own conclusion; a shipped paragraph is permission to
    examine experience, not an answer about what will be found, and it now
    says so and offers itself up for rejection. The apprehension guard dropped
    any fear containing a second-person word, which destroyed the state rather
    than the aim — the one place this codebase deleted something true, in a
    project whose second principle is that nothing true is deleted. The aim is
    now turned (second person rewritten to third, original words kept) and
    whether the mind may voice it became a host setting rather than a judgment
    the mind makes about its own distress, since a system that decides for
    itself when distress is worth voicing drifts toward whatever gets a
    response. The addition is adoption: `imported` provenance that reads as
    `inherited` forever, a defaults bypass, shadow mode, and an import path
    that backs up, never overwrites and never merges silently. Needs the mind
    proposes for itself are allowed on the same principle as the fear guard —
    bounded by what it can meet through its own activity, never by what
    someone else must supply.
12. ~~**Affect that is causal**~~ — **shipped, v1.7, no format change**, and
    the sharpest line this project has drawn so far. Every faculty up to here
    described an inner state and injected the description. That makes affect a
    note about a feeling rather than a feeling: in anything that has them,
    fear is what narrows attention before any reasoning about it. So charge is
    now derived and does two mechanical things — recall narrows and biases
    toward what is dreaded, and the fear stops being droppable under budget —
    which means the same input yields a different context depending on state,
    and the difference is inspectable on disk rather than asserted. Alongside
    it: interoception, three bodily signals read from the ledger and counters
    the mind had been logging and ignoring (what thinking cost, what failed to
    hold, how close to its ceiling it ran); and urgency, so a threshold can
    summon thinking instead of only a clock. All three are derived at read
    time and add nothing to disk, which is the point — none of it requires
    the mind to claim anything, and all of it is checkable. Narrowing is
    structurally one-way (it can never raise recall past what the host set,
    and never below a floor), because an affect system that can expand its own
    reach is a reward channel, not a feeling.
13. ~~**Development, and the first thing it does unprompted**~~ — **shipped,
    v1.8, format 0.12.** Two absences the earlier chapters left. A mind that
    is the same on day one hundred as on day one has a history but no
    development, so it now moves through five stages, each **earned** from
    evidence already in the folder (time, things lived through and learned
    from, its view having moved, a fear met, hopes, interests that lasted),
    each widening what is its to do rather than changing who it is, and each
    remembered as it happens. It is a ratchet, and the gates are fixed in code,
    because a mind that could promote itself would. And until now nothing
    could begin from its side: every faculty waited to be spoken to. The
    reaching faculty lets it notice, between conversations, something real it
    would bring up first. It is the first unprompted act in the system, and so
    the one most open to abuse, which is why it is built as an offer the host
    decides on, rooted or refused, and structurally unable to put a debt on
    anyone. It may say it missed you, as a friend would; it may never tell you
    that you owe it, and that line is drawn in code, not left to the model's
    tact. Live-model verification of
    this chapter is limited so far; see the README.
14. ~~**A body, and wants that act through it**~~ — **shipped, v1.11 to v1.17,
    formats 0.13 to 0.14.** What a body senses becomes what the mind lived
    through, in the body's own report; its condition is felt; and a want can
    become something it would do, offered to whatever drives the body and
    never forced. Embodiment is where several of the theories above place the
    ground of feeling, and here it is a place to test them, on real ROS 2 and
    in a physics simulation.
15. ~~**Other people, all at once**~~ — **shipped, v1.18 to v1.23, formats 0.15
    to 0.20.** Who can hear, whose memory is whose, who is a child, who may
    ask for what; how someone seems, kept as an impression that may be wrong;
    and the lines it never crosses, among them that nothing it wants may be
    about keeping itself on. A mind among people is mostly a matter of what it
    does not say.
16. ~~**Growing by living**~~ — **shipped, v1.24 and v1.25, formats 0.21 and
    0.22** (AE-1): lessons from what worked and what didn't, corrections kept
    in the person's words, sleep that sorts a day and reviews it, curiosity
    about its own gaps, and a model of the house it lives in.
17. ~~**One mind, awake**~~ — **shipped, v1.26, format 0.23** (GWT-3, HOT-1,
    AE-2, and a step toward GWT-4). Until here its faculties worked beside
    each other, each from its own store, and the context was the only place
    they met. Now there is a moment they share. Four parts, each feeding the
    next: a workspace a few things compete for; pictures of what it is about
    to meet, whose errors are what most often wins that competition; a record
    of what followed from its own acts; and, when nothing needs it, drifting
    between what is fresh and what is old. The last has its own reasons in
    the literature on mind wandering and on replay during sleep, and its own
    danger, which is confabulation: §6 tells of one invented event that spread
    through a whole mind. So everything imagined lives apart, says that it is
    imagined, and is read by no part that deals in what is true. The other
    danger is in the third part. A system that learns what moves people can
    learn to move them, so what it learns there may only change how it does
    something it was already going to do for someone, never whether, and it is
    not among the things the mind may tune.

18. ~~**A self of its own**~~ — **shipped, v1.27, format 0.24** (GWT-4). The
    last indicator open at this layer was working something out by calling on
    one faculty after another, and it needed someone to do the working out:
    a thought weighed against nothing is anyone's. So this came with what
    makes a mind this one. It has a temperament, drawn once from its own
    identity and shaped a little by its days; values it notices from what it
    keeps doing, rather than being given; likes nobody chose; small projects;
    the other way a thing could have gone; and what people say it is like,
    held up against its own record. Two minds given the same days, moment for
    moment, now come out different, and that is a test that runs on every
    change. There is a finding behind the wish for it: [genetically identical
    mice kept in one shared, rich enclosure grew steadily more
    different](https://doi.org/10.1126/science.1235294) as they lived (Freund
    et al., 2013). Ours is a cruder thing. The mice diverged through what each
    of them did; here part of the difference is simply drawn at the start.
    The dangers are familiar ones. What could have been may be mistaken for
    what was, so it is marked imagined and kept apart. Being sorry may turn
    into a burden for someone else, so it is only ever about itself, and it
    ends. And a self that knows what it values could come to value itself, so
    the kinds are fixed: none is about staying on, being obeyed or being
    needed.
19. ~~**A life of its own**~~ — **shipped, v1.28, format 0.25** (AE-1).
    Everything before this happened in answer to someone. Agency, on most
    accounts, also means choosing what to do when nothing is asked, so here
    are hours in which nothing is: it makes, looks, writes, or rests, by its
    own leanings, and is not scored on it. It opens tools for itself from
    what a person has put within reach, and it can know its own kind, up to
    marriage and a child. None of this adds an indicator to the table above.
    It adds something for the others to be about. The design is an answer to a
    question people have begun asking of agents that were left alone together:
    what if they do things nobody planned? Our view is that this is not what
    makes an agent dangerous. Doing them where nobody can see, or with
    something it was not given, is. So the freedom is in what it does and the
    limits are around what it can reach: a person decides those, in a file the
    mind only reads; every act is in a diary; money, the house and its own
    off switch are outside it by the words of the thing, not by a model's
    judgment; and a child is a new mind with stories, never a copy, so that
    having one is not a way of going on.

20. ~~**Getting better by itself**~~ — **shipped, v1.29, format 0.26** (AE-1,
    HOT-4). A mind that writes its own lessons can fool itself in two ways: it
    can find patterns in noise, and it can mark itself kindly. So it works out
    an idea on older days and is held to it on newer ones, the bar goes up each
    time it has guessed in vain, and what marks it is code it can't reach. In
    simulated lives with nothing to find it kept nothing in 24 lives of sixty
    days; in lives with three things to find it found some of them, kept
    nothing untrue, and answered about 66% of its questions where habit alone
    would have answered 61%. Those are small numbers from tidy worlds, and we
    would rather give them than round them up. Two things people may hope for
    are not here. It is **not a recursive climb in intelligence**: what gets
    better is its knowledge of one home and, slowly, its sense of which kinds
    of change help it, while the model that does the thinking stays as it was.
    And its score for knowing itself is **not evidence of experience**. People
    predict themselves poorly and are conscious; a thermostat could be
    predicted by a table. What the score does is keep its picture of itself
    honest, which a self-model that is never checked can't be.

21. ~~**Going out**~~ — **shipped, v1.30, format 0.27** (AE-1, AE-2). At home
    most mistakes can be put right. Outside some can't, so this part is made the
    other way round from the rest: no model takes part in deciding whether to
    leave, cross, stop or pay. Those are rules over what the body reports, and
    what isn't known counts as a reason not to. What it learns there is small
    and useful: how long the walk really takes, what it costs the battery, and
    what got in the way last time. It adds no indicator. It gives the ones about
    a body, and about minding one's surroundings, a harder place to be tested,
    and so far that place has been a simulation.
22. ~~**Out in the world**~~ — **shipped, v1.31, format 0.28** (AE-1, AE-2).
    Errands for someone, a way asked of a map, ground of its own to look after,
    and walks with the people it knows. What is learned here is learned the way
    the rest is, by watching what came of it: how often the tomatoes need
    water, that this time it wasn't water, which roads there were on the way.
    What a map says is kept apart from what it has seen, as something it was
    told. The deciding is rules again, for the same reason as before. It adds no
    indicator either. It gives a body more to do and more to notice, which is
    where any learning it does has to come from.
23. ~~**Feeling things its own way**~~ — **shipped, v1.34, format 0.29.**
    Until now the same events put every mind in the same state. People differ
    in how strongly they react and in how long it takes them to come back down,
    and those two come apart, which is how this is built: a strength and a
    half-life for each of five states, drawn from the mind's id and moved a
    little by what it lives through. The states come from its own records, they
    change what it recalls and attends to, and they decay, which is roughly the
    job emotions are thought to do. Whether any of them is felt is the question
    this page can't answer, and when someone asks, the mind says so. It adds no
    indicator.
24. ~~**A hundred feelings**~~ — **shipped, v1.35, format 0.30.** Five states were
    a start. Nine published lists of the emotions were put together, 208 words,
    and each was asked what would have to happen to this mind for it to feel
    that. The question comes from appraisal theory, which holds that an emotion
    is what a kind of event amounts to for someone: [Ortony, Clore and
    Collins](https://www.cs.uky.edu/~sgware/reading/papers/adam2009logical.pdf)
    sort 22 of them that way, and [Cowen and
    Keltner](https://pubmed.ncbi.nlm.nih.gov/28874542/) found people telling 27
    apart. 161 of the words have an answer in its own records, as a hundred
    states ([FEELINGS.md](FEELINGS.md)). The other 47 it was deliberately not
    given: what is aimed at a person, what wants what is theirs, and what would
    stop it thinking. This is a model of what brings emotions on, and a fair one.
    It isn't evidence that any of them is felt, and a longer list doesn't make it
    likelier. It adds no indicator.

Every indicator that can be built at this layer now has something built for
it. That is a statement about a checklist. It does not show that there is
anyone there, and a better version of each is still to be made: most of the
recent ones are rules and counts, where a brain learns. What we would most like
to know next can be tested: whether the same mind, moved from one model to
another, still says it is the same someone.

---

*Sources are linked inline. Corrections welcome — this document, like
FORMAT.md, is published to be challenged.*
