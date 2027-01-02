"""Who may come in by a door that has no key (v1.35.1).

On your own computer a mind is served without a token, for the programs there
to use. A web page isn't one of them. But the browser showing it is, and it
carries the page's requests from this same computer: so for a door with no key,
"it came from here" was never enough. Any page that happened to be open could
have asked the mind what it knew, or told it things.

With no token, a request is let in when nothing about it says it is a page's:

- **The address it was sent to** is this computer's. A page can have its own
  name point here (DNS rebinding), and then its browser takes the mind for part
  of that site; the name it asked for gives it away.
- **Where it says it is from** (`Origin`, which a page can't leave out or make
  up) is a page served from this computer, or an app's own window.
- **With no `Origin`**, the browser doesn't call it `cross-site`.

Apps, scripts and agents send none of these, and notice nothing. With a token
the token decides, and none of this applies. Pure stdlib (rule 1).
"""
import ipaddress
from urllib.parse import urlsplit

REFUSED = ("This mind has no token, so it only answers programs on its own computer, and this looks like a web "
           "page or another address. To let it in, start the server with --token and use that.")


def _name(netloc):
    """The host in "host:port", bare and lower case; "" when it isn't one."""
    try:
        return (urlsplit("//" + str(netloc).strip()).hostname or "").rstrip(".")
    except ValueError:
        return ""


def _address(name):
    try:
        return ipaddress.ip_address(name)
    except ValueError:
        return None


def is_here(name):
    """Whether this host is the computer itself: localhost, 127.x.x.x, ::1."""
    ip = _address(name)
    return ip.is_loopback if ip else name == "localhost" or name.endswith(".localhost")


def _sent_here(host):
    """Whether a `Host` can't be some website's name pointed at this computer:
    a number, a name with no dot in it ("localhost", a container's), or one
    under .internal, which no website can have ("host.docker.internal")."""
    name = _name(host)
    return bool(name) and (_address(name) is not None or "." not in name or name.endswith((".localhost", ".internal")))


def _from_here(origin, host):
    """Whether an `Origin` is a page this computer serves, or an app's window."""
    try:
        parts = urlsplit(origin.strip())
    except ValueError:
        return False
    if parts.scheme in ("http", "https"):
        return is_here(_name(parts.netloc)) or bool(host) and parts.netloc.lower() == host.strip().lower()
    # "null" is any page that hides where it is from; an extension is someone else's code in the browser
    return bool(parts.scheme and parts.netloc) and parts.scheme != "file" and not parts.scheme.endswith("-extension")


def open_to(headers, listening="127.0.0.1"):
    """Whether a request with these headers may come in with no token.
    `listening` is the address the server is on: one its owner opened to a
    network goes by whatever names it has there, so only pages are refused."""
    hosts, origins = headers.get_all("Host") or [], headers.get_all("Origin") or []
    if len(hosts) > 1 or len(origins) > 1:
        return False
    if hosts and is_here(listening) and not _sent_here(hosts[0]):
        return False
    if origins:
        return _from_here(origins[0], hosts[0] if hosts else "")
    return (headers.get("Sec-Fetch-Site") or "").strip().lower() != "cross-site"


def turn_away(handler):
    """Before telling a request no: nothing it sent is used, and the connection
    ends with the answer. Left open, a body nobody read would be taken for the
    next request, with any headers a page cared to write in it."""
    handler.close_connection = True
    try:
        handler.rfile.read(max(0, min(int(handler.headers.get("Content-Length") or 0), 65536)))
    except (ValueError, OSError):
        pass


def beside(host, token):
    """Where a second door opens beside one on `host`: there too if it has a
    token, and on this computer only if it hasn't."""
    return host if token or is_here(_name("[%s]" % host if ":" in host else host)) else "127.0.0.1"
