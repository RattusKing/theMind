#!/usr/bin/env bash
# An afternoon with an android, end to end on real ROS 2: the perception node
# (faces, expressions, voice emotion, speech), the bridge, and the talk node
# streaming a stand-in model. Reading people, conduct (stop, never resisting
# being turned off, saying why, honest about being a robot), and timing
# (spoken to or overheard, interrupted, listening out loud, where to look).
#   ros2/android_check.sh      (with ROS 2 installed; about 90 seconds)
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
export ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-49}
$PY "$HERE/android/seed_mind.py" "$WS/mind"
$PY "$HERE/android/model_stub.py" "$WS/port" "$WS/requests.jsonl" &
MODEL=$!
disown $MODEL
for _ in $(seq 50); do [ -s "$WS/port" ] && break; sleep 0.1; done
URL="http://127.0.0.1:$(cat "$WS/port")/v1"
BIN="$WS/install/themind_ros/lib/themind_ros"
$PY "$BIN/bridge" --ros-args -p mind:="$WS/mind" -p api_port:=0 -p model_base_url:="$URL" \
    -p model:=stand-in -p think_seconds:=0.0 -p reach_seconds:=1.0 -p intend_seconds:=1.0 \
    -p mood_seconds:=0.0 -p state_seconds:=0.0 > "$WS/bridge.log" 2>&1 &
BRIDGE=$!
$PY "$BIN/perception" --ros-args -p "detections_topic:=''" -p "sounds_topic:=''" \
    -p gone_seconds:=3.0 -p speaker_window_seconds:=3.0 > "$WS/perception.log" 2>&1 &
PERCEPTION=$!
$PY "$BIN/talk" --ros-args -p model_base_url:="$URL" -p model:=stand-in -p stream:=true \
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
timeout 150 $PY "$HERE/android/day.py" "$WS/report.json" > "$WS/day.log" 2>&1 \
    || { cat "$WS/day.log" "$WS/perception.log" "$WS/talk.log" "$WS/bridge.log"; stop; exit 1; }
stop
$PY "$HERE/android/check_android.py" "$WS/mind" "$WS/report.json" "$WS/requests.jsonl" \
    || { cat "$WS/perception.log" "$WS/talk.log" "$WS/bridge.log"; exit 1; }
