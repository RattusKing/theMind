"""theMind, started by an app: Claude Code's plugin and the one-click bundle.

    python3 plugin/server.py            # speaks MCP on stdin and stdout

The same server as `python3 -m themind.mcp --stdio`, with two differences that
matter when an app starts it. It never looks for code in the folder the app
happens to be working in, and unless told otherwise the mind lives in
~/.themind/mind: outside the app, so removing the plugin doesn't erase anyone,
and the same mind is there in every app that uses it.
"""
import os
import sys

HOME = "~/.themind/mind"

if sys.version_info < (3, 9):
    sys.exit("theMind needs Python 3.9 or newer; this is %s." % sys.version.split()[0])
sys.path[0] = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True      # the app's copy of the plugin stays as it was installed

from themind.mcp import main        # noqa: E402

if __name__ == "__main__":
    folder = (os.environ.get("THEMIND_MIND") or "").strip()
    if not folder or "${" in folder:    # left empty, or an app that didn't fill it in
        folder = HOME
    sys.exit(main(["--stdio", "--mind", folder] + sys.argv[1:]))
