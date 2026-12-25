#!/usr/bin/env bash
# A robot that gets better by itself, end to end on real ROS 2: a bridge on
# simulated time, nine days in a minute and a half. The garden door is locked
# in the evening and nobody tells it. It noticed, worked out a way of its own,
# and tries it; every night it marks its own exam; and what a person takes
# back stays back.
#   ros2/learning_check.sh    (with ROS 2 installed; about two minutes)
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
export ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-61}
$PY "$HERE/learning/seed_mind.py" "$WS/mind"
$PY "$HERE/learning/model_stub.py" "$WS/port" "$WS/requests.jsonl" &
MODEL=$!
for _ in $(seq 50); do [ -s "$WS/port" ] && break; sleep 0.1; done
$PY "$WS/install/themind_ros/lib/themind_ros/bridge" --ros-args -p use_sim_time:=true \
    -p mind:="$WS/mind" -p model_base_url:="http://127.0.0.1:$(cat "$WS/port")/v1" \
    -p model:=stand-in -p think_seconds:=900.0 -p intend_seconds:=900.0 -p reach_seconds:=0.0 \
    -p state_seconds:=3600.0 -p timezone:=UTC > "$WS/bridge.log" 2>&1 &
BRIDGE=$!
FAILED=0
timeout 240 $PY "$HERE/learning/days.py" "$WS/mind" "$WS/report.json" > "$WS/days.log" 2>&1 || FAILED=1
kill -INT "$BRIDGE" 2>/dev/null || true
for _ in 1 2 3 4 5 6 7 8 9 10; do kill -0 "$BRIDGE" 2>/dev/null || break; sleep 1; done
kill -9 "$BRIDGE" "$MODEL" 2>/dev/null || true
wait 2>/dev/null || true
[ $FAILED = 0 ] || { cat "$WS"/*.log; exit 1; }
$PY "$HERE/learning/check_learning.py" "$WS/mind" "$WS/report.json" || { cat "$WS"/*.log; exit 1; }
