#!/usr/bin/env bash
# A robot that goes out, end to end on real ROS 2: a small neighborhood with a
# road, cars, a store and strangers, at fifteen times real time. It goes only
# with a yes, crosses only when its body says the road is clear, turns back in
# a storm, and when someone carries it off it stays put and home hears.
#   ros2/outside_check.sh    (with ROS 2 installed; about two minutes)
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
export ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-62}
$PY "$HERE/outside/seed_mind.py" "$WS/mind"
$PY "$WS/install/themind_ros/lib/themind_ros/bridge" --ros-args -p use_sim_time:=true \
    -p mind:="$WS/mind" -p think_seconds:=0.0 -p intend_seconds:=60.0 -p reach_seconds:=0.0 \
    -p state_seconds:=60.0 -p attention_seconds:=5.0 -p timezone:=UTC -p api_port:=0 \
    -p emergency_contact:="Sam's phone" > "$WS/bridge.log" 2>&1 &
BRIDGE=$!
FAILED=0
timeout 240 $PY "$HERE/outside/street.py" "$WS/report.json" > "$WS/street.log" 2>&1 || FAILED=1
kill -INT "$BRIDGE" 2>/dev/null || true
for _ in 1 2 3 4 5 6 7 8 9 10; do kill -0 "$BRIDGE" 2>/dev/null || break; sleep 1; done
kill -9 "$BRIDGE" 2>/dev/null || true
wait 2>/dev/null || true
[ $FAILED = 0 ] || { cat "$WS"/*.log; exit 1; }
$PY "$HERE/outside/check_outside.py" "$WS/mind" "$WS/report.json" || { cat "$WS"/*.log; exit 1; }
