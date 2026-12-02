"""The built-in AI engine (spec 6.1, 7.6, ENG-1, SAF-10; ENG-3 is
partial here - the process manager without bundled llama.cpp - and
SAF-11's loopback-only listener with a random key).

The app runs its own copy of a local engine program (llama.cpp's server)
as a separate process, on this computer only: loopback address, a fresh
random key for every start, its own port. Starting and stopping are code,
not model behaviour; loading a big model takes a while and the welcome
screen says so. When memory is tight the engine is stopped when the build
pauses, and started again on Continue (ENG-7's honest form: the engine
process is the unload).
"""

from __future__ import annotations

import secrets
import shutil
import subprocess
import time
from pathlib import Path

from .adapters.chat import ChatCompletionsAdapter
from .adapters.health import free_port, wait_until_healthy
from .words import message as plain_message

ENGINE_STATES = ("idle", "starting", "ready", "stopping", "stopped", "failed")

DEFAULT_START_TIMEOUT = 300.0  # seconds; a big model takes a while to load
TERM_GRACE_SECONDS = 5.0


def find_engine_binary(extra_paths=None) -> Path | None:
    """The engine program: on PATH, in the app's bin folder, or given."""
    for candidate in extra_paths or ():
        path = Path(candidate)
        if path.is_file():
            return path
    found = shutil.which("llama-server")
    if found:
        return Path(found)
    found = shutil.which("llama.cpp-server")
    if found:
        return Path(found)
    return None


def new_api_key() -> str:
    """A fresh random key for every start (SAF-10); never written to disk."""
    return secrets.token_hex(16)


def server_command(
    binary: Path,
    model_path: Path,
    port: int,
    api_key: str,
    window_tokens: int = 24_000,
    cache_bits: int = 16,
    threads: int = 0,
) -> list:
    """The argv array that starts the engine (SAF-1 style: no shell)."""
    argv = [
        str(binary),
        "--model", str(model_path),
        "--host", "127.0.0.1",
        "--port", str(port),
        "--api-key", api_key,
        "--ctx-size", str(window_tokens),
    ]
    if cache_bits == 8:
        argv.append("--cache-type-k")
        argv.append("q8_0")
        argv.append("--cache-type-v")
        argv.append("q8_0")
    if threads:
        argv += ["--threads", str(threads)]
    return argv


class BuiltInEngine:
    """Starts, watches and stops the engine process (ENG-1)."""

    def __init__(
        self,
        model_path: Path,
        window_tokens: int = 24_000,
        cache_bits: int = 16,
        binary: Path | None = None,
        start_timeout: float = DEFAULT_START_TIMEOUT,
        poll_interval: float = 0.2,
        port: int | None = None,
        api_key: str | None = None,
        spawner=None,
        health_wait=wait_until_healthy,
        clock=time.monotonic,
        sleeper=time.sleep,
    ):
        self.model_path = Path(model_path)
        self.window_tokens = window_tokens
        self.cache_bits = cache_bits
        self.binary = binary
        self.start_timeout = start_timeout
        self.poll_interval = poll_interval
        self.port = port or free_port()
        self.api_key = api_key or new_api_key()
        self.spawner = spawner or subprocess.Popen
        self.health_wait = health_wait
        self.clock = clock
        self.sleeper = sleeper
        self.state = "idle"
        self.process: subprocess.Popen | None = None
        self.base_url = f"http://127.0.0.1:{self.port}"
        self.adapter: ChatCompletionsAdapter | None = None
        self.start_seconds = 0.0

    # -- lifecycle -----------------------------------------------------------

    def start(self) -> dict:
        """Start the engine and wait for it to answer; plain message on failure."""
        if self.state == "ready":
            return {"ok": True, "adapter": self.adapter}
        if not self.model_path.is_file():
            self.state = "failed"
            return {
                "ok": False,
                "message": plain_message(
                    "The AI model file isn't there.",
                    f"{self.model_path.name} is missing from the models folder.",
                    "Open AI models and choose the model again.",
                    "ENGINE-MODEL-MISSING",
                ),
            }
        binary = self.binary or find_engine_binary()
        if binary is None:
            self.state = "failed"
            return {
                "ok": False,
                "message": plain_message(
                    "The engine program isn't installed.",
                    "The built-in engine comes with the app's packages.",
                    "Reinstall the app, or connect another app under AI models.",
                    "ENGINE-MISSING",
                ),
            }

        self.state = "starting"
        argv = server_command(
            binary, self.model_path, self.port, self.api_key,
            self.window_tokens, self.cache_bits,
        )
        started = self.clock()
        try:
            self.process = self.spawner(argv)
        except OSError as exc:
            self.state = "failed"
            return {
                "ok": False,
                "message": plain_message(
                    "The engine didn't start.",
                    str(exc)[:120],
                    "Press Try again. If it repeats, restart the app.",
                    "ENGINE-SPAWN",
                ),
            }

        healthy = self.health_wait(
            self.base_url,
            self.start_timeout,
            self.poll_interval,
            self.clock,
            self.sleeper,
        )
        self.start_seconds = round(self.clock() - started, 1)
        if not healthy:
            self.stop()
            self.state = "failed"
            return {
                "ok": False,
                "message": plain_message(
                    "The engine didn't get ready in time.",
                    f"It ran for {self.start_seconds} seconds without answering.",
                    "Choose a smaller model, or try again - loading a big model takes a while.",
                    "ENGINE-START-TIMEOUT",
                ),
            }
        self.state = "ready"
        self.adapter = ChatCompletionsAdapter(
            self.base_url, api_key=self.api_key, app_name="the built-in engine"
        )
        return {"ok": True, "adapter": self.adapter, "seconds": self.start_seconds}

    def stop(self) -> None:
        """Stop the engine: ask politely, then firmly (SAF-10)."""
        if self.process is None or self.process.poll() is not None:
            self.state = "stopped"
            return
        self.state = "stopping"
        self.process.terminate()
        try:
            self.process.wait(timeout=TERM_GRACE_SECONDS)
        except subprocess.TimeoutExpired:
            self.process.kill()
            try:
                self.process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                pass
        self.state = "stopped"
        self.adapter = None

    def unload_when_idle(self) -> dict:
        """ENG-7 for the built-in engine: the process is the unload."""
        self.stop()
        return {"unloaded": True, "note": "The engine process was stopped; it starts again on Continue."}

    # -- status ----------------------------------------------------------------

    def status(self) -> dict:
        running = self.process is not None and self.process.poll() is None
        return {
            "state": self.state,
            "running": running,
            "port": self.port,
            "model": self.model_path.name,
            "window": self.window_tokens,
        }
