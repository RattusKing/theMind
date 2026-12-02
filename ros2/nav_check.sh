#!/usr/bin/env bash
# Wants into movement, end to end on real ROS 2: a mind that wants to go back
# to the garden and up to the attic, the bridge offering those wants, the
# example node ros2/examples/go_where_it_wants.py choosing to act on them, and
# a stand-in Nav2 that can reach the garden and the dock but not the attic.
# A battery running low on the way adds a need to charge.
#   ros2/nav_check.sh       (with ROS 2 and nav2_msgs installed)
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
export ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-45}
cat > "$WS/zones.json" <<'JSON'
{"zones": [{"name": "kitchen", "min": [-6, -3], "max": [-2, 3]},
           {"name": "garden", "polygon": [[2, -3], [8, -3], [8, 3], [2, 3]]},
           {"name": "attic", "min": [0, 10], "max": [4, 14]},
           {"name": "dock", "min": [-9, -1], "max": [-7, 1]}]}
JSON
$PY "$HERE/nav/seed_mind.py" "$WS/mind"
BIN="$WS/install/themind_ros/lib/themind_ros"
$PY "$HERE/nav/fake_nav2.py" "$WS/goals.jsonl" > "$WS/nav2.log" 2>&1 &
NAV=$!
$PY "$BIN/bridge" --ros-args -p mind:="$WS/mind" -p api_port:=0 -p reach_seconds:=0.0 \
    -p intend_seconds:=0.5 -p mood_seconds:=0.0 -p state_seconds:=0.0 > "$WS/bridge.log" 2>&1 &
BRIDGE=$!
$PY "$HERE/examples/go_where_it_wants.py" --ros-args -p zones:="$WS/zones.json" \
    > "$WS/example.log" 2>&1 &
EXAMPLE=$!
stop() {
  kill -INT $EXAMPLE $BRIDGE $NAV 2>/dev/null || true
  for _ in 1 2 3 4 5 6 7 8 9 10; do
    kill -0 $EXAMPLE 2>/dev/null || kill -0 $BRIDGE 2>/dev/null || kill -0 $NAV 2>/dev/null \
        || break; sleep 1
  done
  kill -9 $EXAMPLE $BRIDGE $NAV 2>/dev/null || true
}
timeout 90 $PY "$HERE/nav/drive.py" 14 > "$WS/drive.log" 2>&1 \
    || { cat "$WS/drive.log" "$WS/example.log" "$WS/bridge.log"; stop; exit 1; }
stop
$PY "$HERE/nav/check_nav.py" "$WS/mind" "$WS/goals.jsonl" \
    || { cat "$WS/example.log" "$WS/nav2.log" "$WS/bridge.log"; exit 1; }
