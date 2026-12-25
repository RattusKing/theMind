"""A stand-in model for ros2/learning_check.sh: OpenAI-compatible. Asked what
the robot would like to do, it would always like to go to the garden.

    python3 ros2/learning/model_stub.py <port file> <requests.jsonl>
"""
import json
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

port_file, log_path = sys.argv[1], sys.argv[2]


def reply(messages):
    system = messages[0]["content"] if messages else ""
    last = messages[-1]["content"] if messages else ""
    if "notices what it would like to do with it next" in " ".join(system.split()):
        roots = re.findall(r"\[(x_\w+)\]|\b(x_[0-9a-f]{8})\b", last)
        if roots:
            return ("WANT: I'd like to go to the garden, to hear the robin. | KIND: go | "
                    "TARGET: garden | ROOTS: %s" % (roots[-1][0] or roots[-1][1]))
    return "NONE"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(body, ensure_ascii=False) + "\n")
        out = json.dumps({"choices": [{"message": {
            "role": "assistant", "content": reply(body.get("messages") or [])}}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)


server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
with open(port_file, "w") as f:
    f.write(str(server.server_address[1]))
server.serve_forever()
