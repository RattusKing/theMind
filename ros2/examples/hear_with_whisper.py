"""Real speech-to-text for theMind's perception node: an example of your side.

Your robot may already turn speech into text; this is one written the way a
robot owner would, to show the whole path working with a real model rather
than a script. It takes one utterance at a time (as your voice-activity
detector cuts them) as a WAV file in a std_msgs/UInt8MultiArray, runs
Whisper on the CPU with faster-whisper, and publishes the words on
/speech/text, which is what theMind's perception node listens for.

    pip install faster-whisper numpy
    python3 hear_with_whisper.py --ros-args -p model:=tiny.en

Parameters: `model` (a Whisper size such as `tiny.en` or `base.en`, or a
folder holding a converted model), `model_dir` (where to keep downloaded
models), `audio_topic` (/audio/utterance) and `text_topic` (/speech/text).

theMind's own library needs none of this: it is pure Python and never runs a
model of its own. This file is not part of it.
"""
import io
import wave

import numpy as np
import rclpy
from faster_whisper import WhisperModel
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import String, UInt8MultiArray


def wav_to_16k(data):
    """A WAV file's bytes as 16 kHz mono float samples, which Whisper wants."""
    with wave.open(io.BytesIO(data)) as w:
        rate, width, channels = w.getframerate(), w.getsampwidth(), w.getnchannels()
        raw = w.readframes(w.getnframes())
    if width != 2:
        raise ValueError("16-bit WAV only")
    x = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    if channels > 1:
        x = x.reshape(-1, channels).mean(axis=1)
    if rate != 16000 and len(x):
        n = int(round(len(x) * 16000.0 / rate))
        x = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)
    return x


class HearWithWhisper(Node):
    def __init__(self):
        super().__init__("hear_with_whisper")
        p = {name: self.declare_parameter(name, default).value for name, default in (
            ("model", "tiny.en"), ("model_dir", ""), ("audio_topic", "audio/utterance"),
            ("text_topic", "speech/text"))}
        self.whisper = WhisperModel(p["model"], device="cpu", compute_type="int8",
                                    cpu_threads=2, download_root=p["model_dir"] or None)
        self.pub = self.create_publisher(String, p["text_topic"], 10)
        self.create_subscription(UInt8MultiArray, p["audio_topic"], self._on_audio, 10)
        self.get_logger().info("hearing with Whisper %s, on %s" % (p["model"], p["audio_topic"]))

    def _on_audio(self, msg):
        try:
            audio = wav_to_16k(bytes(msg.data))
            segments, _info = self.whisper.transcribe(audio, language="en", beam_size=1,
                                                      condition_on_previous_text=False)
            text = " ".join(s.text.strip() for s in segments).strip()
        except Exception as e:   # one bad clip never stops the ears
            self.get_logger().warning("could not hear that: %s" % e)
            return
        if text:
            out = String()
            out.data = text
            self.pub.publish(out)
            self.get_logger().info("heard something (%d words)" % len(text.split()))


def main(args=None):
    rclpy.init(args=args)
    node = HearWithWhisper()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
