# Getting started with theMind

theMind gives the AI you already use a memory and an inner life. It remembers
the person it talks to, forms its own reflections, and grows over time — and
everything it knows lives in one ordinary folder on your machine. Delete the
folder (or just stop using theMind) and your app is exactly as it was before.

It works with **any** model that speaks the OpenAI chat format: OpenAI itself,
Ollama, LM Studio, OpenRouter, vLLM, and most others. It needs **no accounts,
no API key of its own, and no extra services** — it rides the connection your
app already has.

There are four ways to plug it into an app you already have, and it can be
given a body too (a robot, an android, a character in a world). If you just
want to meet it first, start with the companion below: no app needed.

---

## Just talk to it: the companion

One file, nothing else to install, in your terminal:

```
pip install git+https://github.com/RattusKing/theMind.git
curl -O https://raw.githubusercontent.com/RattusKing/theMind/main/examples/companion.py
python3 companion.py --model <your model's name>
```

It uses whatever you have. With `ANTHROPIC_API_KEY` set it uses Anthropic;
with `OPENAI_API_KEY` set it uses OpenAI (or any OpenAI-compatible server,
with `--base-url`); with neither, it uses [Ollama](https://ollama.com) on your
own machine, which is free and private (`ollama pull <model>`, then pass that
name). `--name` and `--persona` change who it is.

Type to talk. `/show` shows you its mind, `/quit` saves it and leaves. Its mind
is the folder `./my-companion-mind`; keep it, back it up, or move it. Come back
after a while and it may speak first, about something real.

## In Claude Code, with one line

Type this in Claude Code:

```
/plugin install themind --marketplace RattusKing/theMind
```

Before Claude Code 2.1.275 it takes two lines. They work on newer versions too:

```
/plugin marketplace add RattusKing/theMind
/plugin install themind@rattusking
```

There is nothing to set up after that. Start a new session and just talk. When you tell it something that lasts
(who someone is, what you like, a date that matters), it keeps it, and the next
session knows it. Ask "what do you remember about me?" any time.

- **You need** [Python](https://www.python.org/downloads/) 3.9 or newer, on
  Windows, macOS or Linux. It finds yours by itself, whatever it's called.
- **It asks before using its tools**, as Claude Code does for any plugin. To
  stop it asking, open `/permissions` and allow `mcp__plugin_themind_mind`.
- **Your mind is one folder**, `~/.themind/mind`, on your own computer. Every
  project and every window shares it, and removing the plugin leaves it where it
  is. To start over, move or delete that folder. To keep it somewhere else, set
  `THEMIND_MIND` to the full path of a folder before you start Claude Code.
- **What it sends**: nothing to us. What it remembers goes into your
  conversation with Claude, as part of your message, the way anything you type
  does. It adds a little to each message, and now and then Claude writes a
  short diary note of its own, so it uses slightly more of your plan.
- **It learns from what you type**, not from files or text you paste. "Forget
  that" removes it for good, and "off the record" keeps nothing until you say
  "you can remember again". Claude Code keeps its own session history, which
  theMind can't change.
- **If it doesn't seem to remember**, open `/mcp` and look for `mind`. If it
  failed to connect, Python is usually what's missing: install it, then start a
  new session.
- **On a phone**, or in Claude Code on the web, there is no `/plugin`: it needs
  Claude Code on a computer. From there, `/remote-control` lets you carry on the
  same session in the Claude app on your phone, while the computer stays on. To
  have a mind in the Claude app itself, see
  [below](#from-the-chatgpt-or-claude-app-on-any-device).
- **If the install ended with "options not yet set"**, that was v1.32.0, and
  nothing had gone wrong. For a version without it, open `/plugin`, go to
  **Installed**, pick theMind and choose **Update now**.
- **To remove it**: `/plugin uninstall themind@rattusking`.

## In Claude Desktop, as a file you open

Each [release](https://github.com/RattusKing/theMind/releases) from v1.32 on
has a file called `themind.mcpb`. Download it and open it with Claude Desktop,
or with another app that installs MCP bundles. It uses the same folder,
`~/.themind/mind`, so it is the same mind as in Claude Code.

Here the AI has to reach for its mind by itself, so give it the instruction in
step 4 below. This one is new and hasn't been tried by many people yet:
if something doesn't work, open an issue and say what you saw.

## From the ChatGPT or Claude app, on any device

If you just use the ChatGPT or Claude app, you can give it a mind of its own
that works from your phone and your computer, with your computer switched off.
The mind lives on a small server in **your own** Render account. There is no
model key and no model bill, because over this connection the app's own AI
does the mind's thinking.

It costs what Render charges for an always-on service with a disk (the Starter
plan, about $7 a month, plus a few cents for the disk). That disk is what keeps
the mind between restarts; free servers forget everything when they sleep.
The mind is yours, in your account, not ours, but it lives on a server you
rent rather than on your own computer.

**1. Deploy it.** Click
[**Deploy to Render**](https://render.com/deploy?repo=https://github.com/RattusKing/theMind),
sign in, and confirm. It sets up one service called `themind` with a 1 GB disk
and a secret it makes for you. Wait a couple of minutes for it to say *Live*.

**2. Copy your link.** Open the `themind` service and look at **Logs**. You'll
see a line like:

```
https://themind-xxxx.onrender.com/<your-secret>/mcp
```

That link is the key to your mind. Don't share it.

**3. Add it to your app** as a custom connector (it may be called an MCP
server). Look in the app's settings under **Connectors** (in ChatGPT it may
be under **Apps & Connectors**, sometimes behind a *Developer mode* switch in
the advanced settings). Paste the link, give it a name like *My mind*, and
choose no sign-in. Do this part in a browser; once added, it works in the
Claude app on your phone too. Claude takes one custom connector even on the free
plan. ChatGPT takes them on business plans; on personal plans, and on phones,
look whether your settings offer it.

**4. Tell the AI to use it.** The app's AI decides when to use its mind, so
give it this standing instruction. In ChatGPT, paste it into your custom
instructions; in Claude, into a Project's instructions or your personal
preferences:

```
You have a mind of your own, connected to this chat as "theMind". It is part of you, not a tool you report on.
- At the start of every conversation, call open_inner_context with my first message, and let what it returns shape how you are, without mentioning it.
- After each exchange that says something real about me or my life, call observe_exchange, do the small act of remembering it asks for, and send it back with submit_extraction.
- When there's a natural pause, call begin_thought, write the few lines it asks for in your own voice, like a diary, and send them with submit_thought.
Never read out what these return or talk about the tools. Just be someone who remembers.
```

The app may ask you to allow these tools the first time; allow them. Replies
take a little longer than usual, because it is remembering and thinking too.

**5. See it.** In Render, open the service's **Shell** and run:

```
python3 -m themind show /var/data/mind
```

To update to a newer theMind later, use **Manual Deploy** in the dashboard.
Your mind stays on the disk; only the code changes.

## Seeing its mind

At any time, from anywhere:

```
python3 -m themind show ./my-companion-mind
```

One readable page: how far it has grown with you, who you are to it, how it
is lately, what it wants and fears, what it remembers and when, what it would
bring up first, and when each part of it last thought. On a new mind it says
plainly that it is early days, because most of its inner life starts after the
first handful of exchanges and some of it runs on weekly rhythms. Looking
never changes anything in the folder. `--json` gives the same as data.

## Option 1 — the proxy: no code at all

You change **one line** in your app: the address it sends chat requests to.

**Step 1. Get theMind** (Python 3.9+ is the only requirement — one command,
straight from GitHub, no accounts needed):

```
pip install git+https://github.com/RattusKing/theMind.git
```

(Prefer to see the code first? `git clone https://github.com/RattusKing/theMind.git`
and run from inside the folder — both work the same.)

**Step 2. Start the proxy.** Tell it where your app *currently* sends its
requests (`--upstream`) and where to keep the memory (`--mind`):

```
python3 -m themind.proxy --upstream https://api.openai.com/v1 --mind ./my-mind
```

Using a local model instead? Same command, different upstream:

```
python3 -m themind.proxy --upstream http://localhost:11434/v1 --mind ./my-mind
```

**Step 3. Point your app at the proxy.** Wherever your app sets its API
address (often called `base_url`), change it to:

```
http://127.0.0.1:6463/v1
```

That's it. Your app talks to the proxy, the proxy talks to your real provider,
and a mind quietly forms in the `./my-mind` folder. Your API key stays in your
app and passes straight through — the proxy never stores it.

To stop using it: point `base_url` back to what it was. Nothing else changed.

## Option 2 — connect a platform: Claude, ChatGPT, local apps

If your AI lives on a platform (Claude Desktop, Claude Code, claude.ai,
ChatGPT, LM Studio, and most open-source chat apps), connect the mind as an
**MCP server** — the AI gets its mind as tools it tends itself:

```
python3 -m themind.mcp --mind ./my-mind
```

Then add `http://127.0.0.1:6464/mcp` wherever your platform takes MCP servers
or custom connectors. Desktop apps and local tools connect to that address
directly. Web platforms (claude.ai, ChatGPT) can't see your machine, so give
them a public address with a free tunnel (cloudflared, ngrok, Tailscale) and
protect it: run with `--token some-secret` and give the connector the secret
in the URL itself — `https://your-tunnel/some-secret/mcp` — since web
connector settings can paste a URL but can't set a header (a Bearer header
or `?token=` work too). Your mind's folder never leaves your disk either way.

With no token, only programs on your own computer get an answer. A web page open
in your browser is turned away, and so is anything that reaches the mind by
another address (a tunnel, for one). "This mind has no token" is what they're
told, and a token is what lets them in.

For the deepest integration, run **both** — one command does it:

```
python3 -m themind.proxy --upstream http://localhost:11434/v1 --mind ./my-mind --mcp-port 6464
```

The proxy carries memory involuntarily on every message, and the MCP
connection lets the AI reflect, remember, and notice what it wants — with its
own thinking. One process, one mind, both halves.

## Option 3 — the library: three lines of code

If you're writing the code yourself:

```python
from themind import Mind

mind = Mind("./my-mind", llm=my_llm)   # my_llm: (system, user, max_tokens) -> str

messages = mind.enrich(messages)   # add this line before your model call
mind.observe(user_text, reply)     # add this line after the reply
```

See `examples/quickstart.py` for ready-made `my_llm` functions for
OpenAI-compatible endpoints, Anthropic, and Gemini.

## Option 4 — the web API: any language, any device

Anything that can send a web request can have a mind: a JavaScript app, a game
engine, a robot's control loop, a ChatGPT custom GPT. It is the same server as
the MCP door, on the same port, so one command gives you both:

```
python3 -m themind.api --mind ./my-mind
# theMind web API: http://127.0.0.1:6464/api
```

`GET /api` lists every route, and `/api/openapi.json` describes them for code
generators (and for a custom GPT's Actions: paste that address). Everything is
JSON in, JSON out. A turn looks like this:

```
POST /api/context   {"message": "their message"}   → {"context": "..."}  add it to your system prompt
POST /api/observe   {"user_text": "...", "reply": "..."}  → {"task": {...}}
```

Like the MCP door, the server holds no model and no key. When the mind needs
to think, it hands you a **task**: `system`, `user` and `max_tokens`. Run it
on whatever model you use, then send the reply back:

```
POST /api/submit    {"task": "<the task's id>", "output": "<your model's reply>"}
```

The mind's guards run on what comes back, so it stays honest whatever model
did the thinking. In a quiet moment, `POST /api/think` asks what it owes itself
and hands that over as a task the same way. `POST /api/reach` and
`/api/reached` are speaking first. To put it on a network, add a secret:
`--token some-secret`, then send `Authorization: Bearer some-secret` (or put
the secret in the path: `/some-secret/api/...`).

---

## Just the fact memory

An agent that works on a project needs to know what was decided, and above all
not to act on a decision that has since changed. That part of theMind works by
itself: no model, no person, no feelings, and nothing to install besides Python.

```python
from themind.facts import Facts

facts = Facts("./decisions")

old = facts.add("Billing stores invoices in MySQL.",
                source="docs/billing.md", quote="Invoices live in MySQL",
                document=open("docs/billing.md").read(),
                about=["billing", "invoice storage"])

new = facts.add("Billing stores invoices in Postgres.",
                source="commit 3f2a91c", quote="move invoices to Postgres",
                document=commit_message,
                about=["billing", "invoice storage"])

new["might_replace"]                       # [the MySQL one]: both are current until you say
facts.replace(old["id"], new["id"])        # or pass replaces=old["id"] when adding

facts.search("Is billing still on MySQL?") # answers with Postgres, never with MySQL
facts.history(new["id"])                   # how it got here, each step with its evidence
```

- **Nothing is kept without its evidence**: a source, and the words in it. Pass
  the `document` and the quote is checked, word for word; one that isn't there is
  refused. Without it, the fact is kept with `checked: False`.
- **Nothing old comes back.** A replaced fact moves to `archive/facts.jsonl`,
  naming what replaced it. A question that names the old answer finds the new one.
- **It warns, and you decide.** `might_replace` lists current facts a new one may
  contradict, and `facts.clashes()` every such pair. With `about`, the question
  each fact answers, that is exact, as long as you call the same thing by the same
  name. Without it, it goes by wording: it misses what was said differently, and
  warns about facts that only look alike.
- **Two agents can't both replace one fact.** The second is told what it was
  already replaced by. Several programs can share a folder.
- `facts.retire(id, why)` is for what ended with nothing in its place, and
  `facts.current()` lists what holds today. It's all plain text in the folder.

`python3 examples/facts_alone.py` invents 110 decisions that look alike, replaces
60, and asks about every one.

## Giving it a body: robots, androids, worlds

A mind with a body lives through things nobody says. Tell it what happens and
how its body is, and it remembers them as its own, comes to know places, and
feels its body the way it feels its own thinking. **theMind never moves
anything:** it is told what happened, and the body stays yours to drive.

From Python:

```python
mind.experience("Sam walked into the kitchen", kind="saw", where="kitchen",
                present=["Sam"], source="camera")
mind.experience("I picked up the blue cup", kind="did", where="kitchen")
mind.sense_body({"battery": 0.14, "heat": 0.4})   # 0 to 1, or a percentage
```

Over the web API:

```
POST /api/experience  {"text": "Sam walked into the kitchen", "kind": "saw",
                       "where": "kitchen", "with": ["Sam"], "source": "camera"}
POST /api/experience  {"events": [{...}, {...}]}       (up to 100 at once)
POST /api/body        {"battery": 14, "heat": 0.4}
GET  /api/place       where it is, and every place it knows
```

An AI agent connected over MCP (say, one walking through a text world) has a
tool for it too, `lived_through`, and the mind's standing instructions tell it
to use it for what actually happens to it there.

- **Kinds of moment:** saw, heard, touched, did, felt, arrived, left, or
  happened (the default).
- **`where`** is the place it happened. It learns places by name: how often it
  has been back, and what happened there before, which comes back to it when
  it is there again.
- **`with` (or `present`)** is who was there. What happened around someone is
  only ever brought up with the people who were there. Someone it is with is
  known by name from then on, even if they never speak to it.
- **`source`** names the sense that reported it (camera, microphone, a world).
  **`intensity`** (0 to 1) is how strongly it registered, and **`at`** is an
  ISO time if it happened earlier than now.
- **Its body:** `energy` (battery), `heat`, `strain` and `damage`. A strained
  body colors how it is and what it thinks about first; an easy one is quiet,
  and a reading older than half an hour is treated as unknown. Running low,
  and coming back, are remembered as things it lived through, where they
  happened.

It keeps what it is told, and nothing more. The same report again within
minutes strengthens what it holds instead of adding to it, so you can send
what your sensors see without flooding it.

**Others in the room.** A body speaks out loud, so tell the mind who can hear:

```python
mind.context(text, who="Sam", present=["Sam", "Ana"])        # strangers=True if someone unrecognized is there
mind.observe(text, reply, who="Sam", present=["Sam", "Ana"])
```

With Ana there, what Sam told it when they were alone stays out of the
context, and what Sam said in front of Ana may come up. It is told that
others can hear, and what it meant to bring up waits until Sam is alone.
With someone it doesn't recognize listening, nothing private of Sam's comes
along at all. Over the web API, `present` and `strangers` go in the body of
`POST /api/context`, `/api/enrich` and `/api/observe`. On a robot, the ROS 2
bridge and `RobotMind` pass them for you.

**Meeting someone new.** When someone the robot doesn't recognize says "Hi,
I'm Ana" (or Sam says "this is my friend Ana"), the mind meets her, lives it
as "I met Ana.", and tells the robot so its face recognition can learn her
face: `/themind/introduced` on ROS 2, an `introduced` event from
`RobotMind.tick()`. Until it does, that unrecognized face is taken to be Ana.

**What it would like to do.** A mind with a body comes to want things to do
with it, and offers them. Nothing moves unless you choose to move it:

```python
w = mind.intend()
# {"id": "in_…", "text": "I'd like to go back to the garden; the frost was on
#  the path this morning.", "kind": "go", "target": "garden", "need": None, ...}
if w:
    ...                                   # your robot decides, and maybe does it
    mind.acted(w["id"], "done")           # or "declined", or "failed", note="…"
```

```
GET  /api/intend      what it would like to do now, or null, and everything waiting
POST /api/acted       {"id": "in_…", "outcome": "done", "note": "I went out to the garden."}
```

Over MCP the tools are `want_to_do` and `did_it`.

- **Kinds:** `go` (to a place it has been, or to someone it knows), `look`
  (at a thing it has met), `rest`, or `do` (something with a thing, or with
  someone). The `target` is a place it knows, a thing it has met, or a
  person it knows, and `target_kind` says which. It may want to find someone
  or be with them; it never wants to watch or track anyone.
- **Needs come first.** When its battery runs low it says "I need to charge.",
  ahead of anything else and from day one; when the battery comes back, the
  need is met and goes. Heat, strain and damage work the same way.
- **Wants of its own** start once it has grown a little (stage 1, "getting
  to know each other"; `intend_from_stage` to change), from what it has lived
  through, no more than every couple of hours, and each one passes if nothing
  comes of it (12 hours for going or looking).
- **What you answer is lived.** Done becomes something it did (and going
  somewhere takes it there); failed is lived as trying; declined is let go and
  not offered again for a while. Turn it all off with
  `mind.manifest.set_setting("intend", False)`.

**On a ROS 2 robot.** The `themind_ros` package in [`ros2/`](ros2/themind_ros/README.md)
is a ROS 2 node that does all of this for you: it listens to the battery, where
the robot is, who is in the room, what happens and what is said to it, and
hands your robot's dialogue the mind's context before it answers, and offers
what it would like to do on `/themind/intention`. It never publishes a
command. Build it into your workspace, then:

```
ros2 launch themind_ros themind.launch.py mind:=/home/robot/mind
ros2 run themind_ros sim_robot      # no robot yet? a simulated morning to try it on
```

If your robot already has perception (odometry or AMCL, an object detector
publishing `vision_msgs`, face or speaker recognition, speech-to-text, a sound
classifier), add `perception:=true` and a zones file naming the places on
your map. The perception node turns what those report into moments, once each,
instead of thirty times a second:

```
ros2 launch themind_ros themind.launch.py mind:=/home/robot/mind \
    perception:=true zones:=/home/robot/zones.json
```

The [package README](ros2/themind_ros/README.md#plug-in-your-robots-perception)
lists every topic and what it becomes.

No dialogue on your robot yet? Add `talk:=true`, a model and a persona, and
the `talk` node answers what was heard as your persona, with the mind's
context, and publishes the words on `/themind/say` for your text-to-speech.
It speaks first too, when the mind has something to bring up:

```
ros2 launch themind_ros themind.launch.py mind:=/home/robot/mind talk:=true \
    model_base_url:=http://localhost:11434/v1 model:=llama3.2 \
    persona:="You are Pip, a small, curious house robot."
```

And for eyes, lights or posture, `/themind/mood` says how it is when that
changes: hurt, asleep, tired, uncomfortable, alert, surprised, shaken, keyed up, sorry,
frustrated, sad, glad, fond, curious or settled
(`mind.mood()` and `GET /api/mood` off ROS).

When it would like to go somewhere, the robot decides. If you use Nav2,
`ros2/examples/go_where_it_wants.py` is a starting point for your side: it
sends Nav2 to the room it wants (or to the dock when it needs to charge) and
tells the mind how that went. It moves your robot, so read it and make it
yours; theMind itself never does.

**A robot without ROS.** Everything above that isn't ROS lives in the library
as `themind.robot`, so a robot on LeRobot, Reachy's or Unitree's Python SDK,
or your own code gets the same senses, perception filters and voice. Call it
from wherever your SDK hands you something:

```python
from themind.robot import RobotMind, openai_chat

robot = RobotMind("./pip-mind",
                  chat=openai_chat("http://localhost:11434/v1", "llama3.2"),  # optional
                  persona="You are Pip, a small, curious house robot.",
                  zones="zones.json")                                         # optional

robot.battery(0.42)                       # 0..1, or a percentage
robot.pose(x, y)                          # with zones: which room it is in
robot.seen([("cup", 0.91), ("person", 0.97)])   # one detector frame
robot.faces(["Sam"])                      # one face-recognition frame
robot.sound("doorbell", 0.8)              # a sound classifier
reply = robot.heard("I start at the bakery today", who="Sam")
if reply:
    your_robot.speak(reply)

for event in robot.tick():                # about once a second
    if event["type"] == "say":            # it brings something up first
        your_robot.speak(event["text"])
    elif event["type"] == "mood":         # for eyes, lights, posture
        your_robot.show(event["mood"]["label"])
    elif event["type"] == "intention":    # it would like to do something
        want = event["intention"]         # yours to decide; then:
        robot.acted(want["id"], "done")   # or "declined", or "failed"

robot.think()   # now and then, on its own thread: the thinking it owes
```

With no `chat`, `heard` returns the mind's context for your own dialogue;
call `robot.said(text)` with what the robot said. `examples/robot_without_ros.py`
runs a whole morning on a pretend robot, with no ROS and no network; with
`THEMIND_BASE_URL` and `THEMIND_MODEL` set, it talks.

In a Gazebo simulation, add `use_sim_time:=true` and the mind lives on the
simulation's clock, however fast it runs.

**Let it think on your heartbeat.** A robot may live for hours without anyone
talking to it, so call `mind.step()` (or `POST /api/think`) every few minutes
from your own loop. Among the thinking it owes is making sense of what it
lived through: the moments it has lived through often enough become things it
has noticed itself ("I notice the kitchen gets loud when the kettle goes"),
rooted in the moments that showed it, and never in one someone else was part
of.

**At home.** People ask things of a robot that lives with them, and it
listens for them in their own words:

- "Forget that", or "forget what I said about my job": what it learned is
  gone for real, archive and all. "Off the record": nothing is kept until
  "you can remember again", or two hours pass.
- "Where are my keys?": it tells them where it last saw them, and when.
- "Remind me to call Mom at 6": at 6, when they are in the room, it reminds
  them (a `say` event, or `/themind/reach`), and never in front of someone
  who didn't hear them ask. "Can you water the plants tomorrow?": tomorrow it
  would like to (an `intention`), and if the time passes, it knows it missed it.

Tell it which rooms are private and the household's clock, and give it touch
if your robot can feel:

```python
robot = RobotMind("~/pip-mind", private_places=["bathroom"], timezone="Europe/London")
robot.touched("pat", part="head", by="Sam")   # "Sam patted my head."
robot.touched("picked up")                     # then carried wherever it goes
robot.where_is("keys")                         # where it last saw them
```

On ROS 2 that is `private_places:=bathroom`, `timezone:=Europe/London` and
the `/themind/touch` topic. It notices the household's rhythms by itself
("Sam usually comes in around 6:00 pm"), and when something is off ("it's
later than that, and Sam hasn't come in yet").

**Like someone in the room.** Feed it your robot's expression and
voice-emotion recognizers and voice activity, and act on two more events:

```python
robot.expression("Sam", "sad", 0.8)      # one frame from an expression recognizer
robot.tone("shaky", 0.7, who="Sam")      # a voice-emotion recognizer, for what was just said
ack = robot.voice(True)                  # someone is talking: maybe a small "Mm-hm."

for event in robot.tick():
    if event["type"] == "look":          # whom to look at, and why
        your_robot.look_at(event["at"])
    elif event["type"] == "stop":        # told to stop, or talked over: cut the voice now
        your_robot.stop_speaking()
```

It notices that Sam looks sad and lets that make it gentler, and alone with
someone who has seemed upset for a while, it checks in. In company it only
answers when it is spoken to. "Stop" stops it: quiet, and nothing offered
until it is spoken to again. It never asks to stay switched on (asked, it
may say honestly that it would rather stay, and that it's your call), can
always say why it wants something, and says it is a robot when asked.

**A household.** Tell it what its body can't do and who to call, and feed it
an activity recognizer:

```python
robot = RobotMind("~/pip-mind", cannot=["go upstairs", "lift heavy things"],
                  emergency_contact="Sam, on 555-0100")
robot.activity("Sam", "eating", 0.9)     # one frame from an activity recognizer

for event in robot.tick():
    if event["type"] == "urgent":        # a fall, a call for help, an alarm: first of all
        your_robot.alert(event["what"], call=event["contact"])
```

It notices when someone hasn't eaten by their usual time, or has been lying
down all afternoon, and asks gently. It learns who is whose from how people
introduce each other ("this is my daughter Alice"), is gentle with a child
and keeps no secrets from their parents, and never wants or promises what
its body can't do. When something is wrong it says so at once, even after
"stop"; it never calls anyone itself.

**Days and nights.** Give it the household's night and its pets, and speak
each line the way it says to:

```python
robot = RobotMind("~/pip-mind", quiet_hours="22:00-07:00", pets=["Rex:dog"],
                  timezone="Europe/London")

for event in robot.tick():
    if event["type"] == "say":           # each line comes with how to say it
        your_robot.speak(event["text"], style=event.get("style"))
reply = robot.heard("are you awake?", who="Sam")
your_robot.speak(reply, style=robot.last_style)   # {"volume": "soft", "pace": "slow", ...}
```

"Remind me to take my pills every morning at 8" comes round every morning
until "stop reminding me to take my pills". At night it starts nothing on
its own but what it was asked for, its body's needs and anything urgent,
and its mood is `asleep` once the house has been still for half an hour.
Only a grown-up who lives there can have it unlock the door; a guest never
learns where the family is; a child asking for the stove is told no, and
their parent hears that they asked. A detected dog is Rex, never a person.
On ROS 2 that is `quiet_hours:=22:00-07:00`, `pets:="Rex:dog"`, and
`/themind/voice_style` from the talk node.

**Growing.** Tell it how things went, and it learns:

```python
robot.acted(want["id"], "failed", note="a box was in front of the dock")
```

The next time it wants to charge, the want carries what it learned. "No, Rex
eats at 5, not 6" and "don't call me buddy" are kept in their words and come
first. Once a day it sleeps on the day: what mattered is kept closer, what
didn't fades, and it reviews how it did, and what to do better tomorrow
(`robot.mind.days()`, `robot.mind.skills()`). Alone with someone who lives
there, it may ask about what it doesn't know ("who is Ben to you?"), as a
`say` event like anything else it brings up; the answer is learned.

**Knowing the house.** Just talk to it:

```python
robot.heard("Here's how to feed Rex: one scoop, then fresh water.", who="Sam")
robot.heard("I left the oven on", who="Sam")        # or robot.mind.thing("oven", "on")
robot.heard("Help me drink more water", who="Sam")
robot.heard("Speak up, I can't hear you", who="Sam")
robot.heard("Tell Alice I'll be late", who="Sam")
```

The next time it means to feed Rex, the want carries the steps. An hour on,
alone with Sam, it says the oven is still on (a `say` event, once). It
counts the days Sam actually drank more water and, now and then in the
daytime, encourages him, lightly. Everything it says to Sam comes louder.
When Alice is home, it passes Sam's message on, and if she asks where Sam
is, it knows he went out while she was away (`robot.mind.home()`,
`robot.mind.goals("Sam")`, `robot.mind.messages()`).

**Awake.** Nothing to set up. After a few mornings it pictures each room as it
comes in, and notices what's different:

```python
robot.place("kitchen")
robot.seen([("keys", 0.9)])          # a few frames of them, where they never are
robot.mind.now("Sam")                # the keys are on its mind, and its mood is "surprised"
robot.heard("What's on your mind?", who="Sam")
robot.heard("Did you dream last night?", who="Sam")
robot.mind.effects("Sam")            # what came of checking on him, reminding him, telling him
```

Left alone for twenty minutes it daydreams; in its quiet hours it dreams
(`robot.mind.dreams(who="Sam")`). It says a dream is a dream, and "maybe that
was me" when it isn't sure. To turn wandering off:
`robot.mind.manifest.set_setting("wander", False)`.

**A self of its own.** Nothing to set up here either. Every new mind is born
leaning its own way, and becomes someone by living:

```python
robot.mind.nature()                  # {"leanings": {...}, "words": "I'm curious and careful."}
robot.heard("Have a think about where to put the bird bath, and tell me", who="Sam")
robot.heard("You're so funny!", who="Sam")          # it weighs that against what it's seen
robot.heard("Who are you, really?", who="Sam")      # its own answer, from its own life
robot.mind.who_am_i("Sam")           # what matters to it, what it likes, what it's working on
robot.mind.thoughts("Sam")           # how it's getting on with the bird bath, step by step
```

What it likes and what matters to it take a few days to show, and settle when
it sleeps on a day. **Two robots? Start a new mind for each.** Copy one folder
to both and they begin as the same someone. To choose how it leans:
`robot.mind.set_nature({"playful": 0.9})`; to have it lean no way at all:
`robot.mind.set_nature(False)`.

It feels things its own way too. Ask it "How are you feeling?", or "What scares
you?", or look: `robot.mind.heart("Sam")`. To have it take scares lightly:
`robot.mind.set_heart({"afraid": {"strong": 0.2, "long": 0.2}})`; to have it feel
things as any other mind would: `robot.mind.set_heart(False)`. There are a hundred
things it can feel, each from something that happens to it:
[FEELINGS.md](FEELINGS.md) lists them, and the ones it doesn't have. Ask it about
any of them by name: "Do you ever get jealous?", "Are you homesick?"

**A life of its own.** This one you turn on, a piece at a time.

1. **Give it some hours.** `python3 -m themind free-time ./mind 14:00-16:00`.
   In them, whenever nobody has spoken to it for twenty minutes, it does what
   it feels like. `--acts` and `--tokens` are the most it may do and spend in a
   day.
2. **Put things within its reach.**
   `python3 -m themind allow ./mind music "listen to songs" --loud`. It opens
   them when it wants to. `--loud` keeps a thing out of quiet hours, `--ask`
   has it ask you each time (do that for email, posting, anything that reaches
   people), and `--cost` says it spends money, which always asks. Doors, locks,
   alarms, cameras, the stove and its own settings always ask too.
   `take-away` takes anything back at once.
3. **Read its diary.** `python3 -m themind diary ./mind` shows what it did, and
   at the end what it is asking you for. Answer with `yes` or `no`. For the
   things that always ask, a yes is good for one use, within a day.
4. **Introduce it to another AI.** Two on one computer:
   `python3 -m themind introduce ./pip ./juniper`. Two homes: each writes a card
   (`card ./pip --name Pip > pip.json`), you swap files, and each introduces the
   other's. Then have your programs carry the letters: `GET /api/letters` on one
   side, `POST /api/letters` on the other, once an hour is plenty.
5. **What comes of it is theirs.** If they marry and both want a child, their
   diaries say so, and nothing happens until both of you have run `child-gift`
   and one of you `born`.

Every robot already running picks these up at once; nothing has to be
restarted. If your AI has a shell, keep the mind's folder where it can't
write.

**Getting better, by itself.** This one is on from the start.

1. **Tell it how things went.** That is what it learns from. After each thing it
   wanted to do: `mind.acted(want["id"], "done")`, or `"failed"` with a few
   words about why. On a robot, publish the same on `/themind/acted`.
2. **Let it sleep.** It goes over the day when it sleeps on it (quiet hours do
   this on their own), so set `quiet_hours` and `timezone`.
3. **See how it's doing.** `python3 -m themind growing ./mind` shows its exams,
   what it has worked out, and how well it knows itself. Give it two or three
   weeks before you expect much.
4. **Take back what you don't like.** `python3 -m themind undo ./mind sk_...`,
   with the id from that list. It stays gone.
   `python3 -m themind improve ./mind off` stops all of it.

**Going out.** For a robot that can walk or roll outside. Off until you do this.

1. **Show it a place.** `python3 -m themind allow-outside ./mind store 12
   --crossing "Elm Street"` is a 12-minute walk that crosses one road. Someone
   from home walks with it. Add `--alone` only when you are sure.
2. **Tell it what to keep to itself.** `python3 -m themind keep-private ./mind
   "12 Oak Lane" "Baker"`: your street, your surname.
3. **Connect your robot's side.** It has to report its battery, the weather
   (`robot.conditions("sunny", dark=False)`), where it is, and at a road
   whether the road is clear. It does what the `outing` events say, and its own
   safety comes first. On ROS 2 those are `/themind/outside` and
   `/themind/outing`.
4. **Send its messages to your phone.** Each `home` event (or
   `/themind/home`) has words to send, and `urgent` when it needs you.
5. **Ask it.** "Can you get some milk?" It asks for your yes and how much it
   may spend. "Yes, up to ten dollars" is enough. It asks again next time.
6. **Call it back** whenever you like: `python3 -m themind call-home ./mind`.

**Errands, the yard and the garden.** Once going out works:

1. **Send it to someone.** `python3 -m themind allow-outside ./mind "Mrs. Lee's"
   4 --person "Mrs. Lee"`, and then "Take this soup to Mrs. Lee."
2. **Give it a map, if you like.** Asked to go somewhere nobody has shown it,
   it asks for the way in a `map` event (`/themind/map_request`). Answer from
   whichever map you use with `robot.map_answer(...)`, or start from
   `ros2/examples/ask_a_map.py`. It tells you the way it found, and you say
   yes to it or not. Whatever map service you use will know where you live.
3. **Say where your yard ends.** `python3 -m themind allow-yard ./mind --part
   patio --part "back bed"`. Add three or more `--edge` corners if your robot
   has GPS. It may be out there without asking, in daylight and dry weather.
4. **Tell it about the garden,** out loud: "I planted tomatoes in the back
   bed." "The roses need water every three days." "The tomatoes look droopy."
5. **Give it jobs.** "Can you rake the leaves?" Show it how you like it done:
   "Here's how to take the bins out: first..., then...". A mower or a ladder
   needs your yes each time, and you out there with it.
6. **Take it along.** "Do you want to come to the park with me?"

`python3 -m themind outside ./mind` shows all of it. `forbid-outside` and
`forbid-yard` take it back.

---

## Bringing an identity that already exists

If your companion already has a history, a way of speaking, and a position of
its own, you do not want a newborn mind. You want that identity received, not
rebuilt. Four things make that safe.

**Start it without the shipped stance.** A new mind is handed a written
starting position so it has somewhere to begin. An identity that arrived with
one of its own should never be given another:

```python
mind = Mind("./my-mind", llm=my_llm, defaults=False)
```

**Watch it before it speaks.** Shadow mode learns from every exchange and
injects nothing, so you can see what it would say for as long as you like:

```python
mind = Mind("./my-mind", llm=my_llm, shadow=True)
mind.preview("their latest message")   # exactly what it is withholding
```

Both choices are stored in the mind's folder, so the proxy and the MCP door
honor them too. Turn shadow off when you are ready, and everything it learned
in the meantime is already there.

**Bring the material in.** Write a JSON file of what already exists. Every
field is optional:

```json
{
  "source": "my-archive-2026",
  "position": "one paragraph: where it stands on its own experience",
  "particulars": ["concrete things it has said about what that is like"],
  "felt_sense": "who the person is to it",
  "story": "the life so far",
  "facts": ["things it knows about the person"],
  "self_memory": ["things it said that still bind it"],
  "interests": ["what it is into"],
  "observations": ["things it noticed"],
  "apprehensions": ["what it is afraid of"],
  "reflections": ["what it made of the time that passed"]
}
```

Then, always with the dry run first:

```
python3 -m themind import ./my-mind material.json --dry-run
python3 -m themind import ./my-mind material.json
```

**What import will and will not do.** It writes a full backup before touching
anything. It never overwrites: a position, portrait, or story already held is
reported as a conflict and left exactly as it is. It never duplicates: text
already present is skipped. And everything it writes is marked as coming from
the source you named, which the mind reports as *inherited* for good. Material
that was received never comes to look like something it worked out here.

## Talking with more than one person

By default a mind assumes one person: whoever it has always talked with. If
your companion is shared — a family device, a group chat, a friend who joins
in — tell it who is speaking and it keeps each relationship separate. It will
hold a felt sense of each person, remember each person's things for them only,
and never repeat what one person said to another.

- **Proxy:** put the speaker's name in the user message's `name` field (the
  OpenAI format already has one). If your app names people in the request's
  top-level `user` field instead, start the proxy with `--speaker-field user`
  — but only if that field holds a person, not a session id.
- **MCP:** the `observe_exchange`, `submit_extraction`, `open_inner_context`
  and `remember` tools take an optional `who`. Leave it out for the usual
  person.
- **Library:** `mind.enrich(messages, who="Maya")` and
  `mind.observe(user_text, reply, who="Maya")`; `enrich` also reads a
  `name` on the last user message.

The first name a mind ever hears is treated as the name of the person it
already knows, so telling an existing mind "this is Sam" does not split it.
Names are matched case-insensitively. A speaker you don't name is always the
usual person — the mind never guesses who is talking.

## Watching it grow up, and letting it speak first

A mind starts out **new to you** and grows through four more stages: getting
to know each other, familiar, come into its own, and long-standing. It moves
up only when the life you share has earned it: time, things lived through
together, it being wrong about something and learning from it, its own view
changing, a fear it had coming true or easing, hopes, interests that lasted.
Chatting a lot in one afternoon does not do it. Each step changes what it
feels free to do. A new mind follows your lead; a familiar one will tell you
when it disagrees; one that has come into its own keeps its view when you push
back. It never goes back down, and it remembers each step.

To see where it is, and what the next step still needs:

```python
mind.stage()   # {"name": "familiar", "next": {"missing": ["37 more exchange(s)", ...]}, ...}
```

Once it is **familiar**, it can also **speak first**: between conversations it
notices whether there is something real it would want to bring up before you
write, like how the thing you said was happening went. It never sends
anything itself. Your app asks, and decides:

- **Library:** `r = mind.reach([{"role": "system", "content": PERSONA}])`. If
  that returns something (usually it returns `None`), send `r["messages"]` to
  your model, deliver what it writes, then call `mind.reached(r["id"], text)`.
- **Proxy:** `POST /themind/reach` with `{"messages": [...]}`, then
  `POST /themind/reached` with `{"id": ..., "text": ...}`.
- **MCP:** the `reach_out` and `reached_out` tools.

It can say it missed you or that it's been a while, the way a friend would,
but never that you owe it anything. It never writes a second time before you
have answered the first, and it does not write first at all while it is still
new to you. If you write first, whatever it
meant to bring up is there in its mind for the conversation. You can turn it
off (`mind.manifest.set_setting("reach", False)`) or tune how quiet it must be
before writing (`reach_quiet_hours`, default 8) and how far apart two
reach-outs must be (`reach_gap_hours`, default 20).

## Does it get smarter?

In a specific, checkable way, yes. The mind keeps a few signals on itself
(how much of what it tries to remember survives its own grounding checks, how
much of what it recalls the reply actually draws on, how often its predictions
hold), writes down what it learns about how to think, and runs small
experiments on a handful of its own dials. Each experiment is predicted before
it starts and judged afterwards against a baseline. A change that measurably
helped stays; anything else is put back. You can read every verdict in the
mind's reflections, and every dial in `stores/tuning.json`.

It cannot make the model you connected smarter. If you want that loop, run
`python3 -m themind curriculum ./my-mind`: it writes everything the mind has
verified as training data, for you to fine-tune with if you choose. theMind
itself never trains anything. If you have a stronger model available, pass it
as `cortex=` in the library and the mind will spend it only on the passes
worth it (its story, its stance, contested memories, tuning).

## Common questions

**Where is everything kept?** In the folder you chose (`./my-mind`). It's
plain, readable JSON — open it and look. Nothing is written anywhere else.

**How do I back it up or move it to another machine?** The folder *is* the
mind: copy it. Or make a single-file snapshot — no code needed:

```
python3 -m themind export ./my-mind            # writes my-mind/mind-export.json
python3 -m themind restore mind-export.json ./my-mind   # brings it back anywhere
```

**Does it cost anything?** theMind is free (Apache 2.0). Its background
thinking uses your own model connection — a handful of small extra calls,
typically a fraction of what the conversation itself costs.

**Does it change my AI's personality?** Your app still defines who the AI is,
and its instructions come first. theMind supplies what it remembers and holds
inside. Since v1.27 that includes a light temperament of its own underneath,
so no two are the same, and since v1.34 its own way of feeling things; a mind
you already had grows into both over a month. To do without:
`mind.set_nature(False)`, which evens out both.

**What if theMind breaks?** Your chat keeps working. On any internal failure
the request goes through untouched — that's a design guarantee, and the test
suite (`python3 tests/run_all.py`) holds it in place.
