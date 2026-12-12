#!/usr/bin/env bash
# Real perception, end to end, on real ROS 2 and in Gazebo: a camera that
# really renders, read by a real object detector (SSD MobileNet, ONNX); every
# voice in the room spoken by espeak-ng and heard by Whisper, the robot's own
# coming back into its microphone. theMind's perception node, bridge and talk
# node (with a stand-in dialogue model) do the rest.
#   ros2/models_check.sh   (ROS 2 Jazzy, ros-jazzy-ros-gz, ros-jazzy-vision-msgs,
#                           espeak-ng, and pip install onnxruntime faster-whisper;
#                           about three minutes, no GPU needed)
set -eo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/.." && pwd)
PY=${PYTHON:-python3}
CACHE=${THEMIND_MODELS:-$HOME/.cache/themind-models}
WS=$(mktemp -d)
echo "working in $WS"
$PY "$HERE/models/fetch.py" "$CACHE"
mkdir -p "$WS/src" && cp -r "$HERE/themind_ros" "$WS/src/"
source "/opt/ros/${ROS_DISTRO:-jazzy}/setup.bash"
cd "$WS"
$PY -m colcon build > "$WS/build.log" 2>&1 || { cat "$WS/build.log"; exit 1; }
source install/setup.bash
export PYTHONPATH="$REPO:$PYTHONPATH"
export ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-48}
export GZ_PARTITION="themind_models_$$"
sed "s#@STUDY@#$CACHE/study.jpg#; s#@LIVING@#$CACHE/living_room.jpg#" \
    "$HERE/models/rooms.sdf.in" > "$WS/rooms.sdf"
$PY "$HERE/models/seed_mind.py" "$WS/mind"
$PY "$HERE/models/model_stub.py" "$WS/port" "$WS/requests.jsonl" &
MODEL=$!
disown $MODEL
for _ in $(seq 50); do [ -s "$WS/port" ] && break; sleep 0.1; done
URL="http://127.0.0.1:$(cat "$WS/port")/v1"
BIN="$WS/install/themind_ros/lib/themind_ros"
PIDS=()
stop() {
  for p in "${PIDS[@]}"; do kill -INT "$p" 2>/dev/null || true; done
  for _ in 1 2 3 4 5 6 7 8 9 10; do
    alive=0; for p in "${PIDS[@]}"; do kill -0 "$p" 2>/dev/null && alive=1; done
    [ $alive = 0 ] && break; sleep 1
  done
  for p in "${PIDS[@]}"; do kill -9 "$p" 2>/dev/null || true; done
  kill -9 $MODEL 2>/dev/null || true
  pkill -9 -f "gz sim -s -r --headless-rendering $WS/rooms.sdf" 2>/dev/null || true
}
trap stop EXIT
gz sim -s -r --headless-rendering "$WS/rooms.sdf" > "$WS/gazebo.log" 2>&1 &
PIDS+=($!)
"/opt/ros/${ROS_DISTRO:-jazzy}/lib/ros_gz_bridge/parameter_bridge" \
    /robot/camera@sensor_msgs/msg/Image[gz.msgs.Image \
    /model/robot/odometry@nav_msgs/msg/Odometry[gz.msgs.Odometry \
    > "$WS/gz_bridge.log" 2>&1 &
PIDS+=($!)
$PY "$HERE/examples/see_with_onnx.py" --ros-args -p model:="$CACHE/ssd_mobilenet_v1_12.onnx" \
    -p image_topic:=/robot/camera > "$WS/see.log" 2>&1 &
PIDS+=($!)
$PY "$HERE/examples/hear_with_whisper.py" --ros-args -p model:=base.en \
    -p model_dir:="$CACHE/whisper" > "$WS/hear.log" 2>&1 &
PIDS+=($!)
# Three real models share a two-CPU runner here, and the detector can fall
# far below the 1.5 frames a second that 3 frames in 2 seconds needs (once to a
# frame every ten seconds): give it 30, and the day waits in the study until
# the laptop and the keyboard have been seen.
$PY "$BIN/perception" --ros-args -p zones:="$HERE/models/zones.json" \
    -p pose_topic:=/model/robot/odometry -p "sounds_topic:=''" -p gone_seconds:=6.0 \
    -p speaker_window_seconds:=10.0 -p seen_window_seconds:=30.0 > "$WS/perception.log" 2>&1 &
PIDS+=($!)
$PY "$BIN/bridge" --ros-args -p mind:="$WS/mind" -p api_port:=0 -p model_base_url:="$URL" \
    -p model:=stand-in -p think_seconds:=0.0 -p reach_seconds:=1.0 -p intend_seconds:=0.0 \
    -p mood_seconds:=0.0 -p state_seconds:=0.0 -p timezone:=UTC > "$WS/bridge.log" 2>&1 &
PIDS+=($!)
$PY "$BIN/talk" --ros-args -p model_base_url:="$URL" -p model:=stand-in \
    -p persona:="You are Pip, a small, curious house robot." > "$WS/talk.log" 2>&1 &
PIDS+=($!)
show() { for f in day see hear perception talk bridge gz_bridge gazebo; do
           echo "== $f"; tail -n 30 "$WS/$f.log" 2>/dev/null; done; }
timeout 450 $PY "$HERE/models/day.py" "$WS/report.json" > "$WS/day.log" 2>&1 \
    || { show; exit 1; }
stop
trap - EXIT
$PY "$HERE/models/check_models.py" "$WS/mind" "$WS/report.json" "$WS/requests.jsonl" \
    || { show; exit 1; }
