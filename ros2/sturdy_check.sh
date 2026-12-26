#!/usr/bin/env bash
# What goes wrong on a real robot, on real ROS 2: settings written the way
# people write them, nodes that start in the wrong order, a localizer that
# spoke once before anyone listened, messages that make no sense, two robots on
# one network, and "stop" in the middle of a drive (a stand-in Nav2 drives).
#   ros2/sturdy_check.sh       (with ROS 2 and nav2_msgs installed)
set -eo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/.." && pwd)
PY=${PYTHON:-python3}
WS=$(mktemp -d)
mkdir -p "$WS/src" "$WS/work" && cp -r "$HERE/themind_ros" "$WS/src/"
source "/opt/ros/${ROS_DISTRO:-jazzy}/setup.bash"
cd "$WS"
$PY -m colcon build > "$WS/build.log" 2>&1 || { cat "$WS/build.log"; exit 1; }
source install/setup.bash
export PYTHONPATH="$REPO:$PYTHONPATH"
export ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-62}
ROS2=$(command -v ros2) timeout 150 $PY "$HERE/sturdy/check_sturdy.py" "$WS/install/themind_ros/lib/themind_ros" "$WS/work"
