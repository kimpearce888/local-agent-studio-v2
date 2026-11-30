"""Connections to other local AI apps (spec S18, ENG-10/14, SAF-12).

A connection remembers the app, its address on this computer, and the NAME
of the environment variable that holds the access key - never the key
itself (ENG-14). Addresses are loopback only: a connection is for an app
on this computer, and anything else is refused. Keys are resolved from
the environment at use time, and a missing key asks in plain words.
"""

from __future__ import annotations

import json
import os
import stat
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

from .adapters.detect import list_models
from .adapters.errors import ProviderError
from .words import message as plain_message

KNOWN_APPS = (
    # (name, default base_url, needs_key)
    ("LM Studio", "http://localhost:1234", True),
    ("Unsloth Studio", "http://localhost:8000", True),
    ("Ollama", "http://localhost:11434", False),
    ("llama.cpp server", "http://localhost:8080", False),
    ("vLLM", "http://localhost:8001", False),
)


def is_local_address(base_url: str) -> bool:
    """Only this computer: loopback names and addresses."""
    host = urlparse(base_url).hostname or ""
    return host in ("localhost", "127.0.0.1", "::1", "0.0.0.0")


def check_address(base_url: str) -> dict | None:
    """Refuse anything that is not this computer, with the spec's message."""
    if not base_url.startswith(("http://", "https://")):
        return plain_message(
            "That address doesn't look right.",
            "A connection needs the app's address on this computer.",
            "Use the app's usual address, like http://localhost:1234.",
            "CONN-ADDRESS",
        )
    if not is_local_address(base_url):
        return plain_message(
            "Connections are for apps on this computer.",
            "The address points somewhere else.",
            "Use the app's address on this computer, like http://localhost:1234.",
            "CONN-NOT-LOCAL",
        )
    return None


@dataclass
class Connection:
    name: str
    base_url: str
    key_var: str = ""  # the NAME of the environment variable; never the key
    needs_key: bool = False
    models: list = field(default_factory=list)
    verified: bool = False

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "base_url": self.base_url,
            "key_var": self.key_var,
            "needs_key": self.needs_key,
            "models": self.models,
            "verified": self.verified,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Connection":
        return cls(
            name=data["name"],
            base_url=data["base_url"],
            key_var=data.get("key_var", ""),
            needs_key=data.get("needs_key", False),
            models=data.get("models", []),
            verified=data.get("verified", False),
        )


class ConnectionError(Exception):
    """A refused or failed connection, carrying the plain message."""

    def __init__(self, message: dict):
        self.message = message
        super().__init__(message.get("details", {}).get("code", "CONN"))


class ConnectionStore:
    """Saved connections in the config folder, file mode 0600."""

    def __init__(self, config_dir: Path):
        self.config_dir = Path(config_dir)
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.path = self.config_dir / "connections.json"

    def load(self) -> list:
        if not self.path.exists():
            return []
        return [Connection.from_dict(d) for d in json.loads(self.path.read_text())]

    def save(self, connections: list) -> None:
        data = [c.to_dict() for c in connections]
        self.path.write_text(json.dumps(data, indent=2, sort_keys=True))
        os.chmod(self.path, stat.S_IRUSR | stat.S_IWUSR)  # 0600

    def add(self, connection: Connection) -> None:
        connections = [c for c in self.load() if c.name != connection.name]
        connections.append(connection)
        self.save(connections)

    def remove(self, name: str) -> None:
        self.save([c for c in self.load() if c.name != name])

    def get(self, name: str) -> Connection | None:
        return next((c for c in self.load() if c.name == name), None)


def verify(connection: Connection, environ=os.environ, timeout: float = 3.0) -> Connection:
    """Check the app is there and the key works; fill the model list."""
    problem = check_address(connection.base_url)
    if problem:
        raise ConnectionError(problem)
    key = ""
    if connection.key_var:
        key = environ.get(connection.key_var, "")
        if not key:
            raise ConnectionError(
                plain_message(
                    f"The access key for {connection.name} isn't set.",
                    f"The environment variable {connection.key_var} is empty.",
                    f"Set {connection.key_var} before starting the app, or connect without a key.",
                    "KEY-MISSING",
                )
            )
    try:
        models = list_models(connection.base_url, api_key=key, timeout=timeout)
    except ProviderError as exc:
        raise ConnectionError(exc.message(app=connection.name)) from exc
    connection.models = models
    connection.verified = bool(models)
    return connection


def connect(
    name: str,
    base_url: str,
    key_var: str = "",
    environ=os.environ,
    timeout: float = 3.0,
) -> Connection:
    """The S18 connect flow: address check, key by name, verify, remember."""
    problem = check_address(base_url)
    if problem:
        raise ConnectionError(problem)
    connection = Connection(
        name=name,
        base_url=base_url.rstrip("/"),
        key_var=key_var,
        needs_key=bool(key_var),
    )
    verify(connection, environ=environ, timeout=timeout)
    return connection
