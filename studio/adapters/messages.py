"""The internal message model every adapter speaks (spec 8.1).

One request shape in, one stream of events out, regardless of the engine.
Every request carries the full conversation; no adapter keeps engine-side
memory and none sends a previous-response id (ENG-13).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterator, Optional


@dataclass
class Message:
    role: str  # system | user | assistant | tool
    content: str
    name: str = ""  # tool result id when role == "tool"

    def as_dict(self) -> dict:
        data = {"role": self.role, "content": self.content}
        if self.role == "tool" and self.name:
            data["name"] = self.name
        return data


@dataclass
class ChatRequest:
    model: str
    messages: list[Message]
    abilities: list[str] = field(default_factory=list)  # tool schemas, if native
    output_format: Optional[dict] = None  # json schema when the probe says it works
    max_tokens: int = 4096
    stream: bool = True
    settings: dict = field(default_factory=dict)  # engine-specific, adapter-owned

    def full_history(self) -> list[Message]:
        """The complete ordered conversation, always sent as-is (ENG-13)."""
        return list(self.messages)


@dataclass
class Chunk:
    kind: str  # word | reasoning | tool_call | usage | done | error
    text: str = ""
    data: Optional[dict] = None


class EngineAdapter:
    """The adapter contract (spec 8.1): probe, list_models, chat, cancel."""

    name = "engine"

    def probe(self) -> dict:
        raise NotImplementedError

    def list_models(self) -> list[str]:
        raise NotImplementedError

    def chat(self, request: ChatRequest) -> Iterator[Chunk]:
        raise NotImplementedError

    def cancel(self) -> None:
        raise NotImplementedError

    def count_tokens(self, text: str) -> int:
        """Engines without a counting call raise; callers fall back to estimates."""
        raise NotImplementedError
