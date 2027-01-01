"""The ROS 2 node: a robot's senses in, a mind of its own beside it.

    ros2 run themind_ros bridge --ros-args -p mind:=/home/robot/mind

It listens, and it never commands anything. Nothing it publishes moves the
robot: it offers context to the robot's own dialogue, and says when there is
something the mind would bring up first. What the robot does stays the
robot's.

Topics it listens to (all std_msgs/String unless said otherwise):

    /battery_state        sensor_msgs/BatteryState   its energy
    /themind/body         {"energy", "heat", "strain", "damage"}, each 0..1
    /themind/place        where it is now, by name
    /themind/present      who is in the room: ["Sam", "Ana"] or "Sam, Ana", or
                          {"names": [...], "strangers": true} when someone it
                          does not recognize is there too
    /themind/experience   a moment: plain words, or {"text", "kind", "where", ...}
    /themind/heard        what someone said to it: plain words, or {"who", "text"}
    /themind/said         what it said aloud: plain words, or {"text", "reach_id"}
    /themind/touch        something touched it: {"kind", "part", "by", "force"}
                          (pat, hold, stroke, hug, handshake, bump; "lifted" and
                          "set down" when it is picked up and put back)
    /themind/acted        what came of something it wanted:
                          {"id", "outcome": "done"|"declined"|"failed", "note"}
    /themind/seems        how someone looked or sounded, from the perception
                          node's expression and voice-emotion filters:
                          {"who", "feeling", "source": "face"|"voice", "score"}
    /themind/activity     what someone was doing, from an activity recognizer:
                          {"who", "activity"} (eating, lying down, taking
                          medicine, fell...). A fall is urgent

    /themind/outside      what happens on a trip outside, from the robot's own
                          navigation: {"event": "leave" | "step" | "crossing" |
                          "blocked" | "lost" | "stuck" | "got" | "pay" | "heading
                          home" | "home" ..., ...}; also {"weather", "dark"}. For a road,
                          {"event": "crossing", "name", "clear": true} is the
                          robot's own safety saying so, at that moment
    /themind/map          the way it asked for on /themind/map_request, from
                          whatever map the robot uses: {"id", "minutes", "steps",
                          "crossings", "path": [[lat, lon], ...], "metres", "found",
                          "source"}, or {"id", "problem"}. Leave "crossings" out
                          when the map doesn't say. A person says yes to it first
    /themind/job_report   what happens on a job in the yard: {"event": "start" |
                          "step" | "near" | "clear" | "stuck" | "done" | "stop",
                          "who", "why"}; "near" is anyone coming close to it
    /fix                  sensor_msgs/NavSatFix (`fix_topic`): where it is on the
                          earth. Used only on a trip, and never kept

Topics it publishes (std_msgs/String, JSON):

    /themind/context      after something is heard: {"who", "heard", "context"},
                          the inner context for the robot's reply. It knows who
                          else is in the room, and keeps what is private out
    /themind/introduced   when someone it did not recognize says who they are,
                          or is introduced: {"name", "by"}, for your face
                          recognition to learn that face
    /themind/reach        something it would bring up first, to the one person
                          in the room: {"id", "text", "kind", "who", "messages"}
    /themind/intention    something it would like to do with its body, once per
                          offer: {"id", "text", "kind", "target", "need", "expires"}.
                          kind is go, look, rest or do; target is a place it knows
                          or a thing it has met. Only an offer: the robot decides,
                          and answers on /themind/acted
    /themind/mood         when how it is changes: {"label", "activation", "strain",
                          "energy"}, for eyes, lights, posture or tone of voice.
                          label is hurt, asleep, tired, uncomfortable, alert,
                          surprised, shaken, keyed up, sorry, frustrated, sad,
                          glad, fond, curious or settled. How much, never what
    /themind/state        now and then: {"where", "present", "body", "stage",
                          "mood", "on_its_mind", "would_like"}
    /themind/expecting    on arriving somewhere it knows, what it pictures there:
                          {"where", "things": [...]}. The perception node
                          recognizes those a little sooner
    /themind/stop         when someone tells it to stop ("stop", "be quiet"):
                          {"who", "reason": "asked", "withdrawn"}. Cut its voice
                          off, and drop what it had offered (`withdrawn`, the
                          intention's id). It starts nothing on its own until
                          spoken to again, or ten minutes pass
    /themind/urgent       something wrong (a fall, a call for help, a smoke
                          alarm, a scream): {"id", "what", "who", "where",
                          "since", "contact", "suggest", "still"}. Raised at
                          once and every two minutes until /themind/acted says
                          what came of it, even when it has been told to stop.
                          The same want goes out on /themind/intention, first.
                          It never calls anyone: you do
    /themind/outing       a trip outside: {"do", "why", "to", "step", "say", ...}
                          when that changes. "leave": it has its yes and could
                          go now (answer {"event": "leave"} on /themind/outside
                          when you set out); then "go on", "cross", "wait", "come
                          home", "stay put" or "home". Your robot's own safety
                          always has the last word
                          In its own yard the same: "come home" when the rain or
                          the dark comes, "stay put" past its edge ("yard": true)
    /themind/map_request  the way somewhere nobody has shown it: {"id", "to",
                          "near", "on": "foot", "who"}. Look it up on whatever map
                          you use (you know where home is; this doesn't say), and
                          answer on /themind/map
    /themind/job          a job in the yard: {"id", "do", "why", "task", "step",
                          "steps", "danger", "say"} when that changes. "start": it
                          could begin now (answer {"event": "start"} on
                          /themind/job_report when you do); then "go on", "wait",
                          "stop" (the tool, at once), "come home" or "done"
    /themind/home         something home should hear from a trip: {"id", "text",
                          "urgent", "for", "contact"}. Sending it (a phone, a
                          speaker at home) is yours
    /themind/attention    whom it would look at, when that changes:
                          {"look_at": a name, "someone", or null, "why":
                          "speaking" | "came in" | "seems upset" | "talking
                          with" | "here" | ...}. Its head and eyes are yours

It also serves the web API and the MCP door on `api_port` (default 6464), on
the same mind, so anything else on the robot can reach it over HTTP.

With `use_sim_time:=true` (as in a Gazebo simulation) the mind lives on the
simulation's clock, at whatever pace it runs, and goes on from there when the
simulation is reset.

Topics are named here as they are with no namespace: under `pip`, the first is
/pip/themind/heard.

Parameters: `mind` (the folder), `api_port` (0 turns it off), `api_token` (or
THEMIND_TOKEN in the environment),
`model_base_url` and `model` (an OpenAI-compatible endpoint the mind may
think with, such as a local Ollama; the key, if any, is read from
THEMIND_MODEL_KEY or OPENAI_API_KEY and kept in memory only), `think_seconds`,
`reach_seconds`, `intend_seconds`, `mood_seconds`, `state_seconds`,
`battery_topic`, `private_places` (rooms where nothing is kept, comma
separated), `timezone` (the household's, for "remind me at 6") and
`attention_seconds` (how often it checks whom to look at; 0 turns it off),
`urgent_seconds`, `can` and `cannot` (what its body can and can't do, comma
separated, in the words a request would use: "go upstairs, lift heavy
things"), `emergency_contact` (who it suggests calling when something is
wrong), `quiet_hours` ("22:00-07:00": the household's night), `pets`
("Rex:dog, Milo:cat"), `outside_places` (names of places beyond the home,
comma separated; the ones it may ask to go to are known already) and
`outing_seconds` (how often it looks at a trip or a job in the yard; 0 turns that off), `fix_topic` (its GPS). With no model, the
mind still lives through everything; its thinking is then handed out over the
web API, for whatever model the robot has.
"""
import json
import os
import threading
import urllib.request
from datetime import datetime, timedelta, timezone

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import BatteryState, NavSatFix
from std_msgs.msg import String

