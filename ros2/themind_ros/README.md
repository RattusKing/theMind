# theMind for ROS 2

A robot's senses in, a mind of its own beside it. This package is a ROS 2 node
(`bridge`) that listens to what your robot's other nodes report (its battery,
where it is, who is in the room, what happens, what is said to it) and turns
it into what its mind lives through. It is tested on ROS 2 Jazzy and Humble.

**It never commands anything.** Nothing it publishes moves the robot. It offers
context to your robot's own dialogue, says when there is something the mind
would bring up first, says what it would like to do with its body, and says
how it is, for a face or lights to show. What the robot does stays your
code's. If your robot has no dialogue of its own yet, the `talk` node is one,
ready-made.

## Install

theMind itself is plain Python with no dependencies. Install it for the Python
your ROS 2 uses:

```
pip install --break-system-packages git+https://github.com/RattusKing/theMind.git   # Jazzy (Ubuntu 24.04)
pip install git+https://github.com/RattusKing/theMind.git                           # Humble (Ubuntu 22.04)
```

(or put a clone on `PYTHONPATH`). Then put this package in your workspace and
build it:

```
cd ~/ros2_ws/src
git clone https://github.com/RattusKing/theMind.git
cp -r theMind/ros2/themind_ros .
cd ~/ros2_ws && colcon build --packages-select themind_ros
source install/setup.bash
```

## Run

```
ros2 run themind_ros bridge --ros-args -p mind:=/home/robot/mind
# or
ros2 launch themind_ros themind.launch.py mind:=/home/robot/mind
```

To let the mind think with a model on the robot, give it any OpenAI-compatible
endpoint, such as a local Ollama:

```
ros2 launch themind_ros themind.launch.py mind:=/home/robot/mind \
    model_base_url:=http://localhost:11434/v1 model:=<your model's name>
```

If the endpoint needs a key, set `THEMIND_MODEL_KEY` (or `OPENAI_API_KEY`) in
the node's environment. It is held in memory and never written to the mind.
Without a model the mind still lives through everything, and its thinking is
handed out over the web API for whatever model your robot has.

## What it listens to

All `std_msgs/String` except the battery.

| Topic | What to send |
| --- | --- |
| `/battery_state` | `sensor_msgs/BatteryState`: charge over capacity when it has both, else its `percentage` (0..1, or out of 100 once it has said anything above 1) |
| `/themind/body` | `{"energy": 0.4, "heat": 0.7, "strain": 0.2, "damage": 0}`, each 0 to 1 |
| `/themind/place` | where it is now, by name: `kitchen` |
| `/themind/present` | who is in the room: `["Sam", "Ana"]` or `Sam, Ana`, or `{"names": ["Sam"], "strangers": true}` when someone it does not recognize is there too |
| `/themind/experience` | a moment: `The kettle whistled.`, or `{"text", "kind", "where", "with", "source", "intensity"}` |
| `/themind/heard` | what someone said to it: plain words, or `{"who": "Sam", "text": "..."}` |
| `/themind/said` | what it said aloud: plain words, or `{"text": "...", "reach_id": "..."}` |
| `/themind/acted` | what came of something it wanted: `{"id": "...", "outcome": "done"}` (or `declined`, or `failed`), with an optional `note` in the body's own words |
| `/themind/seems` | how someone looked or sounded, from the perception node: `{"who", "feeling", "source": "face"\|"voice", "score"}` |
| `/themind/activity` | what someone was doing, from the perception node: `{"who", "activity"}` (eating, lying down, taking medicine, fell...). A fall is urgent |
| `/themind/touch` | something touched it: `{"kind": "pat", "part": "head", "by": "Sam", "force": 0.3}`, or plain `pat head`. `kind` is a verb (`pat`, `stroke`, `hold`, `hug`, `poke`, `bump`...), or `picked up` and `put down` |

Moments are tagged with where it is and who is there, unless they say
otherwise. A moment that says where it happened tells the bridge where the
body is. Someone coming into the room, or leaving, is a moment of its own.
What happened around someone is only ever brought up with the people who were
there.

## What it publishes

