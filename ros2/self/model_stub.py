"""A stand-in model for ros2/self_check.sh: OpenAI-compatible, writing down
every request. It thinks a question through a step at a time, as asked.

    python3 ros2/self/model_stub.py <port file> <requests.jsonl>
"""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

port_file, log_path = sys.argv[1], sys.argv[2]
STEPS = [("SUPPOSE:", "SUPPOSE: I'd put it by the hedge."),
         ("IMAGINE:", "IMAGINE: I picture the birds coming to it."),
         ("DOUBT:", "DOUBT: I don't know which birds there are. | LOOK FOR: robin wren"),
         ("ANSWER:", "ANSWER: I'd put it by the hedge, where the birds I've heard are. | SURE: fairly")]
LONG = ("Oh, the garden. There is the bird bath, and the hedge behind it, and in the morning you "
        "can hear a robin, or a wren, or a crow, and then the light comes over the wall and it "
        "all goes quiet for a while.")


def reply(messages):
    system = messages[0]["content"] if messages else ""
    last = messages[-1]["content"] if messages else ""
    if "thinking one question through" in system:
        ask = last.rsplit("STEP:", 1)[-1]
        return next((said for cue, said in STEPS if cue in ask), "NONE")
    if "You are Pip" not in system:
        return "NONE"
    if "tell me about the garden" in last:
        return LONG
    return "I did. I'd put it by the hedge, where the birds are." if "did you think" in last \
        else "Okay."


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
