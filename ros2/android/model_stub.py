"""A stand-in model for ros2/android_check.sh: OpenAI-compatible, streaming
when asked to, and writing down every request.

    python3 ros2/android/model_stub.py <port file> <requests.jsonl>
"""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

port_file, log_path = sys.argv[1], sys.argv[2]
LONG = ("Well, it started in the kitchen. Then I watched the kettle for a while. After that "
        "I kept thinking about the garden. It was a quiet sort of morning, honestly.")


def answer(body):
    msgs = body.get("messages") or []
    system, last = (msgs[0]["content"] if msgs else ""), (msgs[-1]["content"] if msgs else "")
    if "HAS SEEMED" in system and "FOR A LITTLE WHILE" in system:
        return "Hey Sam, you doing okay?"
    if "You are Pip" not in system:
        return "NONE"
    if "tell me about your day" in last.lower():
        return LONG
    return "Okay, Sam."


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(body, ensure_ascii=False) + "\n")
        text = answer(body)
        if body.get("stream"):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            for i in range(0, len(text), 9):
                chunk = {"choices": [{"delta": {"content": text[i:i + 9]}}]}
                self.wfile.write(("data: %s\n\n" % json.dumps(chunk)).encode("utf-8"))
                self.wfile.flush()
            self.wfile.write(b"data: [DONE]\n\n")
            return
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
