"""The plugin and the bundle as an app starts them: a process of their own.

    python tests/plugin_check.py

Runs on Linux, macOS and Windows (nothing but the standard library), so what
an app on someone's own computer will do is seen here first.
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("bundle", os.path.join(ROOT, "plugin", "bundle.py"))
bundle = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bundle)

START = os.path.join(ROOT, "plugin", "themind.cmd" if os.name == "nt" else "themind")
PASS = 0


def ok(cond, label):
    global PASS
    assert cond, label
    PASS += 1
    print("  ok  " + label)


class App:
    """What an app does: start the server, speak JSON lines, close its end."""

    def __init__(self, home, cwd, server=None, app=True, **env):
        self.n = 0
        full = dict(os.environ, HOME=home, USERPROFILE=home, PYTHONIOENCODING="", **env)
        full.pop("PYTHONPATH", None)
        full.pop("PYTHONUTF8", None)
        self.p = subprocess.Popen(
            ([sys.executable, server] if server else [START]) + ["--app"] * app,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=full, cwd=cwd)

    def ask(self, method, **params):
        self.n += 1
        # real UTF-8 bytes, not \\u escapes: that is how apps send it
        self.p.stdin.write((json.dumps({"jsonrpc": "2.0", "id": self.n, "method": method,
                                        "params": params}, ensure_ascii=False) + "\n").encode("utf-8"))
        self.p.stdin.flush()
        line = self.p.stdout.readline()
        assert line, self.p.stderr.read().decode("utf-8", "replace")[-800:]
        return json.loads(line.decode("utf-8"))["result"]

    def call(self, tool, **args):
        return self.ask("tools/call", name=tool, arguments=args)["content"][0]["text"]

    def told(self, words):
        """A message came in: what the app is given to add to it."""
        out = json.loads(self.call("app_message", prompt=words))
        return out.get("hookSpecificOutput", {}).get("additionalContext", "")

    def close(self):
        self.p.stdin.close()
        code = self.p.wait(30)
        self.p.stdout.close()
        self.p.stderr.close()
        return code


def main():
    top = tempfile.mkdtemp()
    home, work = os.path.join(top, "home"), os.path.join(top, "work")
    os.makedirs(home)
    # the folder someone is working in may hold anything, by these names too
    os.makedirs(os.path.join(work, "themind"))
    for name in ("json.py", "themind/__init__.py", "themind/mcp.py"):
        with open(os.path.join(work, name), "w") as f:
            f.write("raise SystemExit('ran code from the folder being worked in')\n")
    try:
        # ── one conversation, then another ──────────────────────────────────
        a = App(home, work)
        a.ask("initialize", protocolVersion="2025-06-18")
        names = [t["name"] for t in a.ask("tools/list")["tools"]]
        ok("keep" in names and "remember" in names and not any(n.startswith("app_") for n in names),
           "it starts from any folder, runs none of that folder's code, and offers its tools")
        ok("[KEEPING IT]" in a.told("Hi! My sister Zoë moved to Málaga 🌞"), "a message brings its mind along")
        ok(a.call("keep", lines="FACT: They have a sister, Zoë, who moved to Málaga | QUOTE: My sister Zoë "
                  "moved to Málaga 🌞 | ENTITIES: Zoë, Málaga | KIND: relationship") == "1 kept.",
           "and what lasts is kept, accents and all")
        a.call("app_reply", reply="How lovely!")
        ok(a.close() == 0, "it ends when the app does")
        mind = os.path.join(home, ".themind", "mind")
        ok(os.path.exists(os.path.join(mind, "manifest.json")), "the mind is in its own folder, outside the app")
        b = App(home, work, THEMIND_MIND="${user_config.mind_folder}")
        b.ask("initialize", protocolVersion="2025-06-18")
        ok("Zoë" in b.told("morning"), "a new conversation starts out knowing it, from the same folder")
        b.close()

        # ── several windows on one mind ─────────────────────────────────────
        shared, each, trouble = os.path.join(top, "shared"), 15, []

        def window(who):
            try:
                w = App(home, work, THEMIND_MIND=shared)
                w.ask("initialize", protocolVersion="2025-06-18")
                for i in range(each):
                    said = "My %s number %d is painted blue." % (who, i)
                    w.told(said)
                    w.call("keep", lines="FACT: Their %s number %d is blue | QUOTE: %s | ENTITIES: %s%d | "
                           "KIND: profile" % (who, i, said, who, i))
                    w.call("app_reply", reply="Lovely.")
                w.close()
            except Exception as e:      # noqa: BLE001 (shown below)
                trouble.append(repr(e))

        threads = [threading.Thread(target=window, args=(w,)) for w in ("kettle", "bicycle", "lantern")]
        [t.start() for t in threads]
        [t.join() for t in threads]
        with open(os.path.join(shared, "manifest.json"), encoding="utf-8") as f:
            counted = json.load(f)["state"]["exchanges"]
        held = ""
        for where in ("stores", "archive"):
            p = os.path.join(shared, where, "facts.jsonl")
            if os.path.exists(p):
                with open(p, encoding="utf-8") as f:
                    held += f.read()
        ok(not trouble and counted == 3 * each, "three windows on one mind: every exchange counts (%s, %s)"
           % (counted, trouble))
        ok(all("%s number %d is blue" % (w, i) in held for w in ("kettle", "bicycle", "lantern")
               for i in range(each)), "and nothing any of them learned is lost")

        # ── the bundle, unpacked the way an app unpacks it ──────────────────
        one, two = os.path.join(top, "one.mcpb"), os.path.join(top, "two.mcpb")
        ok(bundle.bundle(one) == bundle.bundle(two), "the same code makes the same bundle")
        out = os.path.join(top, "unpacked")
        with zipfile.ZipFile(one) as z:
            z.extractall(out)
        c = App(home, work, server=os.path.join(out, "plugin", "server.py"), app=False)
        hello = c.ask("initialize", protocolVersion="2025-06-18")
        ok(hello["serverInfo"]["version"] == bundle.version(), "the bundle runs on its own, as this version")
        ok("Zoë" in c.call("remember", query="sister"), "and finds the same mind")
        c.close()
    finally:
        shutil.rmtree(top, ignore_errors=True)
    print("\nall %d plugin checks passed" % PASS)


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    main()
