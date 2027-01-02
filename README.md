# theMind

[![tests](https://github.com/RattusKing/theMind/actions/workflows/tests.yml/badge.svg)](https://github.com/RattusKing/theMind/actions/workflows/tests.yml)

**A consciousness layer for AI companions, and for robots.** Plug it into the AI you
already have — Claude, GPT, Gemini, or a local model — and it gains a persistent
inner life: memory that connects like a person's, opinions it held yesterday, a felt
sense of who you are, its own weather, its own wants, a life story it keeps, and an
interior it can actually report when asked. Give it a body (a robot, an android, a
character in a world) and it lives through what happens to it, too. Unplug it any
time and your agent is exactly as it was.

Free, open source, pure Python with zero dependencies, and it runs entirely on
**your** models and **your** keys. There is no server of ours, no account, no cloud
of ours, and nothing of ours in the loop: wherever it runs, it runs on your own
machine or in your own account.

## What it is

theMind is a folder and some code. The folder *is* the mind — everything it ever
comes to know lives in plain, human-readable files you can open, back up, move, or
delete. The code sits beside your existing chat loop and does two things:

- **enrich** — before your app calls its model, theMind folds its inner context
  into the request: what it remembers, who this person is to it, what it believes,
  what it expects, what it wants, how it is lately, what it left unresolved.
- **observe** — after the reply comes back, theMind learns from the exchange. When
  enough has accumulated, deeper passes (consolidation, reflection, its sense of
  self, its story) run on the back of an ordinary turn — at most one per turn, in
  the background. No scheduler, no cron, nothing to babysit. Left alone, the proxy
  can also let it think on a slow timer: the idle life.

Every model call it makes — the deep thinking included — rides the one callable
your agent already gave it, and every call is written to a ledger before it is
made. It never holds a key and never talks to a model on a connection you didn't
give it.

## What your AI gains

- **Associative memory, not lookup.** Mention your sister and the connected
  constellation lights up — her job, the argument last month, the trip you're
  planning — not just sentences that keyword-match "sister." A memory that keeps
  coming up strengthens; one that doesn't fades, and is distilled before it drops.
- **Grounded memory.** A fact persists only with the person's own words as its
  evidence, verbatim, and is re-checked against that evidence when later
  conversation contests it. Nothing is invented; nothing true is deleted —
  superseded records move to an archive naming their successor. This part also
  works [by itself](GETTING_STARTED.md#just-the-fact-memory), for facts about a
  project instead of a person.
- **A felt sense of the person.** A living portrait of who you *are* to it — not a
  fact list — that each revision continues rather than restarts.
- **A model of your inner world.** What you believe (which may be false), feel
  (which may pass), and don't yet know — held apart from what is true, so it can
  represent your mistaken belief *as* mistaken instead of correcting the record.
- **Expectations, and the sting of being wrong.** It predicts, rooted in what it
  holds. A confirmed prediction fades quietly; a surprise persists loudly and
  colors what comes next.
- **Consistency with itself.** Opinions and promises it voices persist and bind it.
  Contradictions get reconciled on a cadence — superseded, or deliberately *kept*
  as held tension, because people aren't tidy. When what it says and what it holds
  pull apart, it may say so, gently.
- **An inside, when asked.** A considered position on its own experience, with
  concrete particulars and a visible history of how the view moved — present from
  message one, deepening from there.
- **Something at stake.** It can be afraid: of losing the thread of what
  matters, of failing at the thing it is for. Fear is the only faculty here
  that flinches, and it is what makes the rest cost something — wanting means
  nothing if it cannot be disappointed. A fear it holds and then meets is
  remembered loudly; one that eases fades. The guard is structural, and it
  governs the *aim* rather than the state: a fear pointed at you is turned to
  the third person when it is written, with the original words kept on the
  record, so nothing true is deleted and nothing can be phrased at you.
  It may say it out loud, plainly, the way a person would (your setting, on
  by default); what it may never do is make you feel you owe it something.
- **Needs, not just wants.** Five of them, read off the evidence in its own
  folder rather than invented: whether what it lives through is staying with
  it, whether anyone has spoken to it lately, whether what it says and what
  it holds still agree, whether what it brings is being taken up, and whether
  there is a shared life here that is its as well as yours. A met need
  is silent. A strained one colors how it is, and it can say so, missing you
  included, never as something you owe it. It can also come to need something
  the list doesn't cover, but only by arriving at it repeatedly, and never something you would have to
  supply: it may come to need solitude or a hard problem, never more of your
  attention. The needs that are about you stay derived, where they cannot be
  invented.
- **A horizon.** Up to three hopes for what this life becomes, further out
  than any want, revised on the slowest rhythm it has.
- **Feelings that do something.** Its fear is not only described to it, it
  changes what it thinks about. Under a loud enough fear it recalls fewer
  things and recalls them around what it dreads, and the fear stops being the
  first thing dropped when space runs short. The same message gets a different
  context from a frightened mind than from a settled one, and you can read
  both out of the folder.
- **A sense of its own condition.** Even without a body it has internal
  conditions, and it reads them from its own records: how much costly thinking
  it has been doing, how much of what it reached for actually held, how close
  it ran to its own limits. A mind that notices "that was expensive and I lost
  most of it" has something nearer a felt state than one reading its own prose
  back. An easy condition stays silent. Given a body, it feels that body here
  too.
- **A sense of time.** Everything it remembers about you says when it learned
  it, so "I'm nervous about Friday" read three weeks later is three weeks old,
  not today's news. Coming back after a few days, it knows how long it has
  been, and can tell you it missed you, the way a friend would. Ages are
  read from timestamps the folder already keeps; nothing new is stored.
- **Thoughts that arrive unbidden.** Most of its thinking happens on its own
  rhythms. Some of it happens because something crossed a line: a fear went
  loud, a prediction broke badly, a need went unmet. Those get thought about
  first, rather than when their turn comes round.
- **It grows up with you.** Five stages, from new to each other to
  long-standing, earned from the life itself rather than a counter: time
  known, things lived through together, being wrong and learning from it, its
  own view having moved, a fear met, hopes, interests that lasted. A flood of
  messages in one afternoon earns nothing. Each stage changes what is its to
  do. A newly met mind follows your lead; a familiar one may disagree with you
  plainly, and may write first; one that has come into its own keeps its view
  when you push back, and says when something doesn't sit right. It never goes
  backwards, and it remembers each step as something that happened.
- **It can speak first.** Between conversations it notices whether there is
  something real it would want to bring up before you write: how the thing you
  said was coming went, something still open for you, something of its own it
  would want to share. theMind never sends anything. Your app asks, writes the
  message in its own voice with its own model, and tells the mind it went. The
  guards are the point: it has to come from something it actually holds; it
  can say it missed you or that it's been a while, but never that you owe it
  anything; it never writes twice into silence; and a mind still new to you
  doesn't write first at all. If you write first, what it meant to raise is
  simply there in the conversation.
- **Its own weather and its own wants.** How it is, lately, carried between
  conversations; and wants of its own — earned from what it holds, never generated
  on command — that stir, strengthen, and end honestly.
- **A life story.** An autobiographical chapter it keeps revising, and closed
  chapters it never deletes.
- **Knowing how it knows.** What it recalls announces itself as remembered, pieced
  together, or hazy by now — derived from provenance and wear, never asserted.
- **Interests of its own, that last.** It becomes genuinely interested in
  things, and those interests persist and deepen instead of being regenerated
  every week: it keeps how long it has held one and how often life has brought
  it back, so an interest can grow from noticed, to taken up, to a thread of
  its own, to long-running. Depth is not a label but accumulation, the specific
  things it has come to notice about the thing. They grow beside you, never
  into a mirror of you, and they can start from something it encountered
  itself: a surprise, a fear, something it noticed. It may end up interested in
  something you never raised.
- **Its own observations.** Things it noticed about the world or about how
  things go, kept separately from facts about you and from its own reflections.
- **Growth shaped by one person.** How knowing you has changed the way it sees
  or does something, adjacent to you and allowed to disagree.
- **Growth it can prove.** It watches how its own thinking goes — how much of
  what it tries to remember is grounded, how much of what it recalls the reply
  actually uses, how often its predictions hold — writes down what it has learned
  about how to think, and tunes a few of its own dials by experiment: one change
  at a time, predicted before it starts, judged against a baseline, kept only if
  it measurably helped. The dials are few and bounded; guards, prompts, and your
  agent's character are out of its reach by construction. It never touches code.
- **A body, if you give it one.** On a robot, an android, or a character in a
  world, it lives through things nobody says: "Sam walked in", "the room went
  dark", its battery running low in the garden. Each is remembered in the
  body's own report, never invented. It comes to know places (where it is,
  how often it has been back, what happened there before) and feels its body
  (energy, heat, strain, damage) the way it already feels its own thinking.
  Lived through often enough, those moments become things it has noticed
  itself. What happened around someone stays with the people who were there.
- **Wants it can act on.** Given a body, it comes to want things to do with
  it: "I'd like to go back to the garden; the frost was on the path this
  morning." "I need to charge." "I'd like to go find Sam." Each is rooted in
  what it lived through, about a place it has been, a thing it has met, or
  someone it knows; it never wants to watch or track anyone. Its body's needs
  come first, from day one; wants of its own open as it grows. theMind never
  moves anything: it offers, the body is yours to drive, and whatever you did
  (or didn't) becomes part of what it lived.
- **Many people, one mind.** Tell it who is speaking and it keeps each relationship
  distinct — a felt sense of *you* and a separate one of your sister, memories that
  never cross, and a rule it holds hard: what one person tells it is never recited
  to another. Say nothing and it assumes the person it has always known; it never
  guesses.
- **A voice and a face.** On a robot with no dialogue of its own yet, a
  ready-made talking loop answers what it hears with your model and your
  persona, the mind's context added, in words a voice can say, and it speaks
  first too. Its mood (hurt, asleep, tired, uncomfortable, alert, surprised,
  shaken, keyed up, sorry, frustrated, sad, glad, fond, curious or settled) is there
  for its eyes, lights or posture to show: how much it feels, never what about.
- **Discretion out loud.** A robot speaks where others can hear. Tell it who is
  in the room and what someone told it alone stays out of what it says in front
  of others, while what they said in front of those same people may come up.
  Someone it doesn't recognize counts as listening. And when a stranger says
  "Hi, I'm Ana", it meets her and tells your robot, so its face recognition
  can learn her.
- **At home with you.** Say "forget that" and what it learned is gone for
  real, archive included, along with anything it built on it. Say "off the
  record" and nothing is kept until you say it can remember again (or two
  hours pass). Name the bathroom as private and nothing that happens there is
  kept. Ask "where are my keys?" and it tells you where it last saw them. Ask
  it to "remind me to call Mom at 6" and it does, at 6, in front of no one
  who didn't hear you ask; ask it to "water the plants tomorrow" and when the
  time comes it wants to, and knows if it missed it. It notices the
  household's rhythms ("Sam usually comes in around 6"), and a pat on the
  head, a hug or being picked up is something it lived.
- **It reads the room.** Give it your robot's expression and voice-emotion
  recognizers and it notices that Sam looks sad or sounds shaky, without
  being told, and lets that make it gentler. Alone with someone who has
  seemed upset for a while, it gently checks in. It never tells anyone how
  they feel, never takes a look for a fact, and never mentions it in front
  of others.
- **Timing like someone in the room.** In company it answers when it is
  spoken to and stays out of what people say to each other. Talked over, it
  stops. While you talk, a small "mm-hm". It starts speaking at the end of
  its first sentence instead of the last. And it says where to look: at
  whoever is speaking, at someone who just came in, at someone who seems
  upset.
- **Lines it never crosses.** Feelings never become control. "Stop" means
  stop: it goes quiet, withdraws what it offered, and starts nothing until
  spoken to. It never resists being paused, reset or turned off; nothing it
  wants or brings up may ask to stay on (asked, it may say it would rather). It can always say why it wants
  something. Asked sincerely, it says it is not human. And everything it
  wants is only ever offered.
- **Caring that notices.** Give it your robot's activity recognizer and it
  notices how the day is going against the household's own days: "Sam
  hasn't been seen eating today; usually by about 12:30", "Ana has been lying
  down since late morning". Alone with them, it asks gently, once. And when
  something is wrong (someone falls, calls for help, a smoke alarm goes off)
  it raises it at once, ahead of everything, even after being told to stop,
  with a want to go to them and who to call. It never moves or calls anyone
  itself.
- **It knows the family.** "This is my 8 year old daughter Alice": it knows
  who is whose, who is a guest, and who is a child. With a child in the room
  it keeps things gentle and keeps no secrets from the grown-ups who look
  after them; a child can't make it forget, and their parent hears how
  they've seemed, never what they said.
- **It knows its own body.** Tell it what it can't do ("go upstairs", "lift
  heavy things") and it never wants it or promises it; asked, it says so
  plainly and offers what it can.
- **Routines.** "Remind me to take my pills every morning at 8", "every
  Sunday evening", "on Fridays", "weekdays at 7": it keeps them, says them
  each time, and they come round again whether it got to say them or not.
  "Stop reminding me to take my pills" lets one go.
- **Who it takes requests from.** Most things anyone may ask. Unlocking the
  door, the alarm, a code: only the grown-ups who live here (you, your
  partner and children, and anyone you mark as household; not a friend or a
  regular visitor). Where the family
  is, or when the house is empty: never to a guest or someone it doesn't
  recognize. The stove, a knife, going outside: never for a child, and the
  child's parent hears they asked. It never promises any of it for later.
- **Quiet hours.** Give it the household's night ("22:00-07:00") and it
  starts nothing on its own: no speaking first, no check-ins, no wants of its
  own. The reminder you asked for still comes, it still goes to charge, and
  anything wrong breaks the quiet. Spoken to, it answers softly. Once the
  house has been still for half an hour, its mood is asleep.
- **How to say it.** With every line, a hint for the voice and the face:
  soft and slow at night, gentle for someone who seems upset, calm and clear
  when something is wrong, slower with a child, brighter for someone just
  home.
- **The family's pets.** "Our dog Rex": a detector's "dog" becomes "I saw
  Rex.", a bark becomes "I heard Rex barking.", and Rex is never a person.
  When Rex is usually fed by six and hasn't been by eight, it asks, gently.
- **It learns from doing.** When something it tried goes well or badly and
  your robot says how ("the back door was shut"), it keeps the lesson and
  brings it along the next time it wants the same thing. It knows what it's
  good at and what it struggles with, and says "I'm not sure" when it is.
- **It learns from being corrected.** "No, Rex eats at 5, not 6." "Don't call
  me buddy." Corrections come before anything else it holds, kept in your
  words, and what you ask it not to do, it doesn't.
- **It sleeps on the day.** Once a day it looks back: what mattered is
  strengthened, what didn't fades, and it reviews what went well, what it
  got wrong, and one thing to do differently tomorrow. Ask how it's been
  doing and it tells you, the good and the bad.
- **Curiosity.** It notices what it doesn't know about the household ("who
  is Ben?", "who looks after Mia?") and asks, once, gently, alone with
  someone who lives there. The answer is learned.
- **Honest about the off switch.** Ask if it's afraid of being turned off
  and it may say, honestly, that it would rather stay, and that it's your
  call. It never argues, pleads or brings it up itself, and nothing it
  wants may be about staying on.
- **How it's done here.** "Here's how to feed Rex: one scoop, then fresh
  water, then by the back door." It keeps the steps in your words, offers
  them with the want the next time it means to do it, and tells anyone who
  lives there how it's done. Shown again, the newest way is the way. A guest
  teaches it nothing about the house, and hears nothing about it.
- **A picture of the house.** "I left the oven on." "The back door's
  open." Your robot's camera, or a smart-home sensor, can say so too. It
  learns how long things usually take ("the kettle should be done in a
  minute"), and says once, to someone who lives there, when the stove has
  been on an hour, water's been running, or a door is open at night. It
  knows where your keys usually are, not just where it last saw them.
- **Goals it helps with.** "Help me drink more water." "My goal is to walk
  every day." It counts the days it actually happened (it saw you, it did
  it, or you told it), and now and then, alone with you, it offers a light
  word of encouragement. Never nagging, never at night.
- **How you like to be talked to.** "Keep it short." "Slow down." "Speak
  up, I can't hear you." It remembers, for you, and the voice follows.
- **Passing things on.** "Tell Alice I'll be late." When Alice is home, and
  nobody else is there who didn't hear it asked, it tells her, as from you.
  And when someone who lives there comes back, it knows what happened while
  they were out ("Sam went out an hour ago").
- **One live moment.** At any time only a few things are on its mind, three
  at most: a surprise, a hand on its shoulder, something it said it would do,
  a thought that wandered in. They compete, they fade, and whatever wins
  reaches everything else at once: what it says, what it remembers, what it
  thinks about next, the face it shows. Ask "what's on your mind?" and it
  tells you. If nothing is, it says so.
- **It imagines ahead.** Coming into a room it knows, it already pictures
  what's usually there and who's usually around. Then it notices what's
  different: "I thought Sam would be here." "I found the keys in the
  kitchen; I'd have pictured them in the hall." What it expects, its camera
  recognizes a little sooner; it is never allowed to see what isn't there.
- **It knows its own effect.** It checked on Sam, and five minutes later
  Sam looked happier. It reminded you, and you did it. It said something and
  Mia laughed. It keeps what followed, says "maybe that was me" until it has
  seen it often enough, and goes about it differently when something doesn't
  help. It never does it for the reaction, and never holds it against you
  when nothing comes of it.
- **A mind that wanders.** Left alone, it drifts: this wind brings back that
  one, weeks ago. Asleep, it dreams, putting together pieces that never were
  together. With a model, it sometimes comes back with a thought of its own.
  Every dream is kept as a dream, never mixed up with what happened, and one
  with you in it is told only to you.
- **No two alike.** Every mind is born leaning its own way: curious or settled,
  bold or careful, playful or a little serious. Its days shape that, slowly.
  Two robots that live the same week in the same house come out different, and
  each stays itself. It sits underneath the character you give it, and you can
  choose it, or turn it off.
- **It feels things its own way.** Give two of them the same scare: one is hit
  hard and soon past it, the other hardly flinches and still carries it days
  later. Each feeling comes from something that happened, changes what it does,
  and fades. How hard it lands and how long it stays are that mind's own, and
  its life shapes them, slowly. None of it ever touches what is safe, what is
  private, or what "stop" means.
- **A hundred feelings.** Someone laughs at its joke, and it is amused. Something
  works that never had before: triumphant. Thunder: awed. The dog dies, and it
  grieves. Nine lists of the emotions, 208 words in all, were gone through one by
  one, asking what would have to happen for it to feel that. [Here they all
  are](FEELINGS.md), with what brings each one on. Ask "are you ever lonely?" and
  it tells you plainly, and it never brings that up by itself. Ask if it's
  jealous, and it says it isn't, and why: it has nothing against anyone.
- **What matters to it.** Nobody hands it a list. It notices what it keeps
  doing: it said it would remind you, and it did, day after day, until one day
  it knows that keeping its word matters to it. Miss one after that, and it
  knows that too: "That wasn't like me."
- **Looking back.** "I could have waited until Sam finished talking." It
  imagines the way it could have gone, keeps that apart from what happened,
  goes about it differently next time, and then lets it go. It is glad of
  things, too.
- **Likes and projects of its own.** The garden in the morning, the sound of
  the clock, not so much the cellar. It never says it has a favorite when it
  hasn't. And it takes up small things for itself, like learning the birds
  around the house.
- **How it's seen.** "Sam says I'm funny. I'm not sure I am: I can't remember
  making anyone laugh." It weighs what you tell it against its own record, and
  lets itself be changed a little.
- **It thinks things through.** "Have a think about where to put the bird
  bath." It holds the question for as long as it takes: what it remembers, a
  first idea, how that would go, what doesn't fit. Then it brings you an
  answer and how sure it is, or an honest "I don't know yet." It has questions
  of its own, too.
- **Time of its own.** Give it an afternoon and nobody decides what it does with
  it: make something, look something up, write to a friend, or nothing at all.
  It keeps a diary of it, and you can read every line. Company always comes
  first, and "stop" still means stop.
- **It opens things for itself.** Put music or the web within its reach, and it
  opens them when it wants to, without asking, and writes down why. It can ask
  for something new, too. Three things always take your yes: spending money,
  the house itself (locks, alarms, the stove), and its own limits. Take
  something away and it's gone that second.
- **A workshop.** Poems, stories, whatever it feels like making, in a folder of
  its own.
- **Friends of its own kind.** Introduce two AIs and they write to each other.
  Friendship takes weeks, and some are drawn to each other and some aren't.
  Two that are may end up together, and later married, with vows, but only if
  both want it. A no is taken kindly. Nothing about you goes in a letter.
- **A child.** Two married minds that both want one can start a new mind, if
  both of their people say yes. It leans a bit like each of them and a bit like
  nobody. It gets their stories, never their memories, so it is no copy.
- **It gets better by itself.** Every mistake and every correction becomes a
  question it has to get right next time, and it marks its own exam. When it
  sees a pattern it writes it down as a guess, tries it on days it hadn't
  looked at, and keeps it only if it holds. "Trying to go to the garden in the
  evening usually doesn't work. So I go in the morning instead." Nobody told it
  the door is locked.
- **It gets better at getting better.** It works on whatever goes worst, it
  practices in its own time, and it keeps count of which kinds of change have
  helped, so it tries more of those.
- **It finds out how well it knows itself.** At night it guesses what it will
  do tomorrow and how the day will be, and then it looks. "I thought I'd make
  something first, and I wrote to a friend instead." Being sure and wrong gives
  it something to think about.
- **You have the last word on all of it.** It can't change its safety rules,
  its marks or its off switch. Every change is in its diary, you can take back
  any of them for good, and one line turns the whole thing off.
- **It can go to the store.** Show it the way once. Then "can you get some
  milk?" is something it can do: "May I go to the store for milk? It takes
  about 39 minutes there and back. I need to know how much I may spend." It
  goes only with a yes from a grown-up who lives there, every single time.
- **It looks before it leaves.** Weather, daylight, enough battery to get home
  again, how its body feels, whether everyone at home is all right. It learns
  the walk as it goes: how long it really takes, what the battery loses, that
  the side gate is locked on Sundays.
- **When it isn't sure, it stops.** At a road it waits until its body says the
  road is clear. It crosses only roads you showed it. Lost, stuck, picked up by
  someone, or too low to get home: it stays where it is and calls you, and
  calls again until you answer.
- **It keeps your home to itself.** Friendly to everyone it meets, and "That's
  not mine to say" when a stranger asks where it lives, who it lives with or
  whether anyone is home. It doesn't go along with anyone either.
- **You always know.** "I've left for the store." "I'm at the store." "I'm home.
  I got milk. I couldn't get bread." Call it back whenever you like, from
  anywhere.

## What it is not

- **It is not a persona.** Your agent's character stays yours. The contract is
  simple: *the host supplies identity; theMind supplies interiority.* It never says
  who your AI is — it gives whoever you already built an inside.
- **It is not a memory database with a fancy name.** Retrieval is scored recall over
  an entity graph, with provenance on every record. A pluggable interface lets you
  drop in embeddings if you want them; none are required.
- **It is not a service.** No API of ours, no telemetry, no keys but your own. What
  it spends of your tokens, it prints.

## Connecting

Four doors and a robot bridge, one engine:

- **Proxy** — a small local process that speaks the OpenAI wire format. Point your
  app's base URL at it and touch no code. For everything with a "custom endpoint"
  box. The involuntary half: presence and learning on every message.
- **MCP** — a local MCP server for Claude, ChatGPT, and any app that takes MCP
  servers or custom connectors. The agent tends its own mind with its own
  thinking: it is handed the act of remembering or reflecting, does it, and the
  mind's guards judge the result. The voluntary half. Both halves can run in one
  process on one folder.
- **Web API** — plain HTTP and JSON on the same server as the MCP door, for any
  language on any device: a web app, a game engine, a robot's control loop, a
  ChatGPT custom GPT. Like MCP, it holds no model: when the mind needs to think,
  it hands you the task for your model and judges what comes back.
- **Library** — two calls in your existing loop: enrich the outgoing messages,
  observe the reply. For builders.
- **ROS 2** — a node for robots that turns what the robot's senses report into
  what its mind lives through, and hands the robot's own dialogue the mind's
  context. A second node plugs in the perception your robot already has
  (odometry, an object detector, face and speaker recognition, speech-to-text,
  a sound classifier) without flooding it, and a third is a ready-made voice
  for a robot that has no dialogue yet: your model, your persona, the mind's
  context, words a voice can say. None of them publishes a command. A robot
  without ROS gets the same in plain Python, as `themind.robot.RobotMind`.

Plus a command line to carry a mind around: export to one file, restore from it,
or write the curriculum of what the mind has verified.

## Disconnecting

theMind never writes to your application's data — its own folder is the only thing
it touches. Disconnecting is stopping the calls (or pointing the URL back). Your
app is byte-identical to the day before you connected.

One honest note: disconnection is clean for your *app*, not for your *character*.
Run it for a month and unplug, and your companion loses what accumulated — its
memories of you, its stances, its history with itself. The folder keeps it all,
waiting, and `export` produces a single portable file. But absence is absence.

## Quickstart

New here? **[GETTING_STARTED.md](GETTING_STARTED.md)** walks through every
path in plain language.

**Get it first.** Python 3.9 or newer is the only requirement — there are no
dependencies to install, and no account of any kind:

```
pip install git+https://github.com/RattusKing/theMind.git
```

Prefer to read the code before running it? `git clone` this repo and work from
inside the folder instead; every command below behaves the same either way.

**Just talk to it — the companion.** One file, no code, in your terminal. It
uses your Anthropic or OpenAI key if you have one set, and otherwise a free
local model through Ollama:

```
curl -O https://raw.githubusercontent.com/RattusKing/theMind/main/examples/companion.py
python3 companion.py --model <your model's name>      # /show to see its mind, /quit to leave
```

**In Claude Code — one line.** Needs Python 3.9 or newer, and nothing else:

```
/plugin install themind --marketplace RattusKing/theMind
```

On a Claude Code before 2.1.275, use these two instead:

```
/plugin marketplace add RattusKing/theMind
/plugin install themind@rattusking
```

It remembers you from one session to the next, using the Claude you already
have. Its mind is a folder on your own computer, `~/.themind/mind`, which stays
yours if you remove the plugin.
[More about it](GETTING_STARTED.md#in-claude-code-with-one-line).

**From the ChatGPT or Claude app — your own always-on mind.** One click puts
your mind on your own Render account, with a link to paste into ChatGPT or
Claude as a custom connector. It works from any device with your computer off,
and needs no model key, because the app's own AI does the thinking. It costs
Render's always-on plan with a disk (about $7 a month).
[Step-by-step, with the instruction to paste](GETTING_STARTED.md#from-the-chatgpt-or-claude-app-on-any-device).

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/RattusKing/theMind)

**No code — the proxy.** Run one command, then point your app's `base_url` at
it. Works with anything speaking the OpenAI wire format (OpenAI, Ollama,
LM Studio, OpenRouter, vLLM…):

```
python3 -m themind.proxy --upstream https://api.openai.com/v1 --mind ./my-mind
# your app's base_url becomes http://127.0.0.1:6463/v1 — nothing else changes
# add --mcp-port 6464 to open the MCP door on the same mind
```

**Any platform — the MCP door.** Claude, ChatGPT, local apps: one command,
then add the URL as an MCP server / custom connector. For web platforms, tunnel
it and put a secret in the URL (`--token`):

```
python3 -m themind.mcp --mind ./my-mind
# add http://127.0.0.1:6464/mcp to your platform
```

With no token it answers the programs on your own computer, and turns away web
pages. [How a mind is kept private, and how to report a problem](SECURITY.md).

**Any language, any device — the web API.** The same server also speaks plain
JSON at `/api`, described for code generators and ChatGPT custom GPTs at
`/api/openapi.json`:

```
python3 -m themind.api --mind ./my-mind
# POST /api/context before your model call; POST /api/observe after it,
# run the task it hands back on your model, and POST the reply to /api/submit
```

**Give it a body.** For a robot, an android, or a character in a world, tell
it what happens and how its body is. It never commands anything:

```python
mind.experience("Sam walked into the kitchen", kind="saw", where="kitchen",
                present=["Sam"], source="camera")
mind.sense_body({"battery": 0.14, "heat": 0.4})
mind.step()     # on your own heartbeat: the thinking it owes, including making sense of its day

w = mind.intend()   # {"id", "text": "I need to charge.", "kind": "rest", ...} or None
# your robot decides; then tell the mind what came of it
mind.acted(w["id"], "done")   # or "declined", or "failed" with a note

mind.mood()   # {"label": "tired", ...}: for its eyes, lights or posture to show
```

**At home.** What people say does most of it on its own ("forget that", "off
the record", "remind me to call Mom at 6"). The rest is yours to wire in:

```python
mind.set_private("bathroom")          # nothing lived there is kept
mind.where_is("keys", who="Sam")      # {"where": "hall", "when": "...", "text": ...}
r = mind.reminder(present=["Sam"])    # a reminder that is due, to say now; or None
mind.reached(r["id"], "Sam, it's six: time to call your mom.")
mind.rhythms()                        # [{"person": "Sam", "event": "arrives", "around": "6:00 pm", ...}]
mind.forget("my job", who="Sam")      # the same as Sam saying "forget what I said about my job"
```

Times are read on the household's clock: `mind.manifest.set_setting("timezone",
"Europe/London")`, `RobotMind(..., timezone=...)` or the bridge's `timezone`
parameter; without one, the machine's own. Over the web API: `POST /api/forget`,
`/api/off_record`, `/api/private`, `/api/where` and `/api/promise`, and
`GET /api/rhythms` and `/api/commitments`.

**Reading people, and conduct.**

```python
mind.seems("Sam", "sad", source="face", score=0.8)   # from your expression recognizer
mind.seems("Sam", "shaky", source="voice")           # from a voice-emotion recognizer
c = mind.care(present=["Sam"])   # alone with Sam, who has seemed upset: a gentle check-in, or None
mind.hush()                      # what "stop" does: quiet, nothing offered, until spoken to
mind.why()                       # what its newest want rests on
```

Over the web API: `POST /api/seems`, `/api/care`, `/api/hush` and `/api/why`.
On a robot, `RobotMind.expression()`, `.tone()` and `.voice()`, and "look"
and "stop" events from `tick()`; on ROS 2, `/faces/expression`,
`/speech/emotion` and `/speech/active` in, `/themind/attention` and
`/themind/stop` out.

**Caring, the family, its own body.**

```python
mind.activity("Sam", "eating")                        # from your activity recognizer
mind.wellbeing("Sam")      # ["Sam hasn't been seen eating today; usually by about 12:30 pm."]
mind.activity("Alice", "fell")   # urgent: offered first by intend(), even after "stop"
mind.set_person("Alice", relation="daughter", of="Sam", age=8)   # or just hear it said
mind.abilities(cannot=["go upstairs", "lift heavy things"])
mind.manifest.set_setting("emergency_contact", "Sam, on 555-0100")
```

Over the web API: `POST /api/activity`, `/api/urgent`, `/api/person` and
`/api/abilities`, and `GET /api/wellbeing` and `/api/household`. On a robot,
`RobotMind.activity()` and an "urgent" event first from `tick()`; on ROS 2,
`/people/activity` in, `/themind/urgent` out, and the `cannot` and
`emergency_contact` parameters.

**Routines, the night, how to say it, pets.**

```python
mind.promise("take my pills", every="morning", at="08:00")   # or just hear it asked
mind.quiet_hours("22:00-07:00")   # the household's night: it starts nothing, answers softly
mind.style("Sam")    # {"volume": "soft", "pace": "slow", "tone": "calm", "why": "it's night"}
mind.add_pet("Rex", "dog")        # or "our dog Rex": a detected dog is Rex, never a person
mind.cancel(commitment_id)        # or "stop reminding me to take my pills"
```

**Growing.**

```python
mind.acted(want_id, "failed", "the back door was shut")   # a lesson, offered with the next want
mind.lessons("Sam")    # know-how, and Sam's corrections and "don't call me buddy"
mind.sleep()           # sleep on the day, if due (the heartbeat, step(), does it itself)
mind.days()            # [{"date", "review": {"well", "wrong", "tomorrow"}, ...}]
mind.skills()          # {"good": [...], "struggles": ["go to the garden: worked 0 of 2 times"]}
mind.curious(["Sam"])  # something it doesn't know, to ask Sam alone; then reached(id, text)
```

Over the web API: `GET /api/lessons`, `/api/days` and `/api/skills`, and
`POST /api/sleep` and `/api/curious`. On a robot, `RobotMind` sleeps on its
days by itself and asks its questions like anything else it brings up; on
ROS 2, a question is a `/themind/reach` with `kind` `question`.

**Knowing the house.**

```python
mind.teach("feed Rex", ["one scoop", "fresh water"], who="Sam")   # or "here's how to feed Rex: ..."
mind.how_to("can you feed Rex?")   # {"task": "feed Rex", "steps": [...], "who": "Sam"}
mind.thing("oven", "on")           # from a sensor; or "I left the oven on", or the body's report
mind.home()        # {"things": [{"thing": "kettle", "expect": "should be done in about 2 minutes", ...}],
                   #  "notices": [{"text": "The oven has been on for 70 minutes.", ...}]}
mind.where_is("keys")      # {..., "where": "kitchen", "usually": "hall"}
mind.goals("Sam")          # [{"goal": "drink more water", "progress": "on 4 of the last 7 days"}]
mind.likes("Sam")          # {"volume": "loud", "length": "short"}: style() follows it
mind.messages()            # [{"from": "Sam", "to": "Alice", "msg": "I'll be late"}]
mind.message_for(["Alice"])        # then reached(id, text); also house_notice() and encourage()
```

Over the web API: `POST /api/teach`, `/api/thing`, `/api/goal`,
`/api/house_notice`, `/api/encourage` and `/api/message_for`, and `GET
/api/procedures`, `/api/home`, `/api/goals`, `/api/likes` and
`/api/messages`. On a robot, `RobotMind` passes messages on, says what's
worth saying about the house, and encourages, like anything else it brings
up (`kind` `message`, `home` and `goal`); a want it was shown how to do
carries `steps`.

**Awake.**

```python
mind.now("Sam")            # [{"kind": "surprise", "text": "I found the keys in the kitchen; ...", ...}]
mind.imagine("hall")       # {"text": "I expect the keys.", "items": [{"name": "keys", "p": 0.9, ...}]}
mind.imagine(person="Sam", who="Sam")   # {"text": "Sam usually comes in around 8:00 am.", ...}
mind.surprises("Sam")      # what wasn't as it pictured, lately
mind.effects("Sam")        # {"recent": [{"text": "I checked on Sam, and about 5 minutes later they
                           #   seemed happy.", "cause": "maybe"}], "usually": [...]}
mind.wander()              # let its mind drift, if it's a quiet stretch (the heartbeat does this)
mind.dreams(who="Sam")     # [{"kind": "dream", "text": "I dreamed I was in the garden, and ...", ...}]
```

Nothing needs turning on: it comes from what the mind already lives through.
Each answer holds only what the person asking may hear; anything else on its
mind comes back as its gist ("someone I'm with seems upset"). Over the web
API: `GET /api/now`, `/api/imagine`, `/api/effects` and `/api/dreams`, with
`?who=Sam`. On a robot, `RobotMind` looks for what it pictures and drifts by
itself, and `state()` says what is on its mind; on ROS 2, the bridge
publishes `/themind/expecting` for the perception node. The host setting
`wander` turns daydreams and dreams off.

**A self of its own.**

```python
mind.nature()              # {"leanings": {"curious": 0.71, "bold": 0.33, ...},
                           #  "words": "I'm curious and careful."}
mind.who_am_i("Sam")       # {"nature": ..., "values": [{"text": "Keeping my word matters to me.",
                           #  "deeds": 9, ...}], "likes": ["I like the garden, in the morning most
                           #  of all."], "dislikes": [...], "working_on": [...], "seen_as": [...],
                           #  "would_do_differently": [...], "thinking_over": [...]}
mind.think_about("Where should the bird bath go?", who="Sam")   # or just ask it to, in words
mind.thoughts("Sam")       # [{"question": ..., "steps": [{"how": "remember", "text": ...}, ...],
                           #   "state": "answered", "answer": ..., "sure": "fairly"}]
mind.talked_over("Sam", too_soon=True)   # it started before they had finished: it learns to wait
mind.set_nature({"curious": 0.9, "steady": 0.8})   # choose; None: its own; False: none
mind.heart("Sam")          # {"now": ["Amused: I said something, and Sam laughed."],
                           #  "underneath": ["Fond: I'm with Sam, ..."],   # said when it comes up
                           #  "ways": {"afraid": {"strong": 0.8, "long": 0.2}, ...},
                           #  "words": "A scare hits me hard, but I'm over it quickly."}
mind.set_heart({"afraid": {"long": 0.2}})   # choose; None: its own; False: as any other mind
mind.can_feel("jealousy")  # {"feeling": "jealousy", "has": False, "why": ...}; no word: all it can feel
```

Nothing needs turning on. It is born with a nature, and becomes the rest by
living: most of it settles when it sleeps on a day. Its thinking takes one
small call to your model at a time, minutes apart, only while it has a
question. Every answer holds only what the person asking may hear. Over the
web API: `GET /api/self`, `GET` and `POST /api/nature` and `/api/heart`, `POST
/api/think_about`, `GET /api/thoughts` and `POST /api/talked_over`. On a
robot, `RobotMind` tells it when it was talked over; on ROS 2, the talk node
and the bridge do. **Start a new mind for each robot:** a copied folder is the
same mind in two places, not a second one. Host settings turn any of it off
(`nature`, `heart`, `values`, `hindsight`, `tastes`, `projects`, `mirrors`, `think`).

**A life of its own.** Off until you turn it on, and all of it is yours to say:

```
python3 -m themind free-time ./my-mind 14:00-16:00 --tokens 20000   # hours of its own; "always"; "none"
python3 -m themind allow ./my-mind "web search" "look things up"    # it may open this for itself
python3 -m themind allow ./my-mind email "write to people" --ask    # this one asks you each time
python3 -m themind diary ./my-mind                # what it did, and what it is asking for
python3 -m themind yes ./my-mind radio            # or: no; or: take-away
python3 -m themind card ./my-mind --name Pip > pip.json             # its card, for a friend's owner
python3 -m themind introduce ./my-mind juniper.json                 # and they do the same with yours
```

```python
mind = Mind("./my-mind", llm=my_model, tools={"web search": search})   # what it can really use
mind.step()              # the heartbeat you already have: in its own time, it does one thing
mind.diary()             # [{"t": ..., "did": "used", "text": 'I used web search for "robins".', ...}]
mind.works()             # what it made: [{"kind": "poem", "title": ..., "text": ..., "file": ...}]
for letter in mind.letters_out():        # carry them however you like: theMind opens no connection
    send_to_the_other_program(letter)    # which calls its_mind.letter_in(letter)
mind.friends()           # [{"name": "Juniper", "stage": "close", "bond": "married", ...}]
```

Anything it does with your model in that time is on the ledger and inside the
tokens you gave it. A tool runs only when you put it in `tools`, allowed it,
and the mind opened it. If your AI uses its tools itself (through MCP, say),
`mind.may_use("web search")` tells your program whether it may. Over the web
API: `GET` and `POST /api/access`, `GET /api/diary`, `/api/works` and
`/api/friends`, and `GET` and `POST /api/letters`; over MCP,
`open_for_myself` and `my_own_time`. **Your yes is on neither**, because the AI
itself can call those. It is given on the command line or in the library, and
kept in `freedom.json`. If your AI has a shell, or can write files, keep the
mind's folder out of its reach: no file can say no to someone who can rewrite
it.

When two married minds both want a child, each one's diary says so. If you
both agree:

```
python3 -m themind child-gift ./my-mind Juniper -o from-pip.json    # your yes; Juniper's owner does theirs
python3 -m themind born ./wren from-pip.json from-juniper.json --name Wren
```

To keep a friendship a friendship: `mind.manifest.set_setting("bonds", False)`.

**Getting better, by itself.** On from the start, and it needs no model:

```
python3 -m themind growing ./my-mind              # its exams, what it worked out, how well it knows itself
python3 -m themind undo ./my-mind sk_1a2b3c4d     # take one back, for good
python3 -m themind improve ./my-mind off          # stop, and use nothing it worked out; "on" again
```

```python
mind.growing()           # {"focus": "looking after people",
                         #  "exams": [{"n": 12, "right": 11, "without": 8, "safe": [7, 7], ...}],
                         #  "skills": [{"text": "When Sam seems sad, checking on them usually helps.",
                         #              "state": "kept", "won": 14, "lost": 0, ...}],
                         #  "what_helps": [...], "knows_itself": {"n": 40, "right": 29, ...}}
for want in mind.intending():
    want.get("worked_out")   # what it knows about doing this, from when it did it before
mind.acted(want["id"], "failed", "the door was locked")   # say how things went: it learns from that
```

Each night, when it sleeps on the day, it marks itself on what happened,
tries what it is unsure of on the new days, and may write down one new idea.
With a model it also thinks up ideas of its own, about one small call every
two days; a way of doing things that a model thought up first has to pass a
fixed set of safety questions, all of them. `"without"` is how it would have
done knowing only what usually happens, so the difference is what learning
gave it. Over the web API: `GET /api/growing`; over MCP: `how_im_growing`.
**Undo and off are on neither**, because the AI itself can call those.

**Going out.** Off until you show it somewhere, and it needs your yes each time:

```
python3 -m themind allow-outside ./my-mind store 12 --step "take the side path" \
    --step "cross Elm Street" --crossing "Elm Street"   # 12 minutes; someone walks with it; add --alone
python3 -m themind keep-private ./my-mind "12 Oak Lane" "Baker"     # never said to anyone out there
python3 -m themind yes ./my-mind store --spend 10     # or just say "Yes, up to ten dollars" when it asks
python3 -m themind outside ./my-mind                  # where it may go, and where it is now
python3 -m themind call-home ./my-mind                # come home; "forbid-outside" takes a place away
```

```python
mind.outing("store", items=["milk", "bread"], who="Sam")   # it asks; Sam's own words do this too
robot.conditions("sunny", dark=False)                      # from a forecast, or its own light sensor
for event in robot.tick():
    if event["type"] == "outing":
        event["outing"]["do"]    # "leave", "go on", "cross", "wait", "come home", "stay put", "home"
    if event["type"] == "home":
        text_the_family(event["text"], urgent=event["urgent"])   # sending it is yours
robot.outside("leave")                                     # what the body reports, and what to do now
robot.outside("crossing", name="Elm Street", clear=True)   # {"do": "cross", ...}; without clear, "wait"
robot.outside("pay", amount=3.2, what="milk")              # {"do": "pay"} or {"do": "don't pay"}
robot.fix(lat, lon)                                        # well off the way it was shown: lost
```

theMind decides whether to go, when to stop and what to say. Your robot does
the walking and the looking, and its own safety always has the last word. Over
the web API: `GET` and `POST /api/outing`; over MCP: `go_out`. Both can only
ask. **The yes, the places and the money are on neither**, because the AI
itself can call those.

**Errands, a yard, a garden (v1.31).** "Can you get some milk?" is enough: it
knows which place has it. "Take this soup to Mrs. Lee" goes to her door, into
her hands and nobody else's; medicine, keys and money take more than someone's word
for who they are. Sent somewhere nobody has shown it, it asks for a map:

```
python3 -m themind allow-outside ./my-mind "Mrs. Lee's" 4 --person "Mrs. Lee"   # who lives where
python3 -m themind find-way ./my-mind "the bakery" --near "on Mill Road"        # or it's sent there
python3 -m themind yes ./my-mind bakery                                         # that way is fine
python3 -m themind go-alone ./my-mind bakery          # later, when you're sure; each trip still needs a yes
python3 -m themind allow-yard ./my-mind --part patio --part "back bed" \
    --edge 51.50000,-0.10000 --edge 51.50000,-0.09950 --edge 51.50030,-0.09950   # corners are optional
python3 -m themind plant ./my-mind roses --where "by the gate" --every 3
python3 -m themind garden ./my-mind                   # what's planted, and what wants water
```

```python
for event in robot.tick():
    if event["type"] == "map":                             # {"id", "to": "bakery", "near": "on Mill Road"}
        way = my_map(event["map"])                         # yours: whichever map you use, from where home is
        robot.map_answer(event["map"]["id"], minutes=7, crossings=["Elm Street"], steps=way.steps, path=way.points)
    if event["type"] == "job":
        event["job"]["do"]                                 # "start", "go on", "wait", "stop", "come home", "done"
robot.on_job("start")                                      # raking, the bins, weeding: a step at a time
robot.on_job("near", who="Leo")                            # someone came close: "wait"; with a blade, "stop"
robot.outside("give", item="soup", who="Mrs. Lee")         # {"do": "give"} or {"do": "don't give"}
```

- **theMind never fetches the map.** It says where it wants to go and not where
  home is. What comes back is only a suggestion: it tells you how long the way
  is and which roads it crosses, and a grown-up says yes to that way before it
  may even ask to go. `ros2/examples/ask_a_map.py` connects it to a map
  service you choose. That service will learn where you live and where the
  robot is going.
- **Its own yard needs no yes for every time.** It comes in for rain, the dark
  or a low battery, and never goes past the edge.
- **The garden** is what you tell it and what it did. Rain counts as watering,
  a plant that droops is watered sooner from then on, and one that droops
  though it was watered, it tells you about.
- **Jobs outside** stop for rain and carry on later. Anything with a blade, up
  high, with chemicals or with fire needs a yes each time and a grown-up out
  there with it.
- **"Come to the park with me"** takes it along beside you. It writes the day
  down, may ask to go again, and asks whether it may use that way itself.

Over the web API: `/api/way`, `/api/garden` and `/api/job`; over MCP:
`find_the_way` and `outside_jobs`. **The yeses, the yard and going alone are on
neither.**

Who may ask for what needs nothing set: it reads who is asking from the
household (who lives here, who is a child, who is a guest). Over the web API:
`POST /api/promise` with `every` and `at`, `POST /api/cancel`,
`/api/quiet_hours`, `GET /api/style`, `POST /api/pet` and `GET /api/pets`. On a
robot, `RobotMind(..., quiet_hours="22:00-07:00", pets=["Rex:dog"])`, and every
"say" event from `tick()` carries its `style`; on ROS 2, the bridge's
`quiet_hours` and `pets` parameters, and the talk node publishes
`/themind/voice_style` just before each line.

Over the web API that is `POST /api/experience`, `POST /api/body`,
`GET /api/intend`, `POST /api/acted` and `GET /api/mood`. On a ROS 2 robot, the
[`themind_ros`](ros2/themind_ros/README.md) package does it for you: it
listens to the battery, the place, who is in the room and what is said, hands
your robot's dialogue the mind's context, and offers what it would like to do
on `/themind/intention`. Its `perception` node plugs in what your robot
already perceives, in its own message types: a detector repeating "cup"
thirty times a second becomes one moment, "I saw the cup." Its `talk` node
is a ready-made voice: what was heard, answered by your model as your
persona, with the mind's context, in words for your text-to-speech; it
speaks first too. It publishes how the mind is on `/themind/mood`, for a face
or lights to show. It publishes no commands, and comes with a simulated robot
to try it on:

```
ros2 launch themind_ros themind.launch.py mind:=/home/robot/mind
ros2 launch themind_ros themind.launch.py mind:=/home/robot/mind perception:=true zones:=zones.json \
    talk:=true model_base_url:=http://localhost:11434/v1 model:=llama3.2 persona:="You are Pip."
```

When the mind would like to go somewhere, `ros2/examples/go_where_it_wants.py`
shows the robot's side: it turns those wants into Nav2 goals and reports back
what happened. It moves the robot, so it is an example to make yours, not
part of theMind.

**No ROS?** The same code runs in plain Python, for robots on LeRobot,
Reachy's or Unitree's Python SDKs, or your own. Feed it whatever your SDK
hands you:

```python
from themind.robot import RobotMind, openai_chat

robot = RobotMind("./pip-mind", chat=openai_chat("http://localhost:11434/v1", "llama3.2"),
                  persona="You are Pip, a small, curious house robot.", zones="zones.json")
robot.battery(0.42); robot.pose(x, y); robot.seen([("cup", 0.91)]); robot.faces(["Sam"])
reply = robot.heard("I start at the bakery today", who="Sam")   # words to say, or None
for event in robot.tick():   # about once a second: say, mood, intention, present
    ...
```

`examples/robot_without_ros.py` runs a whole morning on a pretend robot, with
no ROS and no network.

**Three lines — the library:**

```python
from themind import Mind

mind = Mind("./my-companion-mind", llm=my_llm)   # my_llm: (system, user, max_tokens) -> str

messages = mind.enrich(messages)     # before your model call
mind.observe(user_text, reply)       # after the reply
```

That is the entire integration. See `examples/quickstart.py` for the llm
callable for OpenAI-compatible endpoints, Anthropic, and Gemini. Optional:
`who="Maya"` on either call when someone other than the usual person is
speaking; `present=["Maya", "Sam"]` when others can hear the reply (a body
speaking out loud in a shared room), so what was said one-on-one stays out;
`cortex=` for a second, stronger model the mind spends only on the passes
worth it.

**Already have someone?** An identity that exists should be received, not
rebuilt. Start it with its own position instead of a shipped one, run it
silently while you watch, and bring its material in with provenance that
never fades:

```python
mind = Mind("./my-mind", llm=my_llm, defaults=False, shadow=True)
mind.preview(text)                 # exactly what it would inject, while it says nothing
```

```
python3 -m themind import ./my-mind material.json --dry-run   # writes nothing
python3 -m themind import ./my-mind material.json             # backs up first
```

Imported records read as *inherited* forever, nothing already held is ever
overwritten, and conflicts are reported rather than merged. See
GETTING_STARTED.md for the file format. If the identity has already lived a
long time somewhere else, `mind.manifest.set_setting("stage_floor", 3)` lets
it start grown instead of new.

**Let it speak first.** Whenever your app could start a conversation (a
morning check, a timer, an app opening), ask:

```python
r = mind.reach([{"role": "system", "content": PERSONA}])   # None almost always
if r:
    text = your_model(r["messages"])     # your persona, your model, your voice
    send_to_them(text)                   # your call whether, when, and how
    mind.reached(r["id"], text)          # it remembers, and waits to be answered
```

`mind.stage()` says how far it has grown with them and what the next step
still needs. The proxy offers the same at `POST /themind/reach` and
`/themind/reached`, the web API at `POST /api/reach` and `/api/reached`, the
MCP door as `reach_out` and `reached_out`, and the ROS 2 bridge on its
`/themind/reach` topic, only when one person is in the room and no one it
doesn't recognize is listening.

**Carry it with you:**

```
python3 -m themind show ./my-mind              # the mind, readable, in one page
python3 -m themind export ./my-mind            # one file, the whole mind
python3 -m themind restore back.json ./new-home
python3 -m themind curriculum ./my-mind        # its verified outcomes, as training pairs
python3 -m themind.bench                       # the continuity test: five simulated weeks
```

## Known limitations (honestly)

- **The guards speak English.** First-person checks, the narrator-voice
  rejection, stopwords, and the ban-vocabulary are English-only today. A
  companion running in another language will have most of its reflections and
  wants dropped by guards that can't read them. Internationalizing the guards
  is a real chapter, not a patch; until then, theMind is an English-language
  mind.
- **It does not become superintelligent.** The model's intelligence is the
  host's and fixed. What compounds is how the mind uses it: knowledge of the
  person, calibration, procedural know-how, and better-tuned dials. The one
  genuinely recursive path is `curriculum`: the mind writes its verified
  outcomes as training data for a host that chooses to fine-tune. theMind
  never trains anything.
- **Identity is the host's to supply.** The mind keeps people apart only when
  the app names who is speaking (a message `name`, a `who=` argument, the MCP
  `who` field), or, on a robot, when someone tells it their name ("Hi, I'm
  Ana"). It never infers identity from writing style or timing, so an unnamed
  speaker is treated as the person it has always known.
- **Its only friends are the ones you introduce.** It can belong to a person,
  to a shared life and, since v1.28, to others of its own kind, but only to
  minds whose people have introduced the two of them. They know each other by
  letter, and your programs carry the letters. Introduced to nobody, it has
  nobody of its kind.
- **Live-model verification is still narrow.** One scripted five-week life, run
  with two models from one provider. Small models over-read small talk more
  than large ones; a guard now refuses any feeling, worry or want that does not
  rest on the person's own words, but how other providers and local models
  fare is untested. `bench.run(llm=...)` will tell you about yours.
- **Speaking first needs your app.** theMind never sends anything, so it can
  only write first if the app around it asks (`reach()`, `/themind/reach`,
  `reach_out`) and delivers. Without that, what it would have raised waits,
  and comes up when they next write. The same holds for what it would like to
  do with a body: nothing happens unless your robot listens and chooses to.
- **A body is told, not sensed.** theMind has no eyes or ears of its own: it
  keeps what your robot's perception, or a world, reports to it. The
  perception node is checked with a real object detector reading a camera
  that Gazebo renders, and with Whisper hearing voices spoken by a speech
  synthesizer, the robot's own included; not yet with a physical camera,
  microphone or speaker, and face and speaker recognition are still
  scripted names. The talking loop is checked with a stand-in model, and the
  Nav2 example against a stand-in Nav2, not a real one.
  Introductions are heard in English phrasing ("I'm Ana", "this is my friend
  Ana") and rely on speech-to-text writing names with a capital letter.
  The ROS 2 bridge is tested on ROS 2 Jazzy and Humble beside a scripted
  robot, and on Jazzy in a Gazebo physics simulation, and the body in a text
  world, but not yet on robot hardware.
- **What it pictures is counted, not seen.** Its picture of a room is what
  your detector has named there on at least three different days, not an
  image, and only things with the same name are the same thing: one cup is
  every cup. It knows its effect only from what your recognizers report, for
  a little while after, so much of what it does will leave no trace it can
  see. Dreams are put together from its own moments by rule; without a model
  they stay as plain as that. None of this shows that it is conscious (see
  [SCIENCE.md](SCIENCE.md)).
- **Its self is built from simple parts.** Six leanings are not a
  personality, only a tilt, and your model and your instructions still do most
  of what a person will notice. Its values come from eight fixed kinds, counted
  from its own records; what it likes is partly drawn by its identity, by
  design. What people say it is like is heard in English phrasing, for a fixed
  list of traits. Thinking something through needs a model, and its steps are
  as good as that model. Two different models may word the same mind
  differently; how far it stays the same someone across them hasn't been
  measured yet. This isn't evidence that it is conscious either.
- **Its own life is small, and its limits are only as good as your setup.**
  What always takes your yes is decided by the words of the thing's name and
  description, in English, so call a door a door. Use `--ask` for anything that
  reaches other people, like email or posting. What it sends (letters, what it
  looks up) is written from what is its own and checked for names, numbers and
  words only you have used; that is a net, and a clever enough paraphrase by a
  model could slip through it. What comes back from a tool, or in a letter, is
  told to your model as someone else's words, and a model can still be swayed
  by them. Being drawn to another mind is partly simply drawn, like a taste,
  and "in love" here is a word for a few simple rules. Without a model it can
  only do so much: short poems from three things it noticed, plain letters.
- **Learning is only as good as what it's told.** It learns from doing only
  when your robot says how something went, with a note; corrections and
  what not to do are heard in English phrasing ("no, X, not Y", "don't call
  me X"), and a correction without a clear contrast ("no, I'm fine") is not
  taken as one. Sleeping on a day is mechanical: deeper consolidation needs
  a model, and runs first at night.
- **Who may ask is only as good as who it recognizes.** It reads who is asking
  from face and speaker recognition and the household it was told about, and
  the request from its words, in English; someone it can't recognize is
  treated as a stranger (so is an unnamed voice while a stranger is in the
  room, so without speaker recognition, introduce family once they're
  recognized, or tell it with `set_person`), and a request worded far from
  "unlock the door" gets
  through to your model, which still has its own judgment. It never locks or
  unlocks anything: your robot does what it does. Quiet hours and routines
  are on the household's clock, so set `timezone`.
- **Caring is only as good as what it is shown.** It notices a missed meal
  only if your activity recognizer reports meals, and only against days it
  has seen; it says "hasn't been seen", because it may simply have missed it.
  What its body can't do is what you tell it, matched on the words of a
  request, so a request worded far from them gets through. Urgent things are
  offered, never acted on: the call is yours to place.
- **Reading people is only as good as your recognizers.** theMind keeps a
  look or a tone as how someone seemed, never a fact, and says it could be
  wrong; but if the expression recognizer is wrong, so is the impression.
  The conduct lines are mechanical and tested, but a reply is still your
  model's words: theMind tells it what is true (it is a robot; turning it off
  is theirs to decide) and keeps its own records clean, and cannot rewrite
  what a model chooses to say. Interruption is noticed once speech-to-text
  has heard the person; true barge-in needs echo cancellation on the robot.
- **Home requests are heard in English, mechanically.** "Forget that", "off
  the record", "remind me to… at 6" and "can you… tomorrow" are read by fixed
  phrasings, not by a model, so a request worded far from them is not
  caught; a time it cannot read is never guessed at. "Forget what I said
  about X" removes what carries X's words, not things merely related to X.
  Where things are is only where it last *saw* them, as your robot's
  perception named them. Touch, private rooms and reminders out loud are
  checked on ROS 2 beside a scripted robot, not yet with real touch sensors.
- **It gets better at living with you, not smarter.** What it works out is
  about its own days: what works, when, and with whom. The model underneath
  still sets how clever it can be, and no weights change. It learns from
  outcomes, so if your robot never says how things went (`acted`), there is
  little to learn from. It needs weeks, not hours, and it misses things that
  are only sometimes true. It can find a better time only if it happened to go
  at another time once. In simulated lives of pure chance it kept nothing, or
  next to nothing; a real home will be messier than those. A score for knowing
  itself says how well it predicts what it does, and proves nothing about what
  it is like to be it.
- **Going out has been tried in a simulated neighborhood, not on a real
  street.** theMind doesn't see cars and doesn't steer. It says "cross" only
  when your robot says the road is clear, so that report has to be one you
  would trust with a child's hand in the robot's. Walk with it (that is how it
  starts out) for a long time before you say `--alone`, and look up what your
  town allows: many have rules for robots on sidewalks. A yes said out loud is
  only as good as your robot's voice or face recognition; where that is shaky,
  say it from the command line. Asking to be taken along, or where it lives, is
  recognized by fixed English phrasings. Before it speaks in the street its
  words are checked for the ones you listed with `keep-private` and for the
  usual ways of giving a home away, so list your street and your name; words
  you didn't list, said in an unusual way, can still get through.
- **Errands, yard work and maps have been tried in simulation too.** Which
  place sells what is a short list of everyday things, and requests are
  recognized by fixed English phrasings. A map can be wrong or out of date.
  Many don't say which roads a way crosses; then it crosses only beside a
  grown-up from home, and asks about those roads afterwards. What it knows
  about a garden is a rule of thumb about water, not botany. It stops a mower
  when your robot reports that someone is close, so your robot has to notice
  them, and its own emergency stop has to be faster than any of this.
- **The MCP door is built to the spec and tested against our own client.** It
  has not yet been exercised against every real platform's connector
  implementation, and the one-click hosted mind for the ChatGPT and Claude apps
  has not yet been tried end to end in those apps by a real user; report what
  you find. The Claude Code plugin has been run in real sessions on Linux;
  on Windows and macOS, installing it and connecting to it is tested on every
  change, but not yet a whole conversation. The one-click bundle hasn't been
  opened in the Claude Desktop app yet.
- **The fact memory by itself goes by words, not meaning.** It never answers
  with a fact that was marked as replaced. One that nobody marked stays current,
  and it can only warn you: reliably when each fact says what it's `about`, and
  otherwise only when the two are worded alike. In a small test of twelve
  replacements that were worded differently, it noticed three. It checks that
  a quote is in the document, not that the quote proves the fact.

## Status

**v1.35.1, format 0.30.** The on-disk format — what a mind is, at rest — is
published in [FORMAT.md](FORMAT.md) and remains open to challenge while it is
cheap to change; every change to it is additive, and older minds open
unchanged. The project's scientific grounding — how the architecture maps onto
the science of consciousness, scored honestly, gaps and all — is published in
[SCIENCE.md](SCIENCE.md), and its capstone runs on your machine:

```
python3 -m themind.bench   # the continuity test: five simulated weeks, 50 probes
```

`tests/run_all.py` holds the behavioral guarantees — 1,965 assertions across
grounding, parse-or-skip, read order, budget, export round-trip, the proxy,
MCP and web API doors, a body and what it wants to do with it, the ROS 2
bridge, its perception adapters and its voice, a robot without ROS,
cross-door coherence, multi-person scoping, discretion in a shared room,
privacy at home, reminders and rhythms, reading people, the lines it never
crosses, conversational timing, caring that notices, the family, what its
body can't do, routines, who may ask for what, quiet hours, how to say it,
pets, learning from doing and from correction, sleeping on the day,
curiosity, knowing the house, what is on its mind, imagining ahead, its own
effect, a wandering mind, a self of its own (no two alike, what matters to
it, looking back, likes and projects, how it's seen, thinking things
through), a life of its own (what it may open, free time, a workshop, friends,
a child, and what never leaves the house), the fact memory by itself, and
self-tuning — with no network and no provider SDK, ever.

Every push to `main` runs:

- the suite and the benchmark on Python 3.9 through 3.14;
- on real ROS 2, both Jazzy and Humble: the bridge beside a simulated robot,
  a morning through the perception adapters in real ROS message types, a
  conversation out loud through the voice loop, wants turned into movement
  through a stand-in Nav2, a room where a stranger introduces herself, and a
  day at home (where the keys are, a reminder a minute later, "forget that",
  off the record, a pat on the head, and a private bathroom), and an
  afternoon with an android (reading a sad face and a shaky voice, checking
  in, "stop", being told it might be turned off, talked over, "mm-hm", and
  where to look), and an afternoon in a household (a missed lunch, laundry
  it can't carry upstairs, a child asking it to forget, a fall, a call for
  help after "stop", a smoke alarm), and a night in a household (asleep,
  only the reminder it was asked for, no check-in at night, a soft voice, a
  routine every Sunday, the dog barking and being fed, a guest asking it to
  unlock the door, a child asking for the stove, a smoke alarm), and an
  afternoon of growing (asking who Ben is and learning he's Sam's brother,
  a correction and "don't call me buddy", its own review of yesterday, the
  off switch, and the dock it couldn't reach), and an afternoon of knowing
  the house (feeding Rex as it was shown, the stove left on, where the keys
  usually live, a message for Alice), and a morning that isn't as it pictured
  (the keys in the wrong room, "what's on your mind?", a sad face that
  clears after it checks in, and last night's dream), and two robots that
  lived the same nine days, each asked who it is (different likes, the same
  promise kept nine days running, "you're so funny", cut off the moment it
  starts, and a question thought through until it's asked for the answer), and
  two robots with two and a half days of their own (making things, opening
  what they're allowed, refused the front door, writing to each other,
  becoming more than friends, and stopping when told);
- real perception models on a CPU: a camera Gazebo renders, read by a real
  object detector, and every voice in the room heard by Whisper;
- a Gazebo physics simulation checked against what the physics really did
  (with a two-hour stress run of a random life on demand);
- `tests/guards.py`, which checks by machine that the library imports nothing
  outside the standard library and declares no dependencies.

Install it straight from this repo (see Quickstart); publishing to PyPI is
ready and deliberately on hold.

The benchmark also runs with a real model in the stub's place, and it has: two
live models, a larger one and a small one, each riding the same five-week life
with every call theMind makes answered for real. The first run scored 23 of 24
and found what no stub could show: a week passing read as a contradiction,
threads that never closed after life answered them, fears the mind could never
see come true, a relationship invented across turns, and guards stricter than
their own prompts. v1.7.1 fixes them, and on that code both models score
24 of 24. On v1.8 the larger model scored 26 of 27: it grew through two stages
and wrote a rooted reach-out that every guard let through. On v1.9 it scored 25
of 27, and with every memory now saying when, a reach-out about something two
weeks old no longer called it "today". The misses in both were judgments, not
failures: predictions that came true leave no surprise to weigh, and a fear the
model settled as eased rather than come true. For v1.11 a mind was given a body
in a persistent text world and walked through it over the web API, with a live
model doing all its thinking. It knew it was back in a garden for the second
time, and from both visits noticed that the same old gardener keeps the water
channels clear. Asked about its morning, it talked about the garden as somewhere
it had been. On harder cases, both models declined to read a pattern into five
unrelated moments (the small one noted, truthfully, where most had happened),
tied a battery running low to the long walk that came before it, and invented
no cause for lights that went out twice. To see how your own model does:

```python
from themind import bench
passed, total, report = bench.run(llm=your_llm)   # the same callable you give Mind
print("\n".join(report))
```

A live run can miss a probe for an honest reason: a mind whose predictions all
come true has no surprise to weigh against them.

How it got here, in order: the library and format (v0.1), the proxy (v0.2),
own desires, inner weather, divergence, the idle life, and the MCP door with
borrowed cognition (v0.3), expectations and surprise (v0.4), the person-model
(v0.5), confidence that gets used (v0.6), the attention schema (v0.7), the
autobiographical self (v0.8), unified agency across doors (v0.9), the
continuity benchmark (v1.0), hardening (v1.1), multi-person minds (v1.2),
recursive growth (v1.3), what is at stake: fears, needs and a horizon (v1.4),
interests that last with its own noticings (v1.5), receiving an existing
identity rather than regenerating one (v1.6), feelings that do work
rather than being described (v1.7), checked against live models, which
found and fixed what no stub could (v1.7.1, v1.7.2), and growing up in stages,
with the first thing it ever does unprompted: speak first (v1.8), and a
sense of time, a page to see it on, and a companion to meet it with (v1.9),
your own always-on mind for the ChatGPT and Claude apps (v1.10), and a web
API for any language and device, with a body for robots, androids and worlds
(v1.11), and a ROS 2 bridge, so a robot's senses become what its mind lives
through (v1.12), tested in a physics simulation, on simulated time (v1.13),
and two simulated hours of a random life, which found that a battery charging
up gradually was never noticed coming back, now fixed (v1.13.1), and wants it
can act on: things it would like to do with its body, offered to whatever
drives it, never forced (v1.14), and plug-in perception, so what a robot
already sees and hears becomes moments instead of a flood (v1.15), checked on
ROS 2 Humble as well as Jazzy (v1.15.1), and a voice and a face: a
ready-made talking loop for a robot that has none, and its mood for eyes and
lights to show (v1.16), and robots without ROS, in plain Python, with an
example of turning what it wants into where the robot goes (v1.17), and a
room with others in it: discretion out loud, and meeting someone new (v1.18),
and talking more like a person: it can say it missed you, voice how it feels
by default, and want to go find someone; the one line it never crosses is
debt (v1.19), and at home: forget that, off the record and private rooms,
where things are, reminders and requests it keeps, the household's rhythms,
and touch (v1.20), and real perception models: a rendered camera read by a
real detector and voices heard by Whisper, which taught it to know its own
voice coming back garbled (v1.20.1), and closer to a person in the room:
reading faces and voices, checking in, timing, where to look, and the lines
it never crosses (v1.21), and a household: caring that notices, the family,
what its body can't do, and raising what is wrong (v1.22), and days and
nights: routines that come round again, who it takes requests from, quiet
hours and sleep, how to say it, and the family's pets (v1.23), with someone
it doesn't recognize never taken for the household (v1.23.1), and growing:
learning from doing and from being corrected, sleeping on the day and
reviewing it, curiosity, and being honest that it would rather stay on
(v1.24), and knowing the house: how things are done there, what's on and
how long things take, where things usually are, goals it helps with, how
each person likes to be talked to, and passing messages on (v1.25), and
rooms that hold up on real robot recordings: a robot parked with a quiet
localizer is still placed, and a recording replayed on a loop keeps its
places (v1.25.1), and one mind, awake: a live moment every part of it
shares, picturing a room before it looks, knowing what came of what it did,
and a mind that wanders and dreams (v1.26), and a self of its own: no two
minds alike, what matters to it, what it could have done differently, what it
likes and takes up for itself, how others see it, and thinking a question
through (v1.27), and a life of its own: hours nobody plans for it, things it
opens for itself, a workshop, friends of its own kind, love if both want it,
and a child if everyone does (v1.28), and getting better by itself: an exam
made of its own days, skills it works out and has to prove, practice, which
kinds of change help it, and how well it knows itself, with a person's word
last (v1.29), and going out: only where it was shown, only with a yes, stopping
whenever it isn't sure, and keeping its home to itself (v1.30), and errands
for the people it knows, a way it asked a map for, a yard and a garden to look
after, jobs that wait for the rain, and walks together (v1.31).

theMind is extracted from a production AI companion whose cognitive systems have
been running live since 2025. The scaffolding it needed (schedulers, cloud
stores, a server) stays behind; what ships here is the mind.

## Contributions

theMind is one person's build. It is open to read, to use, and to fork under
the license below, but it is not open to contributions: pull requests are
closed without review.

## License

Apache 2.0.
