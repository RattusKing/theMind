"""A real object detector for theMind's perception node: an example of your side.

Your robot almost certainly has a detector already; this is one written the
way a robot owner would, to show the whole path working with a real model
rather than a script. It reads camera frames (sensor_msgs/Image, rgb8 or
bgr8), runs SSD MobileNet v1 (COCO, from the ONNX model zoo) with
onnxruntime, and publishes what it finds as vision_msgs/Detection2DArray,
class ids as plain names ("cup", "remote", "person"), which is what
theMind's perception node listens for.

    pip install onnxruntime numpy
    python3 see_with_onnx.py --ros-args -p model:=/path/to/ssd_mobilenet_v1_12.onnx

Parameters: `model` (the .onnx file), `image_topic` (/camera/image_raw),
`detections_topic` (/detections), `min_score` (0.4: below it, nothing is
published at all), `every_seconds` (0.25: a detector need not run on every
frame, but theMind's perception wants a thing in 3 frames within 2 seconds
before it counts it as seen, so keep it well above 1.5 a second), and `skip_labels` (person,dining table: people are your face
recognizer's to name, and a table is furniture, not a moment).

theMind's own library needs none of this: it is pure Python and never runs a
model of its own. This file is not part of it.
"""
import numpy as np
import onnxruntime as ort
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from vision_msgs.msg import Detection2D, Detection2DArray, ObjectHypothesisWithPose

# COCO's 90 category ids, as the model zoo's SSD MobileNet v1 numbers them.
COCO = {
    1: "person", 2: "bicycle", 3: "car", 4: "motorcycle", 5: "airplane", 6: "bus", 7: "train",
    8: "truck", 9: "boat", 10: "traffic light", 11: "fire hydrant", 13: "stop sign",
    14: "parking meter", 15: "bench", 16: "bird", 17: "cat", 18: "dog", 19: "horse",
    20: "sheep", 21: "cow", 22: "elephant", 23: "bear", 24: "zebra", 25: "giraffe",
    27: "backpack", 28: "umbrella", 31: "handbag", 32: "tie", 33: "suitcase", 34: "frisbee",
    35: "skis", 36: "snowboard", 37: "sports ball", 38: "kite", 39: "baseball bat",
    40: "baseball glove", 41: "skateboard", 42: "surfboard", 43: "tennis racket",
    44: "bottle", 46: "wine glass", 47: "cup", 48: "fork", 49: "knife", 50: "spoon",
    51: "bowl", 52: "banana", 53: "apple", 54: "sandwich", 55: "orange", 56: "broccoli",
    57: "carrot", 58: "hot dog", 59: "pizza", 60: "donut", 61: "cake", 62: "chair",
    63: "couch", 64: "potted plant", 65: "bed", 67: "dining table", 70: "toilet", 72: "tv",
    73: "laptop", 74: "mouse", 75: "remote", 76: "keyboard", 77: "cell phone",
    78: "microwave", 79: "oven", 80: "toaster", 81: "sink", 82: "refrigerator", 84: "book",
    85: "clock", 86: "vase", 87: "scissors", 88: "teddy bear", 89: "hair drier",
    90: "toothbrush",
}


class Detector:
    """SSD MobileNet v1 on one RGB frame: [(name, score, (cx, cy, w, h))], in pixels."""

    def __init__(self, path):
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 2
        self.session = ort.InferenceSession(path, opts, providers=["CPUExecutionProvider"])
        self.input = self.session.get_inputs()[0].name
        self.outputs = {o.name.split(":")[0]: o.name for o in self.session.get_outputs()}

    def __call__(self, rgb, min_score=0.4):
        h, w = rgb.shape[:2]
        got = self.session.run(None, {self.input: rgb[np.newaxis].astype(np.uint8)})
        named = dict(zip([o.name.split(":")[0] for o in self.session.get_outputs()], got))
        boxes, classes, scores = (named["detection_boxes"][0], named["detection_classes"][0],
                                  named["detection_scores"][0])
        n = int(named["num_detections"][0]) if "num_detections" in named else len(scores)
        out = []
        for i in range(n):
            score, cid = float(scores[i]), int(classes[i])
            if score < min_score or cid not in COCO:
                continue
            y0, x0, y1, x1 = (float(v) for v in boxes[i])
            out.append((COCO[cid], score, ((x0 + x1) / 2 * w, (y0 + y1) / 2 * h,
                                           (x1 - x0) * w, (y1 - y0) * h)))
        return out


def to_rgb(msg):
    """sensor_msgs/Image (rgb8 or bgr8) as an HxWx3 array, or None."""
    if msg.encoding not in ("rgb8", "bgr8") or not msg.height or not msg.width:
        return None
    row = np.frombuffer(bytes(msg.data), dtype=np.uint8).reshape(msg.height, msg.step)
    img = row[:, :msg.width * 3].reshape(msg.height, msg.width, 3)
    return img[:, :, ::-1] if msg.encoding == "bgr8" else img


class SeeWithOnnx(Node):
    def __init__(self):
        super().__init__("see_with_onnx")
        p = {name: self.declare_parameter(name, default).value for name, default in (
            ("model", ""), ("image_topic", "/camera/image_raw"),
            ("detections_topic", "/detections"), ("min_score", 0.4),
            ("every_seconds", 0.25), ("skip_labels", "person,dining table"))}
        self.p = p
        self.skip = {x.strip() for x in str(p["skip_labels"] or "").split(",") if x.strip()}
        self.detect = Detector(p["model"])
        self.pub = self.create_publisher(Detection2DArray, p["detections_topic"], 10)
        self.create_subscription(Image, p["image_topic"], self._on_image, qos_profile_sensor_data)
        self.last = None
        self.get_logger().info("seeing with %s, on %s" % (p["model"], p["image_topic"]))

    def _on_image(self, msg):
        t = self.get_clock().now().nanoseconds / 1e9
        if self.last is not None and t - self.last < float(self.p["every_seconds"]):
            return
        self.last = t
        rgb = to_rgb(msg)
        if rgb is None:
            return
        out = Detection2DArray()
        out.header = msg.header
        for name, score, (cx, cy, w, h) in self.detect(rgb, float(self.p["min_score"])):
            if name in self.skip:
                continue
            d = Detection2D()
            d.header = msg.header
            hyp = ObjectHypothesisWithPose()
            hyp.hypothesis.class_id = name
            hyp.hypothesis.score = score
            d.results.append(hyp)
            d.bbox.center.position.x, d.bbox.center.position.y = cx, cy
            d.bbox.size_x, d.bbox.size_y = w, h
            out.detections.append(d)
        self.pub.publish(out)


def main(args=None):
    rclpy.init(args=args)
    node = SeeWithOnnx()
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
