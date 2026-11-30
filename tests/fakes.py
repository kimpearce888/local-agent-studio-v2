"""Test doubles shared by the suite: a scripted engine and a mock HTTP server."""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from studio.adapters.messages import ChatRequest, Chunk, EngineAdapter


class ScriptedEngine(EngineAdapter):
    """Returns canned replies in order; records every request."""

    name = "scripted"

    def __init__(self, replies: list):
        self.replies = list(replies)
        self.requests: list = []

    def chat(self, request: ChatRequest):
        self.requests.append(request)
        reply = self.replies.pop(0) if self.replies else ""
        yield Chunk(kind="word", text=reply)
        yield Chunk(kind="done")

    def list_models(self):
        return ["mock"]

    def cancel(self):
        pass


class _Handler(BaseHTTPRequestHandler):
    server_version = "MockEngine/1.0"

    def log_message(self, *args):  # silence the test log
        pass

    def _send(self, code: int, body: bytes, ctype: str = "application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.endswith("/models"):
            auth = self.headers.get("Authorization")
            # A wrong key is refused; no key at all is how keyless local apps
            # (Ollama, llama.cpp) are probed.
            if auth is not None and auth != "Bearer good-key":
                self._send(401, b'{"error": "bad key"}')
                return
            body = json.dumps({"data": [{"id": "mock-1"}, {"id": "mock-2"}]}).encode()
            self._send(200, body)
        else:
            self._send(404, b"not found")

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        if self.path.endswith("/chat/completions"):
            data = json.loads(body)
            auth = self.headers.get("Authorization")
            if auth is not None and auth != "Bearer good-key":
                self._send(401, b'{"error": "bad key"}')
                return
            if data.get("stream"):
                sse = (
                    'data: {"choices": [{"delta": {"content": "ok"}}]}\n\n'
                    'data: {"choices": [{"delta": {"content": "!"}}]}\n\n'
                    "data: [DONE]\n\n"
                ).encode()
                self._send(200, sse, ctype="text/event-stream")
                return
            reply = {"choices": [{"message": {"content": "plain ok"}}], "usage": {"total_tokens": 7}}
            self._send(200, json.dumps(reply).encode())
            return
        if self.path.endswith("/responses"):
            reply = {
                "output": [{"content": [{"type": "output_text", "text": "responses ok"}]}],
                "usage": {"total_tokens": 5},
            }
            self._send(200, json.dumps(reply).encode())
            return
        self._send(400, b'{"error": "bad request"}')


class MockServer:
    """A real loopback HTTP server speaking Chat Completions (no external calls)."""

    def __init__(self):
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()
