#!/usr/bin/env bash
# The perception adapters end to end on real ROS 2: a morning published in
# the real message types (odometry, vision_msgs detections, face names,
# speech and speaker, sound labels), through the perception node and the
# bridge, and what the mind came away with checked.
#   ros2/perception_check.sh      (with ROS 2 and vision_msgs installed)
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
export ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-43}
cat > "$WS/zones.json" <<'JSON'
{"zones": [{"name": "kitchen", "min": [-6, -3], "max": [-2, 3]},
           {"name": "garden", "polygon": [[2, -3], [8, -3], [8, 3], [2, 3]]}]}
JSON
BIN="$WS/install/themind_ros/lib/themind_ros"
$PY "$BIN/bridge" --ros-args -p mind:="$WS/mind" -p api_port:=0 \
    -p reach_seconds:=0.0 -p state_seconds:=0.0 > "$WS/bridge.log" 2>&1 &
BRIDGE=$!
$PY "$BIN/perception" --ros-args -p zones:="$WS/zones.json" -p gone_seconds:=3.0 \
    > "$WS/perception.log" 2>&1 &
PERCEPTION=$!
stop() {
  kill -INT $PERCEPTION $BRIDGE 2>/dev/null || true
  for _ in 1 2 3 4 5 6 7 8 9 10; do
    kill -0 $PERCEPTION 2>/dev/null || kill -0 $BRIDGE 2>/dev/null || break; sleep 1
  done
  kill -9 $PERCEPTION $BRIDGE 2>/dev/null || true
}
timeout 90 $PY "$HERE/perception/perceive_morning.py" "$WS/report.json" > "$WS/morning.log" 2>&1 \
    || { cat "$WS/morning.log" "$WS/perception.log" "$WS/bridge.log"; stop; exit 1; }
stop
$PY "$HERE/perception/check_perception.py" "$WS/mind" "$WS/report.json" \
    || { cat "$WS/perception.log" "$WS/bridge.log"; exit 1; }