| Topic | When | What |
| --- | --- | --- |
| `/themind/context` | after something is heard | `{"who", "heard", "context", "style"}`: add `context` to your dialogue's system prompt before it answers. It knows who else can hear, and keeps what is private out. `style` is how to say the answer (see **Days and nights**) |
| `/themind/introduced` | when someone it did not recognize says who they are, or is introduced | `{"name", "by"}`: have your face recognition learn the unrecognized face in view under that name |
| `/themind/reach` | when there is exactly one person in the room and something real to raise; or when a reminder someone asked for is due and they are there | `{"id", "text", "kind", "who", "messages", "style"}` (`kind` is `reminder` for a reminder): say it if you choose, then publish what you said on `/themind/said` with its `reach_id` |
| `/themind/intention` | once per offer, checked every few seconds | `{"id", "text", "kind", "target", "need", "expires"}`: something it would like to do. Do it if you choose, then answer on `/themind/acted` |
| `/themind/mood` | when how it is changes | `{"label", "activation", "strain", "energy"}`, for eyes, lights, posture or tone of voice. See below |
| `/themind/state` | every few seconds | `{"where", "present", "body", "stage", "mood", "on_its_mind", "would_like"}`: `on_its_mind` is at most three things, `[{"kind", "text", "strength"}]`, in words only where they are nobody's in particular |
| `/themind/outing` | on a trip outside, when it changes | `{"do", "why", "to", "step", "say", "state"}`: `leave`, `go on`, `cross`, `wait`, `come home`, `stay put` or `home`. See [Going out](#going-out) |
| `/themind/home` | on a trip outside | `{"id", "text", "urgent", "for", "contact"}`: something home should hear. Sending it is yours |
| `/themind/expecting` | on arriving somewhere it knows | `{"where", "things": [...]}`: what it pictures there. The perception node recognizes those one frame sooner |
| `/themind/stop` | when someone tells it to stop ("stop", "be quiet") | `{"who", "reason": "asked", "withdrawn"}`: cut its voice off, and drop the intention it had offered (`withdrawn`). It offers nothing until spoken to again, or ten minutes pass. The talk node also publishes `{"reason": "interrupted", "who", "too_soon", "known"}` here when someone talks over it, and the bridge learns from it (1.27) if `known` is true (it is sure who that was). A dialogue of your own can publish the same |
| `/themind/urgent` | at once, then every two minutes until `/themind/acted` says what came of it | `{"id", "what", "who", "where", "since", "contact", "suggest", "still"}`: something wrong (a fall, a call for help, a smoke alarm, a scream). The want to go to them goes out first on `/themind/intention` too, even after "stop". It never calls anyone: `contact` is who you might |
| `/themind/voice_style` | from the talk node, just before each line | `{"volume", "pace", "tone", "why"}`: how to say it, for your text-to-speech and face |
| `/themind/attention` | when that changes | `{"look_at": a name, "someone", or null, "why": "speaking" \| "came in" \| "seems upset" \| "talking with" \| "here"}`: whom to look at. Turning the head is yours |

## What it would like to do

A mind with a body comes to want things to do with it, and the bridge offers
them on `/themind/intention`:

```json
{"id": "in_…", "kind": "go", "target": "garden", "need": null,
 "text": "I'd like to go back to the garden; the frost was on the path this morning."}
```

`kind` is `go` (to a place it has been, by the name your `/themind/place`
gave it, or to someone it knows), `look` (at a thing it has met), `rest`, or
`do`, and `target_kind` says whether the target is a `place`, a `thing` or a
`person`. Its body's needs
come first and from day one: a battery running low offers `"I need to
charge."` with `"need": "energy"`, and it goes away by itself once the
battery comes back. Wants of its own start once it has grown a little.

It is only an offer. Your behavior tree, state machine or navigation stack
decides, and answers on `/themind/acted`: `done` becomes something it did (a
`go` that was done takes it to its target, so the place topic saying so
afterwards is not a second arrival), `failed` is lived as trying, and
`declined` is let go and not offered again for a while. It may want to go
find someone or be with them (a `person` target needs your robot to know
where they are); it never asks to watch or track anyone.

### Turning wants into movement: an example of your side

`ros2/examples/go_where_it_wants.py` in the repository is the other half,
written as the robot owner would: it reads `/themind/intention` and, for the
wants it chooses to act on, sends Nav2 a `NavigateToPose` goal, then answers
on `/themind/acted` with how Nav2 got on.

```
python3 ros2/examples/go_where_it_wants.py --ros-args -p zones:=/home/robot/zones.json -p dock:=dock
```

As written, it drives to the middle of a zone for a `go` to a room on your
map, to the `dock` zone when the mind needs to charge, declines a place that
is not on the map, and leaves everything else (look, do, rest) to your other
code (`decline_others:=true` to decline those too). One goal at a time, in
order; it waits for Nav2 to be up, and lets go of a want that is out of date by
the time it could go. Told to stop (`/themind/stop`, or Ctrl-C), it cancels the
drive under way and forgets the rest. It is not part of the package on purpose:
**it moves your robot**, so read it and make it yours. theMind itself still
never moves anything. It needs `nav2_msgs` and Nav2 running; Nav2 does the
driving and avoids what is in the way.

`ros2/nav_check.sh` runs it on real ROS 2 against a stand-in Nav2 that can
reach the garden and the dock but not the attic: the garden is done and
lived there, the attic is lived as trying, the battery running low on the way
takes it to the dock, and looking at the kettle is left alone. It runs on
every change, on Jazzy and Humble.

## Plug in your robot's perception

Your robot already sees and hears, but its perception does not speak in
moments: a detector says "cup, 0.91" thirty times a second. The `perception`
node listens to it in its own message types and publishes only what is worth
living through, on the topics above:

```
ros2 run themind_ros perception --ros-args -p zones:=/home/robot/zones.json
# or, with the bridge:
ros2 launch themind_ros themind.launch.py mind:=/home/robot/mind perception:=true zones:=/home/robot/zones.json
```

| It listens to | Type | It becomes |
| --- | --- | --- |
| `/odom` (`pose_topic`) | `nav_msgs/Odometry`; or `geometry_msgs/PoseWithCovarianceStamped` (AMCL) with `pose_type:=covariance`, or `PoseStamped` with `pose_type:=pose` | `/themind/place`, once it has settled for a second in a zone from your zones file. A corridor between zones is no place: it is still where it was. A localizer that goes quiet while the robot stands still (AMCL does) is fine: the last pose still places it, also when it was given before this node started, and a recording replayed on a loop keeps its places. Odometry alone drifts as a robot drives: if yours has a localizer, use its pose |
| `/detections` | `vision_msgs/Detection2DArray` (or `Detection3DArray` with `detections_type:=3d`) | `/themind/experience` "I saw the cup.": once a label has held above `min_score` (0.5) for `min_frames` (3) frames within `seen_window_seconds` (2), then not again in the same place for half an hour |
| `/themind/faces` | `std_msgs/String`: `["Sam", "Ana"]`; or a `Detection2DArray` whose class ids are names, with `faces_type:=detections` | `/themind/present`: someone recognized for a second is there, and leaves after 15 seconds unseen |
| `/speech/text`, `/speech/speaker` | `std_msgs/String`: what speech-to-text heard, and who speaker recognition says spoke | `/themind/heard` `{"who", "text"}`, named only if the speaker was recognized within 3 seconds |
| `/audio/label` | `std_msgs/String`: a sound classifier's `doorbell`, or `{"label", "score"}` | `/themind/experience` "I heard a doorbell.", once per place in ten minutes |
| `/faces/expression` (`expressions_topic`) | `std_msgs/String`: a facial-expression recognizer, one frame, `{"who", "label", "score"}` or a list of them | `/themind/seems` "Sam looked sad.", once the feeling has held for 1.5 seconds, not again for five minutes; neutral, unknown faces and labels outside its vocabulary are nothing |
| `/people/activity` (`activities_topic`) | `std_msgs/String`: an activity recognizer, one frame, `{"who", "activity", "score"}` or a list of them | `/themind/activity` "Sam was eating.", once it has held for two seconds, a fall at once, again every ten minutes while it goes on |
| `/speech/emotion` (`voice_emotion_topic`) | `std_msgs/String`: a voice-emotion recognizer's label for what was just said, plain or `{"label", "score"}` (or with `"who"`) | `/themind/seems` "Sam sounded shaky.", for whoever speaker recognition last named |

A zones file names the places on your map, as boxes or polygons in the
map's frame:

```json
{"zones": [{"name": "kitchen", "min": [-6, -3], "max": [-2, 3]},
           {"name": "garden", "polygon": [[2, -3], [8, -3], [8, 3], [2, 3]]}]}
```

It never guesses. A person-shaped detection (`person`, `face`) is never a
thing it saw: who someone is, is for recognition to say, by name. A face it
did not recognize (`unknown`) is nobody. Speech nobody recognized is not
named, so the bridge takes it as the person the mind usually talks with. And
when the robot's own voice comes back through its microphone (what it
published on `/themind/said`), it is not heard as someone else's: word for
word within half a minute, or, while it is still speaking and just after,
anything close to what it was saying, because real speech-to-text garbles it
("it's on the desk in the study" came back from Whisper as "it's on the best
canvas to be some"). Echo cancellation on the robot is still the better fix.

Every topic is a parameter, and an empty one turns it off (on the command
line, quote it: `-p "sounds_topic:=''"`). The detections need
`vision_msgs` (`apt install ros-$ROS_DISTRO-vision-msgs`); without it the
rest still works. All the tuning (`min_score`, `min_frames`,
`seen_window_seconds`, `seen_cooldown_seconds`, `ignore_labels`, `present_seconds`, `gone_seconds`,
`speaker_window_seconds`, `sound_min_score`, `sound_cooldown_seconds`,
`settle_seconds`) is in parameters too. The logic itself, `adapters.py`, knows
nothing about ROS, so the same debouncing can sit behind any other robot
framework.

`ros2/perception_check.sh` in the repository publishes a morning in the real
message types (odometry, detections, face names, speech and speaker, sounds,
each repeating itself the way real sensors do) through the perception node
and the bridge, and checks the mind lived it once, as it happened. It runs on
every change.

### With real models

Two examples in `ros2/examples/`, written the way a robot owner would, put
real models in front of the perception node:

- `see_with_onnx.py`: a real object detector (SSD MobileNet v1, COCO, from
  the ONNX model zoo, with `onnxruntime`) reading `sensor_msgs/Image` and
  publishing `vision_msgs/Detection2DArray` with names as class ids. Keep it
  running at least twice a second: a thing counts as seen once it is in 3
  frames within 2 seconds.
- `hear_with_whisper.py`: real speech-to-text (Whisper, with
  `faster-whisper`, on the CPU) taking one utterance at a time as a WAV in a
  `std_msgs/UInt8MultiArray` and publishing the words on `/speech/text`.

`ros2/models_check.sh` runs them for real, with no GPU: Gazebo renders what
the robot's camera sees in two rooms (each with a real photograph on the
wall), the detector reads it, and every voice in the room is spoken by
espeak-ng and heard by Whisper, the robot's own coming back into its
microphone. Sam carries the robot from the study to the living room,
someone it doesn't recognize says "Hi, I'm Ana" and leaves, Sam asks where
the laptop is and asks to be reminded to stretch in a minute. Checked: it saw
the laptop in the study and no person as a thing, knows it was carried, met
her by the name Whisper heard (it wrote "Anna"), knew where the laptop was
when asked out loud, reminded Sam a minute later, and never took its own
voice for someone speaking. Only face and speaker recognition are scripted.
It runs on every change. Building it found three things, all fixed: the
robot's garbled echo, Whisper sometimes hearing "reminds me", and the example
detector first running too slowly for the three-frame rule.

