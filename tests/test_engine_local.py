"""Tests for the built-in engine process manager (ENG-1, SAF-10)."""

import sys
import time
import unittest
from pathlib import Path

from studio.adapters.errors import ProviderError
from studio.adapters.health import free_port, is_healthy, wait_until_healthy
from studio.engine_local import (
    BuiltInEngine,
    find_engine_binary,
    new_api_key,
    server_command,
)

FAKE_SERVER = Path(__file__).parent / "fake_llama_server.py"


class FakeServerProcess:
    """A Popen stand-in that runs the fake server script."""

    def __init__(self, argv):
        import subprocess

        # Translate the engine argv into the fake script's argv.
        model = argv[argv.index("--model") + 1]
        port = argv[argv.index("--port") + 1]
        key = argv[argv.index("--api-key") + 1]
        cmd = [sys.executable, str(FAKE_SERVER), "--model", model, "--port", port,
               "--api-key", key]
        if "--cache-type-k" in argv:
            pass  # the fake ignores cache flags
        self.popen = subprocess.Popen(cmd)

    def poll(self):
        return self.popen.poll()

    def terminate(self):
        self.popen.terminate()

    def kill(self):
        self.popen.kill()

    def wait(self, timeout=None):
        return self.popen.wait(timeout=timeout)


class TestHelpers(unittest.TestCase):
    def test_api_key_is_random_and_long(self):
        keys = {new_api_key() for _ in range(5)}
        self.assertEqual(5, len(keys))
        for key in keys:
            self.assertGreaterEqual(len(key), 16)

    def test_free_port_is_a_port(self):
        port = free_port()
        self.assertGreaterEqual(port, 1024)
        self.assertLessEqual(port, 65535)

    def test_command_is_argv_only(self):
        argv = server_command(Path("llama-server"), Path("m.gguf"), 8123, "k" * 8)
        self.assertEqual(argv[0], "llama-server")
        self.assertIn("--host", argv)
        self.assertEqual("127.0.0.1", argv[argv.index("--host") + 1])
        self.assertNotIn("&&", argv)

    def test_health_polling(self):
        self.assertFalse(is_healthy("http://127.0.0.1:1"))


class TestBuiltInEngine(unittest.TestCase):
    def setUp(self):
        self.tmp = __import__("tempfile").mkdtemp()
        self.model = Path(self.tmp) / "model.gguf"
        self.model.write_bytes(b"fake model bytes")

    def tearDown(self):
        import shutil

        shutil.rmtree(self.tmp, ignore_errors=True)

    def make_engine(self, **kwargs):
        return BuiltInEngine(
            self.model,
            binary=Path("llama-server-fake"),
            start_timeout=kwargs.pop("start_timeout", 5.0),
            spawner=FakeServerProcess,
            **kwargs,
        )

    def test_start_ready_chat_stop(self):
        engine = self.make_engine()
        try:
            result = engine.start()
            self.assertTrue(result["ok"], result.get("message"))
            self.assertEqual("ready", engine.state)
            self.assertGreaterEqual(engine.start_seconds, 0.0)
            # The adapter speaks to the engine with the fresh key.
            from studio.adapters.messages import ChatRequest, Message

            request = ChatRequest(
                model="model.gguf",
                messages=[Message(role="user", content="hi")],
                stream=False,
            )
            text = "".join(c.text for c in engine.adapter.chat(request) if c.kind == "word")
            self.assertEqual("engine ok", text)
        finally:
            engine.stop()
        self.assertEqual("stopped", engine.state)
        # The process is really gone.
        self.assertTrue(engine.process is None or engine.process.poll() is not None)

    def test_wrong_key_refused(self):
        """The engine is on loopback and requires its fresh key (SAF-10)."""
        engine = self.make_engine()
        try:
            result = engine.start()
            self.assertTrue(result["ok"])
            stranger = engine.adapter.__class__(engine.base_url, api_key="wrong")
            with self.assertRaises(ProviderError) as ctx:
                stranger.list_models()
            self.assertEqual("AUTH", ctx.exception.code)
        finally:
            engine.stop()

    def test_missing_model_file(self):
        engine = BuiltInEngine(
            Path(self.tmp) / "nope.gguf", binary=Path("llama-server-fake"), spawner=FakeServerProcess
        )
        result = engine.start()
        self.assertFalse(result["ok"])
        self.assertEqual("ENGINE-MODEL-MISSING", result["message"]["details"]["code"])

    def test_missing_binary_message(self):
        engine = BuiltInEngine(self.model, binary=None, spawner=FakeServerProcess)
        # Force the binary search to fail in this environment.
        import studio.engine_local as module

        original = module.find_engine_binary
        module.find_engine_binary = lambda extra=None: None
        try:
            result = engine.start()
        finally:
            module.find_engine_binary = original
        self.assertFalse(result["ok"])
        self.assertEqual("ENGINE-MISSING", result["message"]["details"]["code"])

    def test_start_timeout_stops_and_reports(self):
        """A model that never loads is stopped, not left running."""
        from studio.engine_local import BuiltInEngine as _B

        engine = BuiltInEngine(
            self.model,
            binary=Path("llama-server-fake"),
            start_timeout=1.0,
            poll_interval=0.1,
            spawner=FakeServerProcess,
            health_wait=lambda url, t, p, c, s: _wait_failing(url, t, p, c, s),
        )
        result = engine.start()
        self.assertFalse(result["ok"])
        self.assertEqual("ENGINE-START-TIMEOUT", result["message"]["details"]["code"])
        self.assertEqual("failed", engine.state)
        self.assertTrue(engine.process is None or engine.process.poll() is not None)

    def test_unload_when_idle_is_honest(self):
        engine = self.make_engine()
        engine.start()
        note = engine.unload_when_idle()
        self.assertTrue(note["unloaded"])
        self.assertEqual("stopped", engine.state)

    def test_status_reports_running(self):
        engine = self.make_engine()
        self.assertEqual("idle", engine.status()["state"])
        engine.start()
        self.assertTrue(engine.status()["running"])
        self.assertEqual("model.gguf", engine.status()["model"])
        engine.stop()


def _wait_failing(url, timeout, poll_interval, clock, sleeper):
    """A health wait that never succeeds (for the timeout test)."""
    deadline = clock() + timeout
    while clock() < deadline:
        sleeper(poll_interval)
    return False


class TestHealth(unittest.TestCase):
    def test_wait_until_healthy_against_the_fake(self):
        port = free_port()
        import subprocess

        proc = subprocess.Popen(
            [sys.executable, str(FAKE_SERVER), "--port", str(port), "--load-seconds", "0.3"]
        )
        try:
            self.assertTrue(wait_until_healthy(f"http://127.0.0.1:{port}", 5.0))
        finally:
            proc.terminate()
            proc.wait(timeout=5)

    def test_timeout_returns_false(self):
        start = time.monotonic()
        self.assertFalse(wait_until_healthy("http://127.0.0.1:1", 0.3, 0.05))
        self.assertLess(time.monotonic() - start, 2.0)


if __name__ == "__main__":
    unittest.main()
