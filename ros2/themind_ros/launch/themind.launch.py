"""ros2 launch themind_ros themind.launch.py mind:=/home/robot/mind

Starts the bridge. Pass model_base_url and model to let the mind think with
a model of its own (a local Ollama is http://localhost:11434/v1), and
api_port:=0 to keep the web API off.

With perception:=true it also starts the perception node, which plugs your
robot's own perception into the bridge: zones:=/path/zones.json for places
from its pose, and the topic parameters in perception.py for detections,
faces, speech and sounds.

With talk:=true it also starts the talk node, a ready-made voice loop: it
answers what was heard with the same model and your persona:="..." (or
persona_file:=...), and publishes the words on /themind/say for your
text-to-speech."""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

ARGS = (("mind", "~/themind-mind"), ("api_port", "6464"), ("api_token", ""),
        ("model_base_url", ""), ("model", ""), ("think_seconds", "300.0"),
        ("reach_seconds", "60.0"), ("intend_seconds", "10.0"), ("mood_seconds", "5.0"),
        ("state_seconds", "10.0"),
        ("battery_topic", "/battery_state"))
PERCEPTION_ARGS = (("zones", ""), ("pose_topic", "/odom"), ("pose_type", "odometry"),
                   ("detections_topic", "/detections"), ("faces_topic", "/themind/faces"),
                   ("speech_topic", "/speech/text"), ("speaker_topic", "/speech/speaker"),
                   ("sounds_topic", "/audio/label"))
TALK_ARGS = (("persona", ""), ("persona_file", ""), ("say_topic", "/themind/say"))


def generate_launch_description():
    return LaunchDescription(
        [DeclareLaunchArgument(name, default_value=value)
         for name, value in ARGS + PERCEPTION_ARGS + TALK_ARGS]
        + [DeclareLaunchArgument("perception", default_value="false"),
           DeclareLaunchArgument("talk", default_value="false")]
        + [Node(package="themind_ros", executable="bridge", name="themind", output="screen",
                parameters=[{name: LaunchConfiguration(name) for name, _v in ARGS}]),
           Node(package="themind_ros", executable="perception", name="themind_perception",
                output="screen", condition=IfCondition(LaunchConfiguration("perception")),
                parameters=[{name: LaunchConfiguration(name) for name, _v in PERCEPTION_ARGS}]),
           Node(package="themind_ros", executable="talk", name="themind_talk",
                output="screen", condition=IfCondition(LaunchConfiguration("talk")),
                parameters=[{name: LaunchConfiguration(name) for name, _v in
                             TALK_ARGS + (("model_base_url", ""), ("model", ""))}])])