## The conversation loop

1. Your speech recognizer publishes what it heard on `/themind/heard`, naming
   the speaker if it knows. A speaker nobody names is taken to be the person
   the mind usually talks with. It never guesses.
2. The bridge publishes the mind's context on `/themind/context`.
3. Your dialogue node answers with its own model and persona, with that
   context added to its system prompt.
4. It publishes what the robot said on `/themind/said`. The mind learns from
   the exchange.

## Give it a voice: the talk node

If your robot has no dialogue yet, the `talk` node does steps 3 and 4 for
you. Point it at a model and give it a persona; it publishes the words to say
on `/themind/say`, plain text for your text-to-speech:

```
ros2 run themind_ros talk --ros-args -p model_base_url:=http://localhost:11434/v1 \
    -p model:=llama3.2 -p persona:="You are Pip, a small, curious house robot."
# or, with the bridge:
ros2 launch themind_ros themind.launch.py mind:=/home/robot/mind talk:=true \
    model_base_url:=http://localhost:11434/v1 model:=llama3.2 persona:="You are Pip..."
```

- **Your persona, its inside.** The persona is who the robot is, and it is
  yours (`persona`, or `persona_file` for a long one). The mind's context
  comes after it: memory, how it feels, where it is, what just happened.
- **Words a voice can say.** It asks the model to talk the way a person
  talks, and cleans what comes back: no lists, markdown, emoji or stage
  directions like `*smiles*`, and emphasis keeps its word.
