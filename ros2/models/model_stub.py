"""A stand-in dialogue model for ros2/models_check.sh: OpenAI-compatible,
writing down every request. The perception is real here; the talking is
not the point, so the robot's lines are fixed.

    python3 ros2/models/model_stub.py <port file> <requests.jsonl>
"""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

port_file, log_path = sys.argv[1], sys.argv[2]


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(body, ensure_ascii=False) + "\n")
        msgs = body.get("messages") or []
        system, last = (msgs[0]["content"] if msgs else ""), (msgs[-1]["content"] if msgs else "")
        if "IT'S TIME FOR SOMETHING THEY ASKED YOU TO REMIND THEM OF" in system:
            text = "Sam, it's time to stretch."
        elif "You are Pip" in system and "laptop" in last.lower():
            text = "It's on the desk in the study, Sam."
        elif "You are Pip" in system:
            text = "Got it."
        else:
            text = "NONE"
        out = json.dumps({"choices": [{"message": {"role": "assistant", "content": text}}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)


server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
with open(port_file, "w") as f:
    f.write(str(server.server_address[1]))
server.serve_forever()
