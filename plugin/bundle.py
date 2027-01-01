"""The one-file bundle, and the page the MCP Registry keeps about it.

    python3 plugin/bundle.py dist

writes dist/themind.mcpb, which apps that take MCP bundles install with a
click, and dist/server.json, which tells the registry where the bundle of this
version is and what it must hash to. `.github/workflows/publish.yml` does both
when a release is published. The same code always makes the same file.
"""
import hashlib
import json
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = "https://github.com/RattusKing/theMind"
NAME = "io.github.RattusKing/themind"      # the registry checks the case of the account's name
ABOUT = "A mind for robots and AI companions: memory, opinions and growth, in one folder you own."

PYPROJECT = """[project]
name = "themind-bundle"
version = "%s"
requires-python = ">=3.9"
dependencies = []

[tool.uv]
package = false
"""


def _read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def version():
    return re.search(r'^__version__ = "([^"]+)"', _read("themind", "__init__.py"), re.M).group(1)


def manifest():
    return {
        "manifest_version": "0.4",
        "name": "themind",
        "display_name": "theMind",
        "version": version(),
        "description": ABOUT,
        "author": {"name": "RattusKing", "url": "https://github.com/RattusKing"},
        "repository": {"type": "git", "url": REPO},
        "homepage": REPO,
        "documentation": REPO + "/blob/main/GETTING_STARTED.md",
        "icon": "icon.png",
        "license": "Apache-2.0",
        "keywords": ["memory", "ai-companion", "robotics"],
        "server": {
            "type": "uv",
            "entry_point": "plugin/server.py",
            "mcp_config": {
                "command": "uv",
                "args": ["run", "--directory", "${__dirname}", "plugin/server.py"],
                "env": {"THEMIND_MIND": "${user_config.mind_folder}"},
            },
        },
        "user_config": {"mind_folder": {
            "type": "string", "title": "Where its mind lives", "default": "~/.themind/mind",
            "description": "The folder that holds everything it remembers. It stays there if you "
                           "remove theMind from this app."}},
        "compatibility": {"platforms": ["darwin", "linux", "win32"],
                          "runtimes": {"python": ">=3.9"}},
    }


def files():
    """(name in the bundle, its bytes), in a fixed order."""
    out = [("manifest.json", json.dumps(manifest(), indent=2).encode()),
           ("pyproject.toml", (PYPROJECT % version()).encode())]
    keep = [("icon.png", ("plugin", "icon.png")), ("LICENSE", ("LICENSE",)),
            ("plugin/server.py", ("plugin", "server.py"))]
    for folder, dirs, names in os.walk(os.path.join(ROOT, "themind")):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for n in names:
            if n.endswith((".py", ".json", ".txt", ".md", ".typed")):
                rel = os.path.relpath(os.path.join(folder, n), ROOT)
                keep.append((rel.replace(os.sep, "/"), tuple(rel.split(os.sep))))
    for name, parts in sorted(keep):
        with open(os.path.join(ROOT, *parts), "rb") as f:
            out.append((name, f.read()))
    return out


def bundle(path):
    with zipfile.ZipFile(path, "w") as z:
        for name, data in files():
            info = zipfile.ZipInfo(name, (2020, 1, 1, 0, 0, 0))
            # stored, not squeezed: what squeezing gives differs from one zlib to the next
            info.create_system, info.compress_type = 3, zipfile.ZIP_STORED
            info.external_attr = 0o644 << 16
            z.writestr(info, data)
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def listing(sha, tag):
    return {
        "$schema": "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json",
        "name": NAME,
        "title": "theMind",
        "description": ABOUT,
        "version": version(),
        "websiteUrl": REPO,
        "repository": {"url": REPO, "source": "github"},
        "icons": [{"src": "https://raw.githubusercontent.com/RattusKing/theMind/main/plugin/icon.png",
                   "mimeType": "image/png", "sizes": ["512x512"]}],
        "packages": [{
            "registryType": "mcpb",
            "identifier": "%s/releases/download/%s/themind.mcpb" % (REPO, tag),
            "fileSha256": sha,
            "transport": {"type": "stdio"},
            "environmentVariables": [{
                "name": "THEMIND_MIND", "format": "filepath", "default": "~/.themind/mind",
                "description": "The folder that holds everything it remembers"}],
        }],
    }


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    out, tag = (args + ["dist"])[0], (args + ["", ""])[1].strip() or "V" + version()
    if re.sub(r"[^\d.]", "", tag).strip(".") != version():       # V1.33.0, 1.33.0 and V.1.33.0 are one version
        print("the release is %s but the code says %s" % (tag, version()), file=sys.stderr)
        return 1
    os.makedirs(out, exist_ok=True)
    sha = bundle(os.path.join(out, "themind.mcpb"))
    with open(os.path.join(out, "server.json"), "w", encoding="utf-8") as f:
        json.dump(listing(sha, tag), f, indent=2)
    print("themind.mcpb %s, %d KB, sha256 %s" % (
        version(), os.path.getsize(os.path.join(out, "themind.mcpb")) // 1024, sha))
    return 0


if __name__ == "__main__":
    sys.exit(main())
