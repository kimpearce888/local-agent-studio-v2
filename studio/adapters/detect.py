"""Finding other local AI apps (spec 8.2, ENG-10).

The app looks on this computer only: LM Studio, Unsloth Studio, Ollama, a
llama.cpp server and vLLM at their usual addresses. Detection is a cheap
TCP connect plus a model-list attempt; nothing is sent anywhere else.
"""

from __future__ import annotations

import json
import socket
import urllib.error
import urllib.request
from dataclasses import dataclass

from .errors import ProviderError

PRESETS = (
    # (app, base_url, needs_key, note)
    ("LM Studio", "http://localhost:1234", True, "OpenAI-style calls; native routes for loading"),
    ("Unsloth Studio", "http://localhost:8000", True, "its own tools are switched off for every request"),
    ("Ollama", "http://localhost:11434", False, "OpenAI-style calls under /v1"),
    ("llama.cpp server", "http://localhost:8080", False, "an optional key"),
    ("vLLM", "http://localhost:8001", False, "an optional key"),
)


@dataclass
class DetectedApp:
    name: str
    base_url: str
    needs_key: bool
    note: str
    running: bool
    models: list = None

    def __post_init__(self):
        if self.models is None:
            self.models = []


def _port_open(base_url: str, timeout: float = 0.4) -> bool:
    host, _, port = base_url.split("//", 1)[1].partition(":")
    port = int(port or 80)
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _chat_base(base_url: str) -> str:
    # Ollama speaks OpenAI-style under /v1; other presets answer directly.
    if "11434" in base_url:
        return base_url.rstrip("/") + "/v1"
    return base_url.rstrip("/")


def list_models(base_url: str, api_key: str = "", timeout: float = 3.0) -> list:
    url = _chat_base(base_url) + "/models"
    req = urllib.request.Request(
        url, headers={"Authorization": f"Bearer {api_key}"} if api_key else {}
    )
    req.timeout = timeout
    try:
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        code = "AUTH" if exc.code in (401, 403) else "SERVER_ERROR"
        raise ProviderError(code, f"HTTP {exc.code}") from exc
    except (urllib.error.URLError, OSError) as exc:
        raise ProviderError("UNREACHABLE", str(exc)[:120]) from exc
    return [item.get("id") for item in data.get("data", []) if item.get("id")]


def detect(timeout: float = 0.4, presets=None) -> list:
    """Detect which known local AI apps are running right now.

    ``presets`` overrides the default table (tests inject their own
    endpoints); by default the usual addresses from spec 8.2 are probed.
    """
    found = []
    for name, base_url, needs_key, note in (presets or PRESETS):
        running = _port_open(base_url, timeout)
        models = []
        if running:
            try:
                models = list_models(base_url, timeout=timeout)
            except Exception:
                models = []  # running but not ready; the connect screen says so
        found.append(
            DetectedApp(
                name=name,
                base_url=base_url,
                needs_key=needs_key,
                note=note,
                running=running,
                models=models,
            )
        )
    return found