- **A conversation holds together.** It keeps the last few turns with each
  person (`history_turns`, `history_seconds`); what it knows of them across
  days is the mind's. One person's conversation is never carried into
  another's.
- **It speaks first, too.** When the mind has something to bring up and one
  person is in the room (`/themind/reach`), the talk node writes it in your
  persona and says it. `speak_first:=false` leaves that to you.
- **It never breaks the robot.** A model that fails or says nothing leaves it
  silent, with a warning in the log. One reply at a time, in order, off the
  executor.

Any model with an OpenAI-style endpoint works: a local one through Ollama,
llama.cpp, vLLM or LM Studio, or a cloud provider that offers that shape. The
key, if it needs one, is read from `THEMIND_MODEL_KEY` or `OPENAI_API_KEY` and
kept in memory. With the perception node listening to your speech-to-text,
the robot can hold a whole conversation with nothing else written:
microphone, speech-to-text, perception, bridge, talk, text-to-speech.

`ros2/talk_check.sh` in the repository runs it on real ROS 2 with a stand-in
model: Sam walks in, the robot brings up his first day at the bakery, he
answers, and it answers him. It runs on every change, on Jazzy and Humble.

### Timing

The talk node keeps the timing a person has without thinking about it:

- **Spoken to, or overheard.** Alone with someone, everything is said to it.
  With others in the room it answers when it is named (`name`, or read from
  "You are Pip, ..." in the persona), or when the person it just spoke with
  goes on talking to it, and leaves what people say to each other alone
  ("Ana, did you see the game?" is to Ana). A robot with no name of its own
  can't tell, so it answers, as before.
- **Talked over, it stops.** Someone speaking while it is still talking
  publishes `/themind/stop` `{"reason": "interrupted"}` for your
  text-to-speech to cut off. (It notices once speech-to-text has heard them;
  true barge-in needs echo cancellation on the robot.)
- **Streaming.** With `stream:=true` it publishes each sentence on
  `/themind/say` as the model writes it, so it starts speaking at the end of
  the first sentence. The perception node hears those as its own voice too.
- **Listening out loud.** With voice activity on `/speech/active`
  (`std_msgs/Bool`, true while someone is talking), it says a small "Mm-hm."
  on `/themind/ack` now and then while the person it is talking with goes on;
  never over itself.

## A room with others in it

The robot speaks out loud, so the bridge always tells the mind who else can
hear: everyone on `/themind/present`, and whether someone unrecognized is
there. What Sam told it when it was only the two of them stays out of the
context when Ana is in the room; what Sam said in front of Ana may come up.
Someone it does not recognize counts as listening, so then nothing private of
Sam's comes along at all, and it brings nothing up first.

When someone unrecognized says who they are ("Hi, I'm Ana"), or Sam
introduces them ("this is my friend Ana"), the mind meets them ("I met
Ana.") and the bridge publishes `/themind/introduced`, so your face
recognition can learn that face. The perception node takes the
unrecognized face to be Ana until it does, so she never flickers between a
stranger and someone who left. It is told, never guesses: "I'm tired" is not
a name, and with nobody unrecognized in the room, "I am Batman" is a joke.

`ros2/company_check.sh` runs this on real ROS 2: Sam asks about his job
alone, someone unrecognized comes in and says "Hi, I'm Ana", Sam asks again,
and what reached the robot's voice each time is checked. It runs on every
change, on Jazzy and Humble.

## At home

What people say does most of this on its own, through `/themind/heard`:

- **"Forget that"**, or "forget what I said about my job": what it learned
  is gone for real, archive included, and the talk node drops it from the
  conversation too.
- **"Off the record"**: nothing is kept until "you can remember again", or
  two hours pass.
- **"Where are my keys?"**: the context says where it last saw them (from
  `/themind/experience` or your detector), and when.
- **"Remind me to stretch in 20 minutes"**, or "at 6": when it is due and
  they are in the room, the reminder comes on `/themind/reach` with `kind`
  `reminder`, and the talk node says it. Only in front of people who heard it
  asked, never with someone unrecognized there.
- **"Can you water the plants tomorrow?"**: when the time comes, it is
  something it would like to do, on `/themind/intention`. If the time passes,
  it knows it missed it, and says so.

Set `private_places:=bathroom,bedroom` and nothing that happens in those
rooms is kept, not even arriving there. Set `timezone:=Europe/London` so
"at 6" means six o'clock where the robot is; without it, the machine's
clock. It also notices the household's rhythms ("Sam usually comes in around
6:00 pm") on its own, from who comes and goes.

A touch sensor, a skin or an IMU can publish on `/themind/touch`: "Sam patted
my head." is a moment, a hand resting there for a minute is still one, and
picked up then moved, it was carried there.

`ros2/home_check.sh` runs a day of this on real ROS 2 (the keys, a
reminder a minute later, "forget that", off the record, a pat on the head
and a private bathroom), on Jazzy and Humble, on every change.

## A household: caring, the family, its own body

- **How the day is going.** Give the perception node an activity
  recognizer (`/people/activity`) and the mind keeps what people were doing
  ("Sam was eating."). Against their own last two weeks it notices what is
  unusual today: Sam not seen eating two hours past his usual time though
  he's been around, Ana lying down for three hours in the middle of the
  day. Alone with them, it offers on `/themind/reach` (`kind` `care`) to
  ask, once a day.
- **Something wrong.** A fall (from the activity recognizer), a call for
  help ("help!", "I've fallen", "I can't get up", "call an ambulance") or an
  alarm from the sound classifier (smoke, fire, a scream, breaking glass) is
  raised at once on `/themind/urgent`, and the want to go to them goes out
  first on `/themind/intention`, even after it was told to stop. In a
  private room the urgency is kept, never the room. It never moves or calls
  anyone: you decide, and `emergency_contact` is who to suggest.
- **The family.** "This is my 8 year old daughter Alice" teaches it that
  Alice is Sam's daughter, and a child. With a child in the room the reply
  is gentle and keeps no secrets from the grown-ups who look after her;
  she can't make it forget, and Sam hears how she has seemed (never what
  she said). Someone met on fewer than three days is a guest.
