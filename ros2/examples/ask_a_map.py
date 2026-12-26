"""An example of YOUR side: when the mind asks the way somewhere, look it up
on a map service you choose, and hand back what it says.

    python3 ros2/examples/ask_a_map.py --ros-args \\
        -p home:="51.50000,-0.10000" \\
        -p route_url:=https://your-router.example \\
        -p search_url:=https://your-place-search.example

theMind never opens a connection, and never says where home is. Asked to go
somewhere nobody has shown it, it publishes what it wants to know on
/themind/map_request: {"id", "to": "bakery", "near": "on Mill Road"}. This node
looks it up and answers on /themind/map. Nothing is allowed by that: the mind
says the way out loud, and a grown-up who lives there says yes to it or not.

It speaks two common kinds of service, and has no default for either:
- `route_url`: a router with the OSRM web API, with a `profile` for walking.
- `search_url`: a place search with the Nominatim web API (`/search?q=`).
Or no search at all: `places` is a JSON file of your own,
{"bakery": [51.5019, -0.0955], ...}, which is looked in first.

Read this before you point it at a service: asking for a way tells that
service where your home is, and where you're going. Running a router yourself,
or one on your own network, tells nobody. Public ones have rules of their own
about who may use them and how much.

A router says which way to go and not which roads that crosses, so this leaves
"crossings" out. The mind then goes only beside a grown-up from home, notes the
roads they cross together, and asks afterwards whether those are the ones.
"""
import json
import math
import threading
import urllib.parse
import urllib.request

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import String

PARAMS = (("home", ""), ("route_url", ""), ("search_url", ""), ("places", ""), ("profile", "foot"),
          ("within_km", 5.0), ("timeout", 10.0), ("agent", "robot-map-example"))


def fetch(url, timeout=10.0, agent="robot-map-example"):
    ask = urllib.request.Request(url, headers={"User-Agent": agent, "Accept": "application/json"})
    with urllib.request.urlopen(ask, timeout=timeout) as answer:
        return json.loads(answer.read(4000000).decode("utf-8"))


def metres(a, b):
    x = math.radians(b[1] - a[1]) * math.cos(math.radians((a[0] + b[0]) / 2.0))
    return 6371000.0 * math.hypot(x, math.radians(b[0] - a[0]))


def find(to, near, home, places=None, search=None, within_km=5.0):
    """(lat, lon, what the map calls it), or None. `search` takes a query
    string and returns the service's answer."""
    for name, spot in (places or {}).items():
        if name.strip().lower() == str(to).strip().lower():
            return float(spot[0]), float(spot[1]), name
    if search is None:
        return None
    dlat = within_km / 111.32
    dlon = dlat / max(0.1, math.cos(math.radians(home[0])))
    near = str(near or "").strip()
    for word in ("on ", "in ", "at ", "by ", "near "):
        near = near[len(word):] if near.lower().startswith(word) else near
    got = search(urllib.parse.urlencode({
        "q": ", ".join(x for x in (str(to), near) if x), "format": "jsonv2", "limit": 5, "bounded": 1,
        "viewbox": "%.5f,%.5f,%.5f,%.5f" % (home[1] - dlon, home[0] + dlat, home[1] + dlon, home[0] - dlat)}))
    spots = [(float(p["lat"]), float(p["lon"]), str(p.get("display_name") or p.get("name") or to)[:120]) for p in got or []]
    spots = [p for p in spots if metres(home, p) <= within_km * 1000.0]
    return min(spots, key=lambda p: metres(home, p)) if spots else None


def in_words(step):
    """One step of a route, said the way a person would."""
    turn, road = step.get("maneuver") or {}, str(step.get("name") or "").strip()
    kind, side = turn.get("type"), str(turn.get("modifier") or "").replace("uturn", "around")
    if kind == "arrive":
        return "and you're there"
    if kind == "depart":
        return "start along %s" % road if road else "set off"
    if side in ("", "straight"):
        return "straight on along %s" % road if road else "straight on"
    return "%s%s" % (side, " onto %s" % road if road else "")


def as_way(answer):
    """What a router with the OSRM web API said, the way /themind/map takes
    it. It doesn't say which roads the way crosses, so neither does this."""
    if (answer or {}).get("code") != "Ok" or not answer.get("routes"):
        return {"problem": "no way there on foot"}
    route, steps, gone = answer["routes"][0], [], 0.0
    for leg in route.get("legs") or []:
        for step in leg.get("steps") or []:
            steps.append({"text": in_words(step), "metres": round(gone)})
            gone += float(step.get("distance") or 0.0)
    return {"minutes": round(max(1.0, float(route["duration"]) / 60.0), 1), "metres": round(float(route["distance"])),
            "steps": steps, "path": [[lat, lon] for lon, lat in route["geometry"]["coordinates"]]}


class AskAMap(Node):
    def __init__(self):
        super().__init__("ask_a_map")
        for name, value in PARAMS:
            self.declare_parameter(name, value)
        self.set = {name: self.get_parameter(name).value for name, _v in PARAMS}
        try:
            self.home = [float(x) for x in self.set["home"].split(",")]
            assert len(self.home) == 2
        except (ValueError, AssertionError):
            raise SystemExit("ask_a_map: -p home:=\"<lat>,<lon>\" says where it starts from")
        if not self.set["route_url"]:
            raise SystemExit("ask_a_map: -p route_url:=<your router>, there is no default (see the top of this file)")
        self.places = {}
        if self.set["places"]:
            with open(self.set["places"], encoding="utf-8") as f:
                self.places = json.load(f)
        self.pub = self.create_publisher(String, "/themind/map", 10)
        self.create_subscription(String, "/themind/map_request", self.on_request, 10)

    def on_request(self, msg):
        # a slow map mustn't hold up the node
        threading.Thread(target=self.answer, args=(json.loads(msg.data),), daemon=True).start()

    def get(self, url):
        return fetch(url, self.set["timeout"], self.set["agent"])

    def answer(self, want):
        try:
            search = None
            if self.set["search_url"]:
                def search(query):
                    return self.get("%s/search?%s" % (self.set["search_url"].rstrip("/"), query))
            spot = find(want["to"], want.get("near"), self.home, self.places, search, self.set["within_km"])
            if spot is None:
                way = {"problem": "the map doesn't know it, or it's too far to walk"}
            else:
                way = as_way(self.get("%s/route/v1/%s/%.6f,%.6f;%.6f,%.6f?steps=true&overview=full&geometries=geojson" % (
                    self.set["route_url"].rstrip("/"), self.set["profile"], self.home[1], self.home[0], spot[1], spot[0])))
                way["found"] = spot[2]
            way["source"] = urllib.parse.urlsplit(self.set["route_url"]).hostname
        except Exception as e:      # no network, a service that says no, an answer that isn't one
            self.get_logger().warning("the map didn't answer: %s" % e)
            return                  # the mind asks again in a few minutes, and then says so
        self.pub.publish(String(data=json.dumps(dict(way, id=want["id"]))))


def main():
    rclpy.init()
    node = AskAMap()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
