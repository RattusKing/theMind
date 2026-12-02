#!/usr/bin/env bash
# The voice loop end to end on real ROS 2: a mind that talked with Sam ten
# hours ago, the bridge, and the talk node with a stand-in model. Sam walks
# in, the robot brings something up first, Sam answers, the battery runs low;
# then what was said, what the model was asked, and the moods it showed are
# checked.
#   ros2/talk_check.sh      (with ROS 2 installed)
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
export ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-44}
$PY "$HERE/talk/seed_mind.py" "$WS/mind"
$PY "$HERE/talk/model_stub.py" "$WS/port" "$WS/requests.jsonl" &
MODEL=$!
disown $MODEL   # it is stopped at the end; the shell need not announce it
for _ in $(seq 50); do [ -s "$WS/port" ] && break; sleep 0.1; done
BIN="$WS/install/themind_ros/lib/themind_ros"
$PY "$BIN/bridge" --ros-args -p mind:="$WS/mind" -p api_port:=0 -p reach_seconds:=1.0 \
    -p intend_seconds:=0.0 -p mood_seconds:=1.0 -p state_seconds:=0.0 > "$WS/bridge.log" 2>&1 &
BRIDGE=$!
$PY "$BIN/talk" --ros-args -p model_base_url:="http://127.0.0.1:$(cat "$WS/port")/v1" \
    -p model:=stand-in -p persona:="You are Pip, a small, curious house robot." \
    > "$WS/talk.log" 2>&1 &
TALK=$!
stop() {
  kill -INT $TALK $BRIDGE 2>/dev/null || true
  for _ in 1 2 3 4 5 6 7 8 9 10; do
    kill -0 $TALK 2>/dev/null || kill -0 $BRIDGE 2>/dev/null || break; sleep 1
  done
  kill -9 $TALK $BRIDGE $MODEL 2>/dev/null || true
}
timeout 90 $PY "$HERE/talk/converse.py" "$WS/report.json" > "$WS/converse.log" 2>&1 \
    || { cat "$WS/converse.log" "$WS/talk.log" "$WS/bridge.log"; stop; exit 1; }
stop
$PY "$HERE/talk/check_talk.py" "$WS/mind" "$WS/report.json" "$WS/requests.jsonl" \
    || { cat "$WS/talk.log" "$WS/bridge.log"; exit 1; }
