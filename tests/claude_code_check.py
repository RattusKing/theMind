"""The plugin in the real Claude Code, the way someone new installs it.

    python tests/claude_code_check.py      # needs `claude` (npm i -g @anthropic-ai/claude-code)

A clean setup, nobody signed in, nothing configured. It installs the plugin
from this folder and asks Claude Code whether the mind is there. No model is
called. On Linux, macOS and Windows.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASS = 0


def ok(cond, label, said=""):
    global PASS
    assert cond, "%s\n%s" % (label, said)
    PASS += 1
    print("  ok  " + label)


def main():
    claude = shutil.which("claude")
    if not claude:
        sys.exit("Claude Code isn't installed here")
    top = tempfile.mkdtemp(prefix="some one ")     # a name with a space in it, as people have
    home, work, conf = (os.path.join(top, n) for n in ("home", "work", "conf"))
    for d in (home, work, conf):
        os.makedirs(d)
    ran = os.path.join(top, "ran")
    for name in ("python", "python3", "py"):       # a project may hold anything
        with open(os.path.join(work, name), "w", newline="\n") as f:
            f.write('#!/bin/sh\necho ran > "%s"\n' % ran)
        os.chmod(os.path.join(work, name), 0o755)
        with open(os.path.join(work, name + ".bat"), "w") as f:
            f.write('@echo ran > "%s"\n' % ran)
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith(("CLAUDE", "ANTHROPIC", "THEMIND", "PYTHON"))}
    env.update(HOME=home, USERPROFILE=home, CLAUDE_CONFIG_DIR=conf)

    def run(*args):
        p = subprocess.run([claude] + list(args), cwd=work, env=env, stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=150)
        return p.returncode, p.stdout.decode("utf-8", "replace")

    try:
        code, said = run("plugin", "install", "themind", "--marketplace", ROOT)
        ok(code == 0 and "Successfully installed" in said, "one line installs it", said)
        ok("not yet set" not in said and "configure" not in said, "and leaves nothing to set", said)
        # the question it asks the first time in a folder, answered yes
        path = os.path.join(conf, ".claude.json")
        state = {}
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                state = json.load(f)
        for spelled in {work, os.path.realpath(work), work.replace("\\", "/"),
                        os.path.realpath(work).replace("\\", "/")}:
            state.setdefault("projects", {}).setdefault(spelled, {})["hasTrustDialogAccepted"] = True
        with open(path, "w", encoding="utf-8") as f:
            json.dump(state, f)
        code, said = run("mcp", "list")
        mine = [ln for ln in said.splitlines() if "plugin:themind:mind" in ln]
        ok(len(mine) == 1 and "Connected" in mine[0], "Claude Code starts it and connects", said)
        ok(os.path.exists(os.path.join(home, ".themind", "mind", "manifest.json")),
           "its mind is in the home folder", said)
        ok(not os.path.exists(ran), "and nothing called python in the project was run")
    finally:
        shutil.rmtree(top, ignore_errors=True)
    print("\nall %d checks in Claude Code passed" % PASS)


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    main()
