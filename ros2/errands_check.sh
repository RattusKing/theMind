#!/usr/bin/env bash
# Errands and yard work, end to end on real ROS 2, at fifteen times real time.
# Sent to a bakery nobody has shown it, it asks for a map; ask_a_map.py (the
# owner's side) looks the way up on a small map service on this computer, and
# Sam says yes. Then soup for a neighbour, raking with a child and a shower in
# the way, a mower, the edge of its yard, droopy tomatoes, and a walk.
#   ros2/errands_check.sh    (with ROS 2 installed; about two minutes)
set -eo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/.." && pwd)
PY=${PYTHON:-python3}
WS=$(mktemp -d)
mkdir -p "$WS/src" && cp -r "$HERE/themind_ros" "$WS/src/"
source "/opt/ros/${ROS_DISTRO:-jazzy}/setup.bash"
cd "$WS"
$PY -m colcon build > "$WS/build.log" 2>&1 || { cat "$WS/build.log"; exit 1; }
source install/setup.bash
export PYTHONPATH="$REPO:$PYTHONPATH"
export ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-63}
ZONE=$($PY "$HERE/errands/seed_mind.py" "$WS/mind")
$PY "$WS/install/themind_ros/lib/themind_ros/bridge" --ros-args -p use_sim_time:=true \
    -p mind:="$WS/mind" -p think_seconds:=0.0 -p intend_seconds:=60.0 -p reach_seconds:=3.0 \
    -p state_seconds:=60.0 -p attention_seconds:=5.0 -p timezone:="$ZONE" -p api_port:=0 \
    -p emergency_contact:="Sam's phone" > "$WS/bridge.log" 2>&1 &
BRIDGE=$!
PORT=$($PY -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')
$PY "$HERE/examples/ask_a_map.py" --ros-args -p home:="51.5,-0.1" -p route_url:="http://127.0.0.1:$PORT" \
    -p search_url:="http://127.0.0.1:$PORT" > "$WS/map.log" 2>&1 &
MAP=$!
FAILED=0
timeout 240 $PY "$HERE/errands/day.py" "$WS/report.json" "$PORT" > "$WS/day.log" 2>&1 || FAILED=1
kill -INT "$BRIDGE" "$MAP" 2>/dev/null || true
for _ in 1 2 3 4 5 6 7 8 9 10; do kill -0 "$BRIDGE" 2>/dev/null || break; sleep 1; done
kill -9 "$BRIDGE" "$MAP" 2>/dev/null || true
wait 2>/dev/null || true
[ $FAILED = 0 ] || { cat "$WS"/*.log; exit 1; }
$PY "$HERE/errands/check_errands.py" "$WS/mind" "$WS/report.json" || { cat "$WS"/*.log; exit 1; }
