"""ros2 launch themind_ros themind.launch.py mind:=/home/robot/mind

Starts the bridge. Pass model_base_url and model to let the mind think with
a model of its own (a local Ollama is http://localhost:11434/v1), and
api_port:=0 to keep the web API off. Every setting in the README is an
argument here too, by the same name.

With perception:=true it also starts the perception node, which plugs your
robot's own perception into the bridge: zones:=/path/zones.json for places
from its pose, and the topic parameters in perception.py for detections,
faces, speech and sounds.

With talk:=true it also starts the talk node, a ready-made voice loop: it
answers what was heard with the same model and your persona:="..." (or
persona_file:=...), and publishes the words on /themind/say for your
text-to-speech.

With namespace:=pip everything is under /pip (/pip/themind/heard, ...), for
more than one robot on the same network. In a simulation, use_sim_time:=true."""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

# Settings that are words, whatever they look like: a phone number is not a
# number here, or it would lose its first zeros.
ARGS = (("mind", "~/themind-mind"), ("api_token", ""), ("model_base_url", ""), ("model", ""),
        ("battery_topic", "battery_state"), ("fix_topic", "fix"), ("private_places", ""),
        ("timezone", ""), ("can", ""), ("cannot", ""), ("emergency_contact", ""),
        ("quiet_hours", ""), ("pets", ""), ("outside_places", ""))
NUMBERS = (("api_port", "6464"), ("think_seconds", "300.0"), ("reach_seconds", "60.0"),
           ("intend_seconds", "10.0"), ("mood_seconds", "5.0"), ("state_seconds", "10.0"),
           ("attention_seconds", "0.5"), ("urgent_seconds", "1.0"), ("outing_seconds", "1.0"))
PERCEPTION_ARGS = (("zones", ""), ("pose_topic", "odom"), ("pose_type", "odometry"),
                   ("detections_topic", "detections"), ("detections_type", "2d"),
                   ("faces_topic", "themind/faces"), ("faces_type", "names"),
                   ("speech_topic", "speech/text"), ("speaker_topic", "speech/speaker"),
                   ("sounds_topic", "audio/label"), ("expressions_topic", "faces/expression"),
                   ("voice_emotion_topic", "speech/emotion"),
                   ("activities_topic", "people/activity"), ("ignore_labels", ""))
TALK_ARGS = (("persona", ""), ("persona_file", ""), ("name", ""), ("say_topic", "themind/say"),
             ("voice_activity_topic", "speech/active"))
SWITCHES = (("speak_first", "true"), ("stream", "false"))


def _given(words, others=()):
    said = {name: ParameterValue(LaunchConfiguration(name), value_type=str) for name, _v in words}
    said.update({name: LaunchConfiguration(name) for name, _v in others + (("use_sim_time", ""),)})
    return [said]


def generate_launch_description():
    where = {"namespace": LaunchConfiguration("namespace"), "output": "screen"}
    return LaunchDescription(
        [DeclareLaunchArgument(name, default_value=value)
         for name, value in ARGS + NUMBERS + PERCEPTION_ARGS + TALK_ARGS + SWITCHES
         + (("namespace", ""), ("use_sim_time", "false"), ("perception", "false"), ("talk", "false"))]
        + [Node(package="themind_ros", executable="bridge", name="themind",
                parameters=_given(ARGS, NUMBERS), **where),
           Node(package="themind_ros", executable="perception", name="themind_perception",
                condition=IfCondition(LaunchConfiguration("perception")),
                parameters=_given(PERCEPTION_ARGS), **where),
           Node(package="themind_ros", executable="talk", name="themind_talk",
                condition=IfCondition(LaunchConfiguration("talk")),
                parameters=_given(TALK_ARGS + (("model_base_url", ""), ("model", "")), SWITCHES), **where)])
