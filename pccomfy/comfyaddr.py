"""The ComfyUI address (no Tk here): check what the user typed and ask the server whether it is ComfyUI (Other settings, user 3.11.).

``check_format`` turns the text into a clean address or says what is wrong; ``probe`` asks ``/system_stats``. Plain ``http`` is
allowed (ComfyUI has no https of its own; a VM or another PC in the home network reaches it that way) but a server that is not
this computer gets a warning. Addresses with a user name, a password or a path are refused.
"""

from __future__ import annotations

import http.client
import json
import urllib.parse

from .comfy import real_comfy_blocked

DEFAULT_URL = "http://127.0.0.1:8188"
LOCAL_HOSTS = ("127.0.0.1", "localhost", "::1")
UNENCRYPTED = "unencrypted connection: pictures and prompts cross the network as plain data"
REMOTE_NOTE = (
    "Model downloads and file detection need ComfyUI on this computer. With another computer the download buttons "
    "ask for the models folder (for example a shared one)."
)


CONNECT_LOCAL_S = (
    0.6  # how long a connection to this computer may take to be made (it is made at once when something listens)
)


def is_local(url: str) -> bool:
    return (urllib.parse.urlsplit(url).hostname or "") in LOCAL_HOSTS


def check_format(text: str) -> tuple[str | None, str, str]:
    """(address, error, warning): the cleaned address, or None with the reason; a warning for plain http to another computer."""
    raw = (text or "").strip()
    if not raw:
        return None, "Type an address, e.g. http://127.0.0.1:8188", ""
    if "://" not in raw:
        raw = "http://" + raw
    try:
        parts = urllib.parse.urlsplit(raw)
        port = parts.port
    except ValueError:
        return None, "Invalid address", ""
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return None, "Invalid address: use http://host:port", ""
    if parts.username or parts.password or "@" in parts.netloc:
        return None, "No user name or password in the address", ""
    if parts.path not in ("", "/") or parts.query or parts.fragment:
        return None, "Only host and port, no path", ""
    host = f"[{parts.hostname}]" if ":" in parts.hostname else parts.hostname
    url = f"{parts.scheme}://{host}" + (f":{port}" if port else "")
    warn = UNENCRYPTED if parts.scheme == "http" and not is_local(url) else ""
    return url, "", warn


def probe(url: str, timeout: float = 3.0) -> tuple[bool, str]:
    """Asks the server: (True, "ComfyUI 0.42.0") when it answers like ComfyUI, else (False, the reason)."""
    return probe_ex(url, timeout)[:2]


def probe_ex(url: str, timeout: float = 3.0, path: str = "/system_stats") -> tuple[bool, str, bool]:
    """Like probe, plus a third value: True when no connection could be made at all (nothing listens on the port: ComfyUI was
    closed), as opposed to a connection that was made but did not answer in time or badly (ComfyUI busy loading a model: the
    system still accepts the connection). On Windows a closed local port is not refused at once but after about 2 s of SYN
    retries, so on this computer the connect gets only CONNECT_LOCAL_S; no connection by then counts as "nothing listens".
    `path` "/queue" (the dot's watcher, user 12.12.) asks without /system_stats' look at the graphics memory."""
    parts = urllib.parse.urlsplit(url)
    cls = http.client.HTTPSConnection if parts.scheme == "https" else http.client.HTTPConnection
    if real_comfy_blocked(parts.hostname or "", parts.port or (443 if parts.scheme == "https" else 80)):
        return False, "Blocked in tests (port 8188)", False
    conn = cls(
        parts.hostname,
        parts.port or (443 if parts.scheme == "https" else 80),
        timeout=min(timeout, CONNECT_LOCAL_S) if is_local(url) else timeout,
    )
    try:
        try:
            conn.connect()
        except OSError as e:
            return (
                False,
                "Not reachable" + (f" ({getattr(e, 'strerror', None) or type(e).__name__})" if str(e) else ""),
                True,
            )
        if conn.sock is not None:
            conn.sock.settimeout(timeout)  # the answer may take its time (a model loading)
        conn.request("GET", path)
        r = conn.getresponse()
        body = r.read(200000)
    except (OSError, http.client.HTTPException) as e:
        return (
            False,
            "Not reachable" + (f" ({getattr(e, 'strerror', None) or type(e).__name__})" if str(e) else ""),
            False,
        )
    finally:
        conn.close()
    if path == "/queue":
        try:
            info = json.loads(body)
        except ValueError:
            info = None
        if r.status == 200 and isinstance(info, dict) and "queue_running" in info:
            return True, "ComfyUI found", False
        return False, "Not ComfyUI (no answer to /queue)", False
    try:
        info = json.loads(body)
        system = info["system"] if r.status == 200 else None
    except (ValueError, KeyError, TypeError):
        system = None
    if not isinstance(system, dict):
        return False, "Not ComfyUI (no answer to /system_stats)", False
    ver = system.get("comfyui_version")
    return True, "ComfyUI found" + (f" ({ver})" if ver else ""), False


def listen_key(url: str) -> frozenset | None:
    """Who listens on the port of a ComfyUI on this computer, from the system's table (portowner.listen_key: no connection);
    None for another computer, or when the table cannot tell."""
    if not is_local(url):
        return None
    parts = urllib.parse.urlsplit(url)
    try:
        port = parts.port or (443 if parts.scheme == "https" else 80)
    except ValueError:
        return None
    from . import portowner

    return portowner.listen_key(port)
