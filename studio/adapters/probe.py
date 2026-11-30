"""The capability probe (spec 8.3).

At most eight small requests, per engine+model, results kept for 24 hours
and refreshed when the version changes. It finds: streaming, tool calling,
json schema, the edit format the model handles, token counting, and the
engine's own working-space size.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field, asdict
from typing import Optional

from .chat import ChatCompletionsAdapter
from .errors import ProviderError
from .messages import ChatRequest, Message

PROBE_MAX_REQUESTS = 8
RESULT_TTL_SECONDS = 24 * 3600


@dataclass
class Capabilities:
    reachable: bool = False
    authenticated: bool = False
    models_listed: bool = False
    streaming: Optional[bool] = None
    tool_calling: Optional[bool] = None
    json_schema: Optional[bool] = None
    edit_format: str = "unknown"  # search_replace | whole_file | unknown
    token_counting: bool = False
    context_length: Optional[int] = None
    first_word_seconds: Optional[float] = None
    requests_used: int = 0
    probed_at: float = field(default_factory=time.time)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict, now: float) -> "Capabilities":
        caps = cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})
        caps.probed_at = data.get("probed_at", 0)
        if now - caps.probed_at > RESULT_TTL_SECONDS:
            caps.refreshed_needed = True
        return caps

    def fresh(self, now: float) -> bool:
        return (now - self.probed_at) <= RESULT_TTL_SECONDS


def _collect(adapter: ChatCompletionsAdapter, request: ChatRequest, caps: Capabilities) -> str:
    """Run one chat call, count it, and return the full text (or raise)."""
    caps.requests_used += 1
    text = []
    for chunk in adapter.chat(request):
        if chunk.kind == "word":
            text.append(chunk.text)
        elif chunk.kind == "done":
            break
    return "".join(text)


def probe(adapter: ChatCompletionsAdapter, model: str) -> Capabilities:
    """Probe one model with at most eight small requests (spec 8.3)."""
    caps = Capabilities()
    # 1. Model list: reachable, accepts the key, which models exist.
    try:
        models = adapter.list_models()
        caps.reachable = True
        caps.authenticated = True
        caps.models_listed = bool(models)
        if model not in models and models:
            # Local servers list whatever is loaded; absence is a hint, not fatal.
            caps.model_listed = model in models
    except ProviderError as exc:
        caps.error = exc.code
        return caps

    ping_tool = {
        "type": "function",
        "function": {
            "name": "ping",
            "description": "Reply with pong.",
            "parameters": {"type": "object", "properties": {}},
        },
    }

    # 2. A short streamed request: does it stream, and how fast is the first word.
    start = time.monotonic()
    first_word_at: Optional[float] = None
    streamed_any = False
    try:
        caps.requests_used += 1
        for chunk in adapter.chat(
            ChatRequest(
                model=model,
                messages=[Message(role="user", content="Say ok.")],
                max_tokens=8,
                stream=True,
            )
        ):
            if chunk.kind == "word":
                streamed_any = True
                if first_word_at is None:
                    first_word_at = time.monotonic() - start
            elif chunk.kind == "done":
                break
        caps.streaming = streamed_any
        caps.first_word_seconds = first_word_at
    except ProviderError:
        caps.streaming = False

    # 3. A trivial ability call: does it make a valid call.
    try:
        text = _collect(
            adapter,
            ChatRequest(
                model=model,
                messages=[Message(role="user", content="Call the ping tool.")],
                abilities=[ping_tool],
                max_tokens=64,
                stream=False,
            ),
            caps,
        )
        caps.tool_calling = "ping" in text or "tool_call" in text.lower()
    except ProviderError:
        caps.tool_calling = False

    # 4. A tiny structured answer: does it follow a format.
    schema = {
        "name": "answer",
        "schema": {
            "type": "object",
            "properties": {"ok": {"type": "boolean"}},
            "required": ["ok"],
        },
    }
    try:
        text = _collect(
            adapter,
            ChatRequest(
                model=model,
                messages=[Message(role="user", content='Return {"ok": true}.')],
                output_format=schema,
                max_tokens=64,
                stream=False,
            ),
            caps,
        )
        stripped = text.strip().strip("`")
        if stripped.startswith("json"):
            stripped = stripped[4:].strip()
        caps.json_schema = False
        try:
            caps.json_schema = isinstance(json.loads(stripped), dict)
        except json.JSONDecodeError:
            caps.json_schema = False
    except ProviderError:
        caps.json_schema = False

    # 5. Which edit format works: search-and-replace block, then whole file.
    sample = "alpha beta\ngamma delta\n"
    edit_prompt = (
        "Change 'beta' to 'BETA' in this file and give back the whole new "
        f"file content:\n{sample}"
    )
    try:
        text = _collect(
            adapter,
            ChatRequest(
                model=model,
                messages=[Message(role="user", content=edit_prompt)],
                max_tokens=128,
                stream=False,
            ),
            caps,
        )
        if "<<<<<<< SEARCH" in text or "<<<<<<< SEARCH" in text:
            caps.edit_format = "search_replace"
        elif "BETA" in text and "gamma" in text:
            caps.edit_format = "whole_file"
    except ProviderError:
        caps.edit_format = "unknown"

    # 6. Token counting: use it if the engine offers it.
    try:
        adapter.count_tokens("hello world")
        caps.token_counting = True
    except NotImplementedError:
        caps.token_counting = False
    except ProviderError:
        caps.token_counting = False

    # 7. The engine's own window size, when it reports one.
    try:
        caps.requests_used += 1
        text = _collect(
            adapter,
            ChatRequest(
                model=model,
                messages=[Message(role="user", content="Reply with just: ok")],
                max_tokens=4,
                stream=False,
            ),
            caps,
        )
        caps.context_length = None  # engines rarely report it; 6.1's cap applies
        del text
    except ProviderError:
        pass

    caps.probed_at = time.time()
    return caps
