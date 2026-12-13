"""A stand-in model for ros2/house_check.sh: OpenAI-compatible, writing
down every request.

    python3 ros2/house/model_stub.py <port file> <requests.jsonl>
"""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

port_file, log_path = sys.argv[1], sys.argv[2]
LINES = [("SOMETHING ABOUT THE HOUSE", "Sam, the stove's been on for over an hour."),
         ("A MESSAGE TO PASS ON", "Alice, Sam says he'll be late tonight."),
         ("SOMETHING YOU DON'T KNOW YET", "Can I ask you something?"),
         ("IS WORKING ON:", "How's the water going?")]


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(body, ensure_ascii=False) + "\n")
        msgs = body.get("messages") or []
        system = msgs[0]["content"] if msgs else ""
        text = next((said for cue, said in LINES if cue in system), None)
        if text is None:
            text = "Okay." if "You are Pip" in system else "NONE"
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
