"""Chat Completions adapter (spec 8.1).

Works with the built-in engine and every OpenAI-compatible local app:
LM Studio, Unsloth Studio, Ollama (under /v1), llama.cpp server, vLLM.
Always sends the full history, streams when possible, maps every failure
to a ProviderError code, and never persists or logs the access key.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Iterator, Optional

from .errors import ProviderError
from .messages import ChatRequest, Chunk, EngineAdapter, Message

DEFAULT_TIMEOUT = 300  # seconds; real buffered generations can be slow


def _http_post_json(url: str, payload: dict, api_key: str, timeout: int) -> urllib.request.Request:
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST"
    )
    req.timeout = timeout
    return req


def _map_http_error(exc: urllib.error.URLError, code_hint: str = "UNREACHABLE") -> ProviderError:
    status = getattr(exc, "code", None)
    reason = getattr(exc, "reason", exc)
    if status == 401 or status == 403:
        return ProviderError("AUTH", f"HTTP {status}")
    if status == 404:
        return ProviderError("MODEL_MISSING", f"HTTP {status}")
    if status == 429:
        return ProviderError("BUSY", f"HTTP {status}")
    if status is not None and 400 <= status < 500:
        return ProviderError("BAD_REQUEST", f"HTTP {status}")
    if status is not None and status >= 500:
        return ProviderError("SERVER_ERROR", f"HTTP {status}")
    if isinstance(reason, TimeoutError) or "timed out" in str(reason).lower():
        return ProviderError("TIMEOUT", str(reason)[:120])
    return ProviderError(code_hint, str(reason)[:120])


def _parse_sse_stream(resp, url_for_errors: str) -> Iterator[Chunk]:
    """Yield chunks from a text/event-stream body of Chat Completions chunks."""
    try:
        for raw in resp:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            payload = line[5:].strip()
            if payload == "[DONE]":
                yield Chunk(kind="done")
                return
            try:
                data = json.loads(payload)
            except json.JSONDecodeError:
                continue
            choices = data.get("choices") or []
            if choices:
                delta = choices[0].get("delta") or {}
                content = delta.get("content")
                if content:
                    yield Chunk(kind="word", text=content)
                tool_calls = delta.get("tool_calls")
                if tool_calls:
                    for call in tool_calls:
                        yield Chunk(kind="tool_call", data=call)
            if data.get("usage"):
                yield Chunk(kind="usage", data=data["usage"])
    except (urllib.error.URLError, OSError) as exc:
        raise _map_http_error(exc if isinstance(exc, urllib.error.URLError) else exc) from exc


class ChatCompletionsAdapter(EngineAdapter):
    """One engine, one base URL. Reusable for every compatible local app."""

    name = "chat-completions"

    def __init__(
        self,
        base_url: str,
        api_key: str = "",
        app_name: str = "the AI app",
        timeout: int = DEFAULT_TIMEOUT,
    ):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.app_name = app_name
        self.timeout = timeout
        self._cancelled = False

    # -- contract ---------------------------------------------------------

    def cancel(self) -> None:
        self._cancelled = True

    def list_models(self) -> list[str]:
        req = urllib.request.Request(
            f"{self.base_url}/models",
            headers={"Authorization": f"Bearer {self.api_key}"} if self.api_key else {},
        )
        req.timeout = self.timeout
        try:
            with urllib.request.urlopen(req) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise _map_http_error(exc) from exc
        except (urllib.error.URLError, OSError) as exc:
            raise _map_http_error(exc) from exc
        models = []
        for item in data.get("data", []):
            model_id = item.get("id")
            if model_id:
                models.append(model_id)
        return models

    def chat(self, request: ChatRequest) -> Iterator[Chunk]:
        self._cancelled = False
        payload = {
            "model": request.model,
            "messages": [m.as_dict() for m in request.full_history()],
            "max_tokens": request.max_tokens,
            "stream": request.stream,
        }
        if request.abilities:
            payload["tools"] = request.abilities
        if request.output_format is not None:
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": request.output_format,
            }
        req = _http_post_json(
            f"{self.base_url}/chat/completions", payload, self.api_key, self.timeout
        )
        try:
            resp = urllib.request.urlopen(req)
        except urllib.error.HTTPError as exc:
            raise _map_http_error(exc) from exc
        except (urllib.error.URLError, OSError) as exc:
            raise _map_http_error(exc) from exc
        with resp:
            ctype = resp.headers.get("Content-Type", "")
            if request.stream and "text/event-stream" in ctype:
                yield from _parse_sse_stream(resp, self.base_url)
                return
            body = resp.read().decode("utf-8", "replace")
        try:
            data = json.loads(body)
        except json.JSONDecodeError as exc:
            raise ProviderError("SERVER_ERROR", "reply was not valid JSON") from exc
        choices = data.get("choices") or []
        if choices:
            message_obj = choices[0].get("message") or {}
            content = message_obj.get("content")
            if content:
                yield Chunk(kind="word", text=content)
            for call in message_obj.get("tool_calls") or []:
                yield Chunk(kind="tool_call", data=call)
        if data.get("usage"):
            yield Chunk(kind="usage", data=data["usage"])
        yield Chunk(kind="done")

    def count_tokens(self, text: str) -> int:
        """Local apps rarely expose counting; the caller falls back to estimates."""
        raise NotImplementedError

    # -- probe helpers used by capability.probe ---------------------------

    def probe(self) -> dict:
        """A cheap reachability+auth check; the full probe lives in probe.py."""
        try:
            self.list_models()
        except ProviderError as exc:
            return {"reachable": False, "error": exc.code}
        return {"reachable": True}


class ResponsesAdapter(ChatCompletionsAdapter):
    """The Responses-style route (spec 8.1).

    Maps the same internal request to the ``/responses`` call shape. It never
    sends a previous-response id: the full history travels with every call
    (ENG-13), so switching engines mid-project is safe.
    """

    name = "responses"

    def chat(self, request: ChatRequest) -> Iterator[Chunk]:
        self._cancelled = False
        payload = {
            "model": request.model,
            "input": [m.as_dict() for m in request.full_history()],
            "max_output_tokens": request.max_tokens,
            "stream": request.stream,
        }
        req = _http_post_json(
            f"{self.base_url}/responses", payload, self.api_key, self.timeout
        )
        try:
            resp = urllib.request.urlopen(req)
        except urllib.error.HTTPError as exc:
            raise _map_http_error(exc) from exc
        except (urllib.error.URLError, OSError) as exc:
            raise _map_http_error(exc) from exc
        with resp:
            ctype = resp.headers.get("Content-Type", "")
            if request.stream and "text/event-stream" in ctype:
                yield from _parse_sse_stream(resp, self.base_url)
                return
            body = resp.read().decode("utf-8", "replace")
        try:
            data = json.loads(body)
        except json.JSONDecodeError as exc:
            raise ProviderError("SERVER_ERROR", "reply was not valid JSON") from exc
        for item in data.get("output", []):
            for piece in item.get("content", []):
                if piece.get("type") == "output_text" and piece.get("text"):
                    yield Chunk(kind="word", text=piece["text"])
        if data.get("usage"):
            yield Chunk(kind="usage", data=data["usage"])
        yield Chunk(kind="done")
