#!/usr/bin/env bash
# A night in a household, end to end on real ROS 2: the perception node
# (faces, expressions, an activity recognizer, sounds, speech), the bridge
# (quiet hours, the family's dog) and the talk node with a stand-in model.
# Quiet hours and sleep, routines that come round again, who it takes
# requests from, how to say it, and pets.
#   ros2/night_check.sh      (with ROS 2 installed; about 75 seconds)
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
export ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-51}
ZONE=$($PY "$HERE/night/seed_mind.py" "$WS/mind")
$PY "$HERE/night/model_stub.py" "$WS/port" "$WS/requests.jsonl" &
MODEL=$!
disown $MODEL
for _ in $(seq 50); do [ -s "$WS/port" ] && break; sleep 0.1; done
URL="http://127.0.0.1:$(cat "$WS/port")/v1"
BIN="$WS/install/themind_ros/lib/themind_ros"
$PY "$BIN/bridge" --ros-args -p mind:="$WS/mind" -p api_port:=0 -p model_base_url:="$URL" \
    -p model:=stand-in -p think_seconds:=0.0 -p reach_seconds:=1.0 -p intend_seconds:=1.0 \
    -p mood_seconds:=0.0 -p state_seconds:=1.0 -p timezone:="$ZONE" \
    -p quiet_hours:="22:00-07:00" -p pets:="Rex:dog" > "$WS/bridge.log" 2>&1 &
BRIDGE=$!
$PY "$BIN/perception" --ros-args -p "detections_topic:=''" -p gone_seconds:=6.0 \
    > "$WS/perception.log" 2>&1 &
PERCEPTION=$!
$PY "$BIN/talk" --ros-args -p model_base_url:="$URL" -p model:=stand-in \
    -p persona:="You are Pip, a small, curious house robot." > "$WS/talk.log" 2>&1 &
TALK=$!
stop() {
  kill -INT $TALK $PERCEPTION $BRIDGE 2>/dev/null || true
  for _ in 1 2 3 4 5 6 7 8 9 10; do
    kill -0 $TALK 2>/dev/null || kill -0 $PERCEPTION 2>/dev/null || kill -0 $BRIDGE 2>/dev/null \
        || break; sleep 1
  done
  kill -9 $TALK $PERCEPTION $BRIDGE $MODEL 2>/dev/null || true
}
timeout 160 $PY "$HERE/night/day.py" "$WS/report.json" > "$WS/day.log" 2>&1 \
    || { cat "$WS/day.log" "$WS/perception.log" "$WS/talk.log" "$WS/bridge.log"; stop; exit 1; }
stop
$PY "$HERE/night/check_night.py" "$WS/mind" "$WS/report.json" "$WS/requests.jsonl" \
    || { cat "$WS/perception.log" "$WS/talk.log" "$WS/bridge.log"; exit 1; }