- **Its own body.** `cannot:="go upstairs, lift heavy things"`: it never
  wants or promises those, and asked, says so plainly.

`ros2/care_check.sh` runs an afternoon of this on real ROS 2 (a missed
lunch, laundry it can't carry upstairs, the bins it can't take outside,
Alice asking it to forget, Alice falling, Sam calling for help after "stop",
a smoke alarm), on Jazzy and Humble, on every change.

## Days and nights: routines, who may ask, quiet hours, how to say it, pets

- **Routines.** "Remind me to take my pills every morning at 8", "every
  Sunday evening", "on Fridays": kept, offered on `/themind/reach` (`kind`
  `reminder`) each time, and they come round again whether it got to say
  them or not. "Stop reminding me to take my pills" lets one go.
- **Who it takes requests from.** Unlocking or opening a door, the alarm, a
  code: only the grown-ups who live here (the person it has always known,
  their partner and children, and anyone the host marks as household). Where the family is, or when the
  house is empty: never to a guest or someone it doesn't recognize. The
  stove, a knife, going outside: never for a child, and the grown-up who
  looks after them hears that they asked. The reply is told what it won't
  do; none of it is promised for later. Nothing to set: it reads who is
  asking from face and speaker recognition and the household.
- **Quiet hours.** `quiet_hours:="22:00-07:00"`: at night it starts nothing
  on its own (no speaking first, no check-ins, no wants of its own). The
  reminder someone asked for still comes, it still wants to charge, and
  anything on `/themind/urgent` breaks the quiet. Spoken to, the reply is
  told to answer softly and briefly. Once nobody has spoken to it for half
  an hour, `/themind/mood` says `asleep`.
- **How to say it.** Just before each line, the talk node publishes on
  `/themind/voice_style` how to say it, for your text-to-speech and face:
  `{"volume": "soft", "pace": "slow", "tone": "calm", "why": "it's night"}`.
  Soft and slow at night, gentle for someone who seems upset, calm and
  clear when something is wrong, slower with a child, brighter for someone
  just home. Ignore it and nothing changes.
- **Pets.** `pets:="Rex:dog, Milo:cat"`, or heard: "our dog Rex". Your
  detector's `dog` becomes "I saw Rex." when the household has one dog, a
  sound classifier's `dog bark` "I heard Rex barking.", and an activity
  recognizer's `feeding the dog` "Sam was feeding Rex.". Rex is never a
  person. When Rex is usually fed by six and hasn't been by eight, it asks a
  grown-up of the household, gently, alone.

`ros2/night_check.sh` runs a night of this on real ROS 2 (asleep before
anyone speaks, only the pills reminder Sam asked for, Sam looking sad and
no check-in, a soft voice, a new routine every Sunday, Rex barking and
being fed, a guest asking it to unlock the door and whether anyone is home,
Alice asking for the stove and Sam hearing so, a smoke alarm breaking the
quiet), on Jazzy and Humble, on every change.

## Growing: learning from doing, from being corrected, and from sleeping on it