from themind import Mind, store
from themind.envelope import set_clock

from .senses import Senses
from .sturdy import SturdyNode, what_failed


def openai_llm(base_url, model):
    """The mind's one bridge to a model: an OpenAI-compatible endpoint. The
    key, if the endpoint needs one, comes from the environment and never
    touches the mind's folder."""
    key = os.environ.get("THEMIND_MODEL_KEY") or os.environ.get("OPENAI_API_KEY")
    url = base_url.rstrip("/") + "/chat/completions"

    def llm(system, user, max_tokens):
        body = json.dumps({"model": model, "max_tokens": max_tokens, "stream": False,
                           "messages": [{"role": "system", "content": system},
                                        {"role": "user", "content": user}]}).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if key:
            headers["Authorization"] = "Bearer " + key
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=180) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"].get("content") or ""
    return llm


class Bridge(SturdyNode):
    def __init__(self):
        super().__init__("themind")
        p = self.settings((
            ("mind", "~/themind-mind"), ("api_port", 6464),
            ("api_token", ""), ("model_base_url", ""), ("model", ""),
            ("think_seconds", 300.0), ("reach_seconds", 60.0), ("intend_seconds", 10.0),
            ("mood_seconds", 5.0), ("state_seconds", 10.0), ("private_places", ""),
            ("timezone", ""), ("attention_seconds", 0.5), ("urgent_seconds", 1.0),
            ("can", ""), ("cannot", ""), ("emergency_contact", ""), ("quiet_hours", ""),
            ("pets", ""), ("outside_places", ""), ("outing_seconds", 1.0), ("fix_topic", "fix"),
            ("battery_topic", "battery_state")), secret=("api_token",))
        p["mind"] = self._folder(p["mind"])
        self.model_down = self.not_kept = None
        llm = self._thinks_with(openai_llm(p["model_base_url"], p["model"])) \
            if p["model_base_url"] and p["model"] else None
        # In a simulation the robot lives on simulated time, so the mind must
        # too: ages, freshness, how much an hour may add, when a rhythm is due.
        self._anchor = None
        self.sim_time = bool(self.get_parameter("use_sim_time").value)
        if self.sim_time:
            set_clock(self._sim_now)
        self.mind = Mind(p["mind"], llm=llm)
        if p["timezone"]:
            self.mind.manifest.set_setting("timezone", p["timezone"])
        for place in [x.strip() for x in str(p["private_places"] or "").split(",") if x.strip()]:
            self.mind.set_private(place, True)
        if p["can"] or p["cannot"]:
            self.mind.abilities(
                can=[x.strip() for x in str(p["can"] or "").split(",") if x.strip()],
                cannot=[x.strip() for x in str(p["cannot"] or "").split(",") if x.strip()])
        if p["emergency_contact"]:
            self.mind.manifest.set_setting("emergency_contact", p["emergency_contact"])
        if p["quiet_hours"]:
            self.mind.quiet_hours(p["quiet_hours"])
        for pet in [x.strip() for x in str(p["pets"] or "").split(",") if x.strip()]:
            name, _sep, kind = pet.partition(":")
            self.mind.add_pet(name.strip(), (kind or "dog").strip())
        self.senses = Senses(self.mind)
        self.senses.beyond = {x.strip().lower() for x in str(p["outside_places"] or "").split(",")
                              if x.strip()}
        self._thinking = threading.Lock()
        self.server = None
        if int(p["api_port"] or 0) > 0:
            from themind import mcp
            self.server = mcp.serve(mind=self.mind, port=int(p["api_port"]),
                                    token=p["api_token"] or os.environ.get("THEMIND_TOKEN") or None)
            threading.Thread(target=self.server.serve_forever, daemon=True).start()

        self.create_subscription(BatteryState, p["battery_topic"], self._on_battery,
                                 qos_profile_sensor_data)
        for topic, fn in (("themind/body", self._on_body), ("themind/place", self._on_place),
                          ("themind/present", self._on_present),
                          ("themind/experience", self._on_experience),
                          ("themind/heard", self._on_heard), ("themind/said", self._on_said),
                          ("themind/acted", self._on_acted),
                          ("themind/touch", self._on_touch),
                          ("themind/seems", self._on_seems),
                          ("themind/activity", self._on_activity),
                          ("themind/outside", self._on_outside),
                          ("themind/map", self._on_map),
                          ("themind/job_report", self._on_job)):
            self.create_subscription(String, topic, fn, 10)
        self.context_pub = self.create_publisher(String, "themind/context", 10)
        self.introduced_pub = self.create_publisher(String, "themind/introduced", 10)
        self.reach_pub = self.create_publisher(String, "themind/reach", 10)
        self.intention_pub = self.create_publisher(String, "themind/intention", 10)
        self.mood_pub = self.create_publisher(String, "themind/mood", 10)
        self.state_pub = self.create_publisher(String, "themind/state", 10)
        self.stop_pub = self.create_publisher(String, "themind/stop", 10)
        self.create_subscription(String, "themind/stop", self._on_interrupted, 10)
        self.attention_pub = self.create_publisher(String, "themind/attention", 10)
        self.urgent_pub = self.create_publisher(String, "themind/urgent", 10)
        self.expecting_pub = self.create_publisher(String, "themind/expecting", 10)
        self.outing_pub = self.create_publisher(String, "themind/outing", 10)
        self.home_pub = self.create_publisher(String, "themind/home", 10)
        self.map_pub = self.create_publisher(String, "themind/map_request", 10)
        self.job_pub = self.create_publisher(String, "themind/job", 10)
        if p["fix_topic"]:
            self.create_subscription(NavSatFix, p["fix_topic"], self._on_fix,
                                     qos_profile_sensor_data)
        if float(p["outing_seconds"]) > 0:
            self.create_timer(float(p["outing_seconds"]), self._on_way)
        if float(p["urgent_seconds"]) > 0:
            self.create_timer(float(p["urgent_seconds"]), self._on_urgent)
        if float(p["attention_seconds"]) > 0:
            self.create_timer(float(p["attention_seconds"]), self._on_attention)
        if float(p["think_seconds"]) > 0:   # with no model, the heartbeat still sleeps on the day
            self.create_timer(float(p["think_seconds"]), self._on_think)
        if float(p["reach_seconds"]) > 0:
            self.create_timer(float(p["reach_seconds"]), self._on_reach)
        if float(p["intend_seconds"]) > 0:
            self.create_timer(float(p["intend_seconds"]), self._on_intend)
        if float(p["mood_seconds"]) > 0:
            self.create_timer(float(p["mood_seconds"]), self._on_mood)
        if float(p["state_seconds"]) > 0:
            self.create_timer(float(p["state_seconds"]), self._on_state)
        self.get_logger().info("theMind is listening (mind: %s%s; %s)" % (
            p["mind"], ", web API on port %d" % int(p["api_port"]) if self.server else "",
            "thinking with %s" % p["model"] if llm else "no model: its thinking is handed "
            "out over the web API"))

    def _folder(self, named):
        """Its mind's folder, with ~ as the home folder. Until 1.31 a launch
        file's ~ was taken at its word, as a folder called "~" wherever the
        robot was started: a mind that already lives there stays there."""
        full, stray = os.path.expanduser(named), os.path.abspath(named)
        if full != named and not os.path.exists(full) and os.path.isdir(stray):
            self.get_logger().warning("its mind is in %s, where an earlier version put it, and stays there. To "
                                      "move it home, stop the robot and run: mv '%s' '%s'" % (stray, stray, full))
            return stray
        return full

    def _thinks_with(self, llm):
        """The model, saying so when it stops answering and when it's back."""
        def ask(system, user, max_tokens):
            try:
                out = llm(system, user, max_tokens)
            except Exception as e:
                if not self.model_down:
                    self.model_down = what_failed(e).split(", in ")[0]
                    self.get_logger().warning("its model didn't answer (%s). It goes on living through things, and "
                                              "thinks again when the model is back" % self.model_down)
                raise
            if self.model_down:
                self.model_down = None
                self.get_logger().info("its model is answering again")
            return out
        return ask

    def _publish(self, pub, data):
        msg = String()
        msg.data = json.dumps(data, ensure_ascii=False)
        pub.publish(msg)

    # ── senses ───────────────────────────────────────────────────────────────
    def _on_battery(self, msg):
        self.senses.battery(msg.percentage, msg.charge, msg.capacity)

    def _on_body(self, msg):
        self.senses.body(msg.data)

    def _on_place(self, msg):
        before = self.senses.where
        self.senses.place(msg.data)
        if self.senses.where != before:   # what it pictures there, its camera looks for (1.26)
            self._publish(self.expecting_pub, {
                "where": self.senses.where, "things": self.mind.expecting(self.senses.where)})

    def _on_present(self, msg):
        self.senses.people(msg.data)

    def _on_touch(self, msg):
        self.senses.touched(msg.data)

    def _on_seems(self, msg):
        self.senses.seems(msg.data)

    def _on_activity(self, msg):
        self.senses.activity(msg.data)
        self._on_urgent()   # a fall is raised at once

    def _on_urgent(self):
        alarm = self.senses.urgent()
        if alarm is not None:
            self._publish(self.urgent_pub, alarm)
            self._on_intend()   # and the want to go to them, first

    def _on_attention(self):
        look = self.senses.attention()
        if look is not None:
            self._publish(self.attention_pub, look)

    def _on_experience(self, msg):
        if not self.senses.experience(msg.data):
            self.get_logger().debug("a moment it didn't keep")
        self._on_urgent()   # an alarm is raised at once

    # ── outside (1.30) ───────────────────────────────────────────────────────
    def _on_outside(self, msg):
        """The robot's navigation, on a trip: every report is answered."""
        got = self.senses.outside(msg.data)
        if got is not None:
            self._publish(self.outing_pub, got)
            if got.get("do") in ("pay", "don't pay"):
                self.senses.way = None   # an answer about money, not where to go: say that again
        self._on_news()

    def _on_fix(self, msg):
        if msg.status.status == -1 or (msg.latitude, msg.longitude) == (0.0, 0.0):
            return   # no fix (a driver that doesn't say, -2 since Jazzy, is taken at its word)
        cov = msg.position_covariance
        near = max(cov[0], cov[4]) ** 0.5 if msg.position_covariance_type and \
            min(cov[0], cov[4]) >= 0 else None
        got = self.senses.outside({"lat": msg.latitude, "lon": msg.longitude, "accuracy": near})
        if got is not None:
            self._publish(self.outing_pub, got)
            self._on_news()

    def _on_way(self):
        got = self.senses.way_now()
        if got is not None:
            self._publish(self.outing_pub, got)
        job = self.senses.job_now()
        if job is not None:
            self._publish(self.job_pub, job)
        look_up = self.senses.map_request()
        if look_up is not None:
            self._publish(self.map_pub, look_up)
        self._on_news()

    # ── the way there, and jobs in the yard (1.31) ───────────────────────────
    def _on_map(self, msg):
        if self.senses.map_answer(msg.data) is None:
            self.get_logger().warning("a way it didn't ask for, or couldn't read")

    def _on_job(self, msg):
        got = self.senses.on_job(msg.data)
        if got is not None:
            self._publish(self.job_pub, got)

    def _on_news(self):
        for n in self.senses.news_home():
            self._publish(self.home_pub, n)

    # ── talking ──────────────────────────────────────────────────────────────
    def _on_heard(self, msg):
        out = self.senses.hear(msg.data)
        if out is not None:
            if out.get("stop"):
                self._publish(self.stop_pub, {"who": out.get("who"), "reason": "asked",
                                              "withdrawn": out.get("withdrawn")})
            self._on_urgent()   # a call for help is raised at once
            if out.get("introduced"):
                self._publish(self.introduced_pub, out["introduced"])
            self._publish(self.context_pub, out)
            if out.get("stop") or out.get("outside"):
                self._on_way()   # told to stop in the street or at a job, or to come home: at once

    def _on_said(self, msg):
        self.senses.said(msg.data)

    def _on_interrupted(self, msg):
        """The talk node was talked over: that is how it learns to wait (1.27)."""
        try:
            d = json.loads(msg.data)
        except ValueError:
            return
        if isinstance(d, dict) and d.get("reason") == "interrupted" and d.get("known"):
            who = d.get("who")
            self.mind.talked_over(who if isinstance(who, str) else None, bool(d.get("too_soon")))

    def _on_reach(self):
        offer = self.senses.reach()
        if offer is not None:
            self._publish(self.reach_pub, offer)

    # ── wanting ──────────────────────────────────────────────────────────────
    def _on_intend(self):
        offer = self.senses.intention()
        if offer is not None:
            self._publish(self.intention_pub, offer)

    def _on_acted(self, msg):
        if not self.senses.acted(msg.data):
            self.get_logger().debug("an answer to no want that is waiting")

    def _on_mood(self):
        m = self.senses.mood()
        if m is not None:
            self._publish(self.mood_pub, m)

    def _on_state(self):
        state = self.senses.state()
        why = store.trouble(self.mind.root)
        if why != self.not_kept:
            self.not_kept = why
            if why:
                self.get_logger().error("it isn't remembering: its folder can't be written to (%s)" % why)
            else:
                self.get_logger().info("it is remembering again")
        self._publish(self.state_pub, dict(state, trouble="it isn't remembering: %s" % why) if why else state)

    # ── its own heartbeat ────────────────────────────────────────────────────
    def _on_think(self):
        """One owed thought, off the executor so the senses keep flowing."""
        if not self._thinking.acquire(blocking=False):
            return

        def run():
            try:
                self.mind.step()
            except Exception as e:
                self.trouble(e, "thinking")
            finally:
                self._thinking.release()
        threading.Thread(target=run, daemon=True).start()

    def _sim_now(self):
        """Simulated time, as a moment the mind can live in: anchored to the
        real clock when the first simulated tick arrives, then running at
        whatever pace the simulation runs, and on from there when it is
        reset. Before the first tick, None, and the real clock stands in."""
        t = self.get_clock().now().nanoseconds / 1e9
        if t <= 0 and self._anchor is None:
            return None
        t = self.steady(t)
        if self._anchor is None:
            self._anchor = (t, datetime.now(timezone.utc))
        t0, wall0 = self._anchor
        return wall0 + timedelta(seconds=t - t0)

    def destroy_node(self):
        if self.sim_time:
            set_clock(None)
        if self.server is not None:
            self.server.shutdown()
            self.server.server_close()
        return super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = Bridge()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    except Exception:
        if rclpy.ok():
            raise   # a real failure, not the context closing under it at Ctrl-C
    finally:
        try:   # a second Ctrl-C (launch sends one too) must not break the goodbye
            node.destroy_node()
            if rclpy.ok():
                rclpy.shutdown()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
