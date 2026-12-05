#!/usr/bin/env bash
# An afternoon in a household, end to end on real ROS 2: the perception node
# (faces, an activity recognizer, sounds, speech), the bridge (what its body
# can't do, who to call) and the talk node with a stand-in model. Caring that
# notices, knowing the family, knowing its own body, and raising what is wrong.
#   ros2/care_check.sh      (with ROS 2 installed; about 70 seconds)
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
export ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-50}
ZONE=$($PY "$HERE/care/seed_mind.py" "$WS/mind")
$PY "$HERE/care/model_stub.py" "$WS/port" "$WS/requests.jsonl" &
MODEL=$!
disown $MODEL
for _ in $(seq 50); do [ -s "$WS/port" ] && break; sleep 0.1; done
URL="http://127.0.0.1:$(cat "$WS/port")/v1"
BIN="$WS/install/themind_ros/lib/themind_ros"
$PY "$BIN/bridge" --ros-args -p mind:="$WS/mind" -p api_port:=0 -p model_base_url:="$URL" \
    -p model:=stand-in -p think_seconds:=0.0 -p reach_seconds:=1.0 -p intend_seconds:=1.0 \
    -p mood_seconds:=0.0 -p state_seconds:=0.0 -p timezone:="$ZONE" \
    -p cannot:="go upstairs, lift heavy things, go outside" \
    -p emergency_contact:="Sam, on 555-0100" > "$WS/bridge.log" 2>&1 &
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
timeout 150 $PY "$HERE/care/day.py" "$WS/report.json" > "$WS/day.log" 2>&1 \
    || { cat "$WS/day.log" "$WS/perception.log" "$WS/talk.log" "$WS/bridge.log"; stop; exit 1; }
stop
$PY "$HERE/care/check_care.py" "$WS/mind" "$WS/report.json" "$WS/requests.jsonl" \
    || { cat "$WS/perception.log" "$WS/talk.log" "$WS/bridge.log"; exit 1; }
