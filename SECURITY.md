# Security

A mind holds what someone told it, so a way in matters. If you find one, please
tell me privately first: open
[a private report](https://github.com/RattusKing/theMind/security/advisories/new).
Only you and I can see it. Please don't put it in a public issue.

Say which version, how you start theMind, and what someone could read or change.
Invented data is enough to show it; please never use a real person's mind.

Fixes go into the newest version only, and the release notes say what was fixed.

## What keeps a mind private

- **On your own computer, with no token,** it answers the programs there, and
  turns away web pages open in a browser on it (since v1.35.1).
- **Anywhere else, use a token:** `--token some-secret`. A tunnel, a server or
  another device on your network needs one. The link with the secret in it is the
  key to the mind, so share it with nobody.
- **The chat proxy has no token of its own.** With `--host 0.0.0.0`, anyone on
  that network can talk to the mind through it.
- **The folder is the mind.** It isn't encrypted: whoever can read your files can
  read it.
