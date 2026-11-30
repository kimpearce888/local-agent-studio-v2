"""Health polling for a started engine (spec 6.1, ENG-1).

Lives in the adapters layer because it speaks HTTP, like everything else
that talks to an engine. The app polls until the engine answers, then
hands over to the normal capability probe.
"""

from __future__ import annotations

import json
import socket
import time
import urllib.error
import urllib.request


def free_port() -> int:
    """Pick an unused loopback port and give it back to the system.

    Lives here so the socket rule stays simple: only the adapters layer
    touches sockets, and the engine starter needs one ephemeral port.
    """
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def is_healthy(base_url: str, timeout: float = 2.0) -> bool:
    """One health request: /health answering with status ok."""
    req = urllib.request.Request(base_url.rstrip("/") + "/health")
    req.timeout = timeout
    try:
        with urllib.request.urlopen(req) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            return body.get("status") == "ok"
    except (urllib.error.URLError, OSError, json.JSONDecodeError, ValueError):
        return False


def wait_until_healthy(
    base_url: str,
    timeout: float,
    poll_interval: float = 0.2,
    clock=time.monotonic,
    sleeper=time.sleep,
) -> bool:
    """Poll until the engine is healthy or the budget runs out.

    Loading a large model takes a while (spec 6.1 says so on the welcome
    screen); the caller picks the budget - 300 s is the default start.
    """
    deadline = clock() + timeout
    while clock() < deadline:
        if is_healthy(base_url):
            return True
        sleeper(poll_interval)
    return False
