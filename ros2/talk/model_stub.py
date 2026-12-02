"""A stand-in model for ros2/talk_check.sh: an OpenAI-compatible endpoint that
answers the way a chatty model does (markdown, emoji, stage directions), and
writes down every request so the check can see what it was asked.

    python3 ros2/talk/model_stub.py <port file> <requests.jsonl>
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
        system = body["messages"][0]["content"] if body.get("messages") else ""
        if "WRITING FIRST" in system:
            text = "*waves* Hey Sam! How did the first day at the bakery go? 😊"
        else:
            text = "**Good luck** with it, Sam. You'll be great! 🎉"
        data = json.dumps({"choices": [{"message": {"role": "assistant", "content": text}}]})
        out = data.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)


server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
with open(port_file, "w") as f:
    f.write(str(server.server_address[1]))
server.serve_forever()
