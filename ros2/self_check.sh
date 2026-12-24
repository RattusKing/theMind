#!/usr/bin/env bash
# Two robots, the same days, two different someones, end to end on real ROS 2:
# two bridges and two talk nodes, each pair on its own domain, with a stand-in
# model each. Who it is, what matters to it, how it is seen, being cut off and
# learning to wait, and thinking a question through until asked for the answer.
#   ros2/self_check.sh    (with ROS 2 installed; about 60 seconds)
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
BIN="$WS/install/themind_ros/lib/themind_ros"
DOMAIN=${ROS_DOMAIN_ID:-56}

robot() {   # <folder> <mind id> <domain>
  local W="$1" MODEL BRIDGE TALK URL OK=0
  mkdir -p "$W"
  export ROS_DOMAIN_ID="$3"
  $PY "$HERE/self/seed_mind.py" "$W/mind" "$2" > "$W/seed.log" 2>&1 || { cat "$W/seed.log"; return 1; }
  $PY "$HERE/self/model_stub.py" "$W/port" "$W/requests.jsonl" &
  MODEL=$!
  for _ in $(seq 50); do [ -s "$W/port" ] && break; sleep 0.1; done
  URL="http://127.0.0.1:$(cat "$W/port")/v1"
  $PY "$BIN/bridge" --ros-args -p mind:="$W/mind" -p api_port:=0 -p model_base_url:="$URL" \
      -p model:=stand-in -p think_seconds:=0.5 -p intend_seconds:=1.0 -p reach_seconds:=0.0 \
      -p state_seconds:=1.0 -p timezone:=UTC > "$W/bridge.log" 2>&1 &
  BRIDGE=$!
  $PY "$BIN/talk" --ros-args -p model_base_url:="$URL" -p model:=stand-in \
      -p persona:="You are Pip, a small house robot." > "$W/talk.log" 2>&1 &
  TALK=$!
  timeout 120 $PY "$HERE/self/day.py" "$W/report.json" > "$W/day.log" 2>&1 || OK=1
  kill -INT $TALK $BRIDGE 2>/dev/null || true
  for _ in 1 2 3 4 5 6 7 8 9 10; do
    kill -0 $TALK 2>/dev/null || kill -0 $BRIDGE 2>/dev/null || break; sleep 1
  done
  kill -9 $TALK $BRIDGE $MODEL 2>/dev/null || true
  wait 2>/dev/null || true
  return $OK
}

logs() { cat "$WS"/a/*.log "$WS"/b/*.log; }
robot "$WS/a" 00000000000000a1 "$DOMAIN" & A=$!
robot "$WS/b" 00000000000000d0 "$((DOMAIN + 1))" & B=$!
FAILED=0
wait $A || FAILED=1
wait $B || FAILED=1
[ $FAILED = 0 ] || { logs; exit 1; }
$PY "$HERE/self/check_self.py" "$WS/a" "$WS/b" || { logs; exit 1; }
