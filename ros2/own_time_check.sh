#!/usr/bin/env bash
# Two robots with time of their own, end to end on real ROS 2: two bridges on
# simulated time, two and a half days in about a minute. They make things,
# open what is within their reach, write to each other, and become more than
# friends; what they may not do, they can't. No model: their nature decides.
#   ros2/own_time_check.sh    (with ROS 2 installed; about 90 seconds)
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
export ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-58}
BIN="$WS/install/themind_ros/lib/themind_ros"
$PY "$HERE/own/seed_minds.py" "$WS/minds"
PORTS=($($PY -c "
import socket
s = [socket.socket() for _ in range(2)]
[x.bind(('127.0.0.1', 0)) for x in s]
print(*[x.getsockname()[1] for x in s])"))

PIDS=()
i=0
for NAME in pip juniper; do
  $PY "$BIN/bridge" --ros-args -r __node:="themind_$NAME" -p use_sim_time:=true \
      -p mind:="$WS/minds/$NAME" -p api_port:="${PORTS[$i]}" -p think_seconds:=1200.0 \
      -p reach_seconds:=0.0 -p intend_seconds:=0.0 -p state_seconds:=3600.0 -p timezone:=UTC \
      > "$WS/$NAME.log" 2>&1 &
  PIDS+=($!)
  i=$((i + 1))
done
FAILED=0
timeout 180 $PY "$HERE/own/days.py" "$WS/minds" "${PORTS[0]}" "${PORTS[1]}" > "$WS/days.log" 2>&1 || FAILED=1
kill -INT "${PIDS[@]}" 2>/dev/null || true
for _ in 1 2 3 4 5 6 7 8 9 10; do
  kill -0 "${PIDS[0]}" 2>/dev/null || kill -0 "${PIDS[1]}" 2>/dev/null || break; sleep 1
done
kill -9 "${PIDS[@]}" 2>/dev/null || true
wait 2>/dev/null || true
[ $FAILED = 0 ] || { cat "$WS"/*.log; exit 1; }
$PY "$HERE/own/check_own.py" "$WS/minds" || { cat "$WS"/*.log; exit 1; }
