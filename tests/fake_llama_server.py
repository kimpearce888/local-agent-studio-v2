"""A fake engine program for tests: stands in for llama.cpp's server.

Run as a subprocess with the same argument shape the real engine takes:

    python3 tests/fake_llama_server.py --model m.gguf --port 8123 \
        --api-key abc123 [--health-fail]

It answers /health after a short loading pause, serves the model list and
chat completions (key-checked), and exits cleanly on SIGTERM.
"""

from __future__ import annotations

import argparse
import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

READY_AFTER = 0.4  # seconds; simulates model loading


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="model.gguf")
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--api-key", default="")
    parser.add_argument("--health-fail", action="store_true")
    parser.add_argument("--load-seconds", type=float, default=READY_AFTER)
    args = parser.parse_args()

    started = time.monotonic()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):  # silence
            pass

        def _route(self):
            """Accept both the plain OpenAI paths and the /v1-prefixed ones."""
            path = self.path.split("?")[0]
            if path.startswith("/v1/"):
                path = path[len("/v1"):]
            return path

        def _send(self, code, body, ctype="application/json"):
            data = json.dumps(body).encode() if isinstance(body, (dict, list)) else body
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _key_ok(self):
            if not args.api_key:
                return True
            return self.headers.get("Authorization") == f"Bearer {args.api_key}"

        def do_GET(self):
            path = self._route()
            loaded = (time.monotonic() - started) >= args.load_seconds
            if path == "/health":
                if args.health_fail or not loaded:
                    self._send(503, {"status": "loading"})
                else:
                    self._send(200, {"status": "ok"})
                return
            if path == "/models":
                if not self._key_ok():
                    self._send(401, {"error": "bad key"})
                    return
                self._send(200, {"data": [{"id": args.model}]})
                return
            self._send(404, {"error": "not found"})

        def do_POST(self):
            length = int(self.headers.get("Content-Length", 0))
            self.rfile.read(length)
            path = self._route()
            if path == "/chat/completions":
                if not self._key_ok():
                    self._send(401, {"error": "bad key"})
                    return
                loaded = (time.monotonic() - started) >= args.load_seconds
                if not loaded:
                    self._send(503, {"error": "loading"})
                    return
                self._send(200, {"choices": [{"message": {"content": "engine ok"}}],
                                 "usage": {"total_tokens": 3}})
                return
            self._send(400, {"error": "bad request"})

    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    server.serve_forever()


if __name__ == "__main__":
    main()
