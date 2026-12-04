"""Fetch what ros2/models_check.sh runs on, once, into a cache folder:
SSD MobileNet v1 (COCO) from the ONNX model zoo, and two photographs from
the COCO dataset to hang on the simulated walls. Each file is checked
against the hash it was first fetched with. Whisper downloads its own model
the first time the speech node starts.

    python3 ros2/models/fetch.py <cache folder>

Nothing here is part of theMind, and none of it is committed: the models and
photos stay where their owners publish them.
"""
import hashlib
import os
import sys
import urllib.request

FILES = {
    "ssd_mobilenet_v1_12.onnx": (
        "https://huggingface.co/onnxmodelzoo/ssd_mobilenet_v1_12/resolve/main/"
        "ssd_mobilenet_v1_12.onnx",
        "b8fba5e404077d4048d27fcd1667e85e27e192eb9bf51e696c46a3acd7d21058"),
    "study.jpg": ("http://images.cocodataset.org/val2017/000000001503.jpg",
                  "06c721f0a62bcb9fcb2d2d0cc0b9edd63092084a8773a18c4b5a7bd6fb4f095d"),
    "living_room.jpg": ("http://images.cocodataset.org/val2017/000000000139.jpg",
                        "ffe0f0cec3b2e27aab1967229cdf0a0d7751dcdd5800322f0b8ac0dffb3b8a8d"),
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main(folder):
    os.makedirs(folder, exist_ok=True)
    for name, (url, digest) in FILES.items():
        path = os.path.join(folder, name)
        if os.path.exists(path) and sha256(path) == digest:
            continue
        print("fetching %s" % name)
        for attempt in range(4):
            try:
                urllib.request.urlretrieve(url, path + ".part")
                break
            except Exception:
                if attempt == 3:
                    raise
        if sha256(path + ".part") != digest:
            os.remove(path + ".part")
            sys.exit("%s is not the file this check was written against" % name)
        os.replace(path + ".part", path)
    print("models and photos are in %s" % folder)


if __name__ == "__main__":
    main(sys.argv[1])