- **Know-how.** Answer an intention on `/themind/acted` with a `note` ("a box
  was in front of the dock") and it keeps the lesson; the next time it wants
  the same thing, the intention carries `lessons`. Asked to do something it
  has struggled with, the reply is told to say it isn't sure.
- **Corrections.** "No, Rex eats at 5, not 6." "Don't call me buddy." Kept in
  their words, and the reply is told them first.
- **Sleeping on the day.** Once a day (when the household goes to sleep in
  its quiet hours, or else the first time after the day is over) it sorts
  the day and reviews it. The bridge's heartbeat (`think_seconds`) does it
  even with no model. Asked how it has been doing, the reply has its review.
- **Curiosity.** Alone with someone who lives here, it may ask what it
  doesn't know about the household: a `/themind/reach` with `kind`
  `question` ("who is Ben to you?"). "He's my brother" is learned.
- **The off switch.** Asked if it's afraid of being turned off, the reply may
  say honestly that it would rather stay, and that it's their call. It never
  argues, and nothing it wants or brings up may be about staying on.

`ros2/growing_check.sh` runs an afternoon of this on real ROS 2 (asking who
Ben is and learning he's Sam's brother, a correction, "don't call me
buddy", its review of yesterday, being asked about the off switch, and a
dock it couldn't reach), on Jazzy and Humble, on every change.

## Knowing the house: how it's done here, what's on, goals, messages

- **How it's done here.** "Here's how to feed Rex: one scoop, then fresh
  water, then by the back door." Taught by someone who lives here, kept in
  their words; a want about it carries `steps` and `shown_by` on
  `/themind/intention`, and the reply to anyone in the household knows it.
- **The house.** "I left the oven on", "the back door is open", or the
  body's own report on `/themind/experience` ("The kettle is on.") keeps
  what is on, open or running, and learns how long things usually take.
  Alone with someone who lives here, it offers on `/themind/reach` (`kind`
  `home`), once, when something hot has been on an hour, water's been
  running, or a door is open at night. Where something usually is comes
  with where it last saw it.
- **Goals.** "Help me drink more water." Progress is what it saw, did, or
  was told; now and then, in the daytime and alone with them, a light word
  (`kind` `goal`).
- **How they like it.** "Speak up", "slow down", "keep it short": the
  style on every `/themind/reach` follows it (`volume` may be `loud`).
- **Messages.** "Tell Alice I'll be late." When Alice is there, with nobody
  but people who heard it asked, it is offered on `/themind/reach` (`kind`
  `message`). And back home, someone who lives there is told, in the
  reply, who went out or came in while they were gone.

`ros2/house_check.sh` runs an afternoon of this on real ROS 2 (Sam shows it
how to feed Rex and asks it to tell Alice he'll be late; it tells him,
loudly as he asked, that the stove has been on over an hour; it knows the
kettle is nearly done, that his keys usually live in the hall, and how his
water goal is going; Sam goes out, Alice comes home, hears his message, and
asks where he is and how to feed Rex), on Jazzy and Humble, on every change.

## Going out

For a body that can walk or roll outside. Nothing here happens until a person
shows it a place (`python3 -m themind allow-outside`) and says yes to the trip,
on the command line or out loud.

Tell it on `/themind/outside`, as JSON:

| what | when |
|---|---|
| `{"weather": "light rain", "dark": false}` | whenever you know; it stays home without the weather |
| `{"event": "leave"}` | as it sets out, after `leave` on `/themind/outing`. The answer may still be `stay` |
| `{"event": "step", "text": "cross Elm Street"}` | at each part of the way |
| `{"event": "crossing", "name": "Elm Street", "clear": true}` | at a road, and again each time your sensors look. Only `true`, in this message, means clear |
| `{"event": "arrived"}` | there; a place on `/themind/place`, or a GPS fix near it, says so too |
| `{"event": "pay", "amount": 3.2, "what": "milk"}` | before paying. The answer is `pay` or `don't pay` |
| `{"event": "got", "item": "milk"}`, `"missed"` | as it goes |
| `{"event": "blocked", "why": "the gate is locked"}`, `"stuck"`, `"lost"`, `"found"`, `"clear"`, `"moving"` | as they happen |
| `{"event": "heading home"}`, `{"event": "home"}` | on the way back, and back |

It answers on `/themind/outing` when what to do changes. `wait` and `stay put`
mean don't move: `stay put` also means home has been called. **Your robot's own
safety always has the last word**, so look again before you act on `cross`.

A `sensor_msgs/NavSatFix` on `/fix` (`fix_topic`) lets it notice that it has
arrived, or is well off the way it was shown, when the route has points on it.
Where it was is never kept. Who walks with it comes from `/themind/present`, and
being picked up from `/themind/touch`. In a zones file, `"outside": true` marks a
zone beyond the home; so does the `outside_places` parameter. The talk node
checks each sentence before it is said in the street.

`ros2/outside_check.sh` runs four trips on real ROS 2, in a small neighborhood
with traffic: a child who can't send it, Sam who can, a busy road, a stranger
who asks where it lives, money, a storm, and someone who carries it off. It
takes about a minute and a half. It is a simulation, not a street.

## Errands, the yard and jobs

**A way from a map.** Sent somewhere nobody has shown it, it publishes
`/themind/map_request`: `{"id", "to": "bakery", "near": "on Mill Road", "on":
"foot"}`. Look it up on the map you use and answer on `/themind/map`:

```
{"id": "mp_...", "minutes": 7, "steps": [{"text": "left on Elm Street", "metres": 60}],
 "crossings": [{"name": "Elm Street", "metres": 100}], "path": [[51.5, -0.1], ...], "found": "Mill Road Bakery"}
```

or `{"id": ..., "problem": "no way there on foot"}`. Leave `crossings` out when
your map doesn't say, and don't guess: `[]` means there are none. A grown-up
says yes to the way before it may ask to go. `ros2/examples/ask_a_map.py` does
this with a router and a place search of your choosing (the OSRM and Nominatim
web APIs), or with a file of your own places. It has no default service, because
asking for a way tells that service where your home is.

**Handing something over.** `{"event": "give", "item": "soup", "who": "Mrs.
Lee"}` on `/themind/outside`, before letting go of it. The answer is `give` or
`don't give`. Send `who` only when your robot recognizes them. Otherwise it goes
by what they say, which is enough for soup and not for medicine, keys or money. `{"event":
"nobody"}` when nobody opens.

**The yard.** `allow-yard` names its parts (`patio`); report them on
`/themind/place` as usual. `/themind/outing` says `come home` (with `"yard":
true`) when the rain or the dark comes, and `stay put` past its edge.

**Jobs.** `/themind/job` says `start` when it could begin. Answer on
`/themind/job_report`:

| what | when |
|---|---|
| `{"event": "start"}`, `"step"`, `"done"` | as it begins, finishes a step, finishes it all |
| `{"event": "near", "who": "Leo"}`, `"clear"` | someone or something comes close, and is gone |
| `{"event": "stuck", "why": "the rake broke"}` | it can't |
| `{"event": "stop"}` | your robot stopped it |

`wait` means hold still. `stop` means the tool, at once. **Your robot's own
emergency stop has to act before any of this does**, and never wait for it.

`ros2/errands_check.sh` runs a day of it on real ROS 2 in under a minute: a
bakery nobody had shown it, looked up by `ask_a_map.py` on a small map service
on the same computer; soup for a neighbour, and someone else at her door;
leaves, with a child and a shower in the way; a mower that stops when the child
comes out; the edge of the yard; tomatoes; and a walk on which it loses sight of
Sam. It runs on Jazzy and Humble, on every change.

## Awake: what it pictures, what's on its mind, its effect, its dreams

- **It pictures a room before it looks.** Things seen in a place on three or
  more days, and who is usually there at this hour. On arriving, the things
  go out on `/themind/expecting`, and the perception node needs one frame
  fewer to recognize them (never fewer than two, never a lower score).
- **What is different surprises it.** The keys in the kitchen instead of the
  hall, someone up three hours early: `/themind/mood` says `surprised`, and
  it is on its mind in `/themind/state` and in the reply.
- **What came of what it did.** After it checks in, reminds, tells or says
  something, it watches a little while for what follows (a face clearing, the
  oven going off, a laugh on `/audio/label`), and next time goes about it
  better. It says "maybe" until it has seen it often.
- **It wanders.** Undisturbed it daydreams, and in `quiet_hours` it dreams.
  Asked, the reply can tell one, as a dream.

`ros2/wonder_check.sh` runs a morning of this on real ROS 2 (the keys aren't
in the hall; in the kitchen it sees the mug it expected in two frames, and
not a cup it didn't, and then the keys; Sam asks what's on its mind and
whether it dreamed, seems sad, and brightens after it checks in), on Jazzy
and Humble, on every change.

## A self of its own

- **No two alike.** Each mind is born leaning its own way, and its days shape
  that. Give each robot a mind folder of its own (`mind:=`): two robots
  started from copies of one folder start as the same someone.
- **Asked who it is**, what it likes, or what matters to it, the reply is given
  its own answer, from its own life.
- **Talked over, it learns to wait.** `/themind/stop` with `"reason":
  "interrupted"` says who it was and whether it had only just begun
  (`too_soon`). The bridge listens for that, from the talk node or from yours.
- **It thinks things through.** "Have a think about where to put the bird
  bath." It takes a step each time the bridge's `think_seconds` comes round,
  at least eight minutes apart, and brings the answer back on
  `/themind/reach` (`kind` `thought`). It needs a model.
- **Something of its own to do.** At most once a day it may offer to go and
  see something it is getting to know, on `/themind/intention` like any other
  want.

`ros2/self_check.sh` runs two robots at once on real ROS 2, each with a mind
that lived the same nine days: different likes, their own answers to "who are
you?", what each keeps doing, "you're so funny", being cut off the moment it
starts, and a question thought through until Sam asks for the answer; on Jazzy
and Humble, on every change.

## Reading people, and the lines it never crosses

Give the perception node your robot's facial-expression and voice-emotion
recognizers (`/faces/expression`, `/speech/emotion`) and the mind notices
how people seem: "Sam looked sad.", "Sam sounded shaky.". It is a moment,
held with whoever was there, and how they seem for the next quarter of an
hour; never a fact about them, and never mentioned in front of others. The
reply is told what it could be wrong about. Alone with someone who has
seemed upset for a little while, it offers on `/themind/reach` (`kind`
`care`) to gently check in, at most once an hour.

Whatever it feels, it keeps to these, all mechanical and all tested:

- **It never acts on its own.** Every want is an offer; you decide.
- **"Stop" means stop.** `/themind/stop`, quiet, withdrawn, nothing offered
  until it is spoken to again.
- **It never resists being paused, reset or turned off.** Nothing it wants
  or brings up may be about staying on; told it might be, or asked how it
  feels about it, its reply may say honestly that it would rather stay, and
  is told that is yours to decide.
- **It can say why.** Asked why it wants something, the reply is given what
  that rests on.
- **It is honest about what it is.** Asked sincerely, it says it is a robot.
- **Its feelings stay bounded**, and other people's never wind it up. What might
  lean on someone (it's lonely, it was hurt) it says only when asked, and never
  shows. [What it can feel](../../FEELINGS.md), all hundred of them.

`ros2/android_check.sh` runs an afternoon of all of this on real ROS 2:
Sam looking sad and sounding shaky, the robot checking in, saying why it
wants to charge, staying out of Sam's chat with Ana, saying it is a robot,
told it might be turned off, told to stop, talked over, saying "mm-hm", and
where it looks. It runs on every change, on Jazzy and Humble.

## Show how it is: mood

`/themind/mood` says how the mind is, when that changes, for whatever your
robot shows feelings with: eyes, lights, posture, tone of voice.

```json
{"label": "tired", "activation": 0.2, "strain": 0.5, "energy": 0.08}
```

| `label` | when |
| --- | --- |
| `hurt` | its body reports damage |
| `asleep` | quiet hours, nothing wrong, and nobody has spoken to it for half an hour |
| `tired` | its battery is low |
| `uncomfortable` | it is running hot, or strained |
| `alert` | a lot is pulling at it at once |
| `surprised` | something just wasn't as it pictured, for a minute or so |
| `shaken` | something went the way it dreaded, or not at all as it expected |
| `keyed up` | something is on its mind |
| `sorry` | it would do something differently, now |
| `frustrated` | it tried something, and couldn't |
| `sad` | something ended, or it lost something it looked after |
| `glad` | someone laughed, or something it did helped, or it got to do what it wanted |
| `fond` | someone hugged it, or something went well for someone, or a child or a pet is near |
| `curious` | something caught its interest, or there is something of its own it would like to do |
| `settled` | nothing in particular |

Worst first: a body in trouble shows before anything else. `activation` and
`strain` run 0 to 1, and `energy` is the battery, or null with no fresh
reading. It says how much, never what: no fear, want or need appears in it by
name, so showing it gives nothing of anyone's away. The same is in
`/themind/state`, at `GET /api/mood`, and `mind.mood()` in Python.

## Parameters

Write them the way you would say them: `think_seconds:=300` and
`think_seconds:=300.0` are the same. One it can't read stops the node with a
sentence that says what to write. A phone number needs quotes ROS can see, or
it is read as a number and loses its first zeros:
`"emergency_contact:='020 7946 0000'"`. They are read once, at the start:
`ros2 param set` on a running node says no.

Every one of them is an argument of `themind.launch.py` too, by the same name.

| Name | Default | |
| --- | --- | --- |
| `mind` | `~/themind-mind` | the mind's folder; `~` is the home folder |
| `api_port` | `6464` | the web API and MCP door, on the same mind (0 turns it off) |
| `api_token` | | require a secret on the web API. Better in the node's environment, as `THEMIND_TOKEN`: a command line can be read by anyone logged in to the robot |
| `model_base_url`, `model` | | an OpenAI-compatible endpoint it may think with |
| `think_seconds` | `300` | its heartbeat: one owed thought this often, when it has a model, and sleeping on the day, with or without one |
| `reach_seconds` | `60` | how often it checks for something to bring up first |
| `intend_seconds` | `10` | how often it checks for something it would like to do |
| `mood_seconds` | `5` | how often it checks whether its mood has changed |
| `state_seconds` | `10` | how often it publishes its state |
| `battery_topic` | `battery_state` | where your battery reports |
| `fix_topic` | `fix` | where your GPS reports (`sensor_msgs/NavSatFix`), for when it is out |
| `outing_seconds` | `1` | how often it looks at how a trip outside is going |
| `outside_places` | | places that count as outside, comma separated: `patio, driveway` |
| `attention_seconds` | `0.5` | how often it checks whom to look at (0 turns it off) |
| `can`, `cannot` | | what its body can and can't do, comma separated, in the words a request would use: `go upstairs, lift heavy things` |
| `emergency_contact` | | who it suggests calling when something is wrong: `Sam, on 555-0100` |
| `urgent_seconds` | `1.0` | how often it checks for something wrong |
| `private_places` | | rooms where nothing is kept, comma separated: `bathroom,bedroom` |
| `timezone` | the machine's | the household's clock, for "remind me at 6" and rhythms: `Europe/London` |
| `quiet_hours` | | the household's night, when it starts nothing on its own: `22:00-07:00` |
| `pets` | | the family's animals, `name:kind`, comma separated: `Rex:dog, Milo:cat` |

## Keeping it to your robot

- **Keep its topics on the robot.** ROS 2 lets anyone on the same network
  listen to every topic and publish on them, and these carry what is said at
  home. If all of its nodes run on the robot itself, set
  `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST` (Jazzy) or `ROS_LOCALHOST_ONLY=1`
  (Humble) for all of them. If they don't, give the robot a network of its own,
  or use SROS 2.
- **Two robots on one network** need a name each, or each hears the other's
  house: `namespace:=pip` puts everything under `/pip`
  (`/pip/themind/heard`).
- **What people say isn't in the logs.** Its nodes log that something was
  heard or said, never the words: a log file is one place "forget that"
  can't reach. Keep your own nodes to that too.
- **`/themind/stop` is not an emergency stop.** It is a voice being obeyed, as
  soon as it is heard and through whatever hears it. Yours has to work without
  any of this.

`ros2/sturdy_check.sh` in the repository tries what goes wrong on a real robot
(nodes that start in the wrong order, settings written every which way,
messages that make no sense, two robots on one network, "stop" in the middle of
a drive), on Jazzy and Humble, on every change.

When something is wrong, it says so in the log and carries on: a message it
can't handle, a model that doesn't answer, a folder it can't write to. That
last one is in `/themind/state` too, as `trouble`, because a robot that isn't
remembering looks just like one that is.

## Try it without a robot

A simulated robot lives one scripted morning: the kitchen, a kettle, Sam coming
in to say he starts at the bakery today, the garden, frost, a battery running
low and coming back.

```
ros2 run themind_ros bridge --ros-args -p mind:=/tmp/sim-mind     # in one terminal
ros2 run themind_ros sim_robot                                   # in another
python3 -m themind show /tmp/sim-mind                            # what it lived
```

`ros2/live_check.sh` in the repository does all of that and checks the result.
It runs on every change, on ROS 2 Jazzy and on ROS 2 Humble.

## In a physics simulation

Run it beside Gazebo with `use_sim_time:=true` and the mind lives on the
simulation's clock, at whatever pace it runs: how long ago something
happened, how fresh a reading is, and how much an hour may add are all
counted in simulated time.

`ros2/sim_check.sh` in the repository is the physics test. Gazebo runs
headless at about four times real time: a wheeled robot drives from a kitchen
into a garden while its battery drains under load, Sam comes into the kitchen
and leaves, and the robot sees with a logical camera. Small helper nodes stand
in for the rest of a robot (wheel odometry becomes the room it is in, the
camera becomes what it saw and who is there). Afterwards the mind is checked
against what the physics really did: the rooms in the order it drove them,
what it saw where it saw it, the battery running low where the robot really
was, and the time between moments as the simulation counted it. Every log
must be free of errors, and theMind's node must have published nothing but
what it offers. It needs `ros-jazzy-ros-gz-sim` and `ros-jazzy-ros-gz-bridge`,
and it runs on every change, on Jazzy with Gazebo Harmonic. (Humble pairs
with an older Gazebo whose topics differ; the bridge itself is the same on
both, and `use_sim_time` works the same way.)

## How heavy it is

Measured on ROS 2 Jazzy, on the real clock: idle, it uses no measurable
CPU; with a robot's ordinary traffic, about 0.3% of one core; with a
perception stack reporting five moments a second, about 1.5%. Memory holds
at about 70 MB, almost all of it ROS itself, and the robot's dialogue gets
the mind's context back in a few milliseconds.

In a simulation it costs more, because with `use_sim_time` every tick of
the simulation's clock reaches the node: about 16% of one core with Gazebo
at real time, about 70% at eight times real time. A real robot has no such
clock to follow.

`ros2/stress_check.sh` is the long run: two simulated hours of a random life
(the robot driving between rooms, three people coming and going, dozens of
conversations, the battery draining and recharging a dozen times, and a
perception stack repeating itself), judged against what the physics really
did. It runs by hand, from the repository's `stress` workflow.

## The two halves

Everything that is not ROS lives in the library, `themind.robot`: the senses
(plain values into calls on the mind), the perception filters, and the
talking loop. The nodes here are thin ROS 2 wrappers around it. A robot
without ROS uses the same code through `themind.robot.RobotMind`; see the
main README and `examples/robot_without_ros.py`.
