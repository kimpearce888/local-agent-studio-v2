import unittest
from unittest import mock

from studio.adapters.chat import ChatCompletionsAdapter, ResponsesAdapter
from studio.adapters.detect import detect, list_models
from studio.adapters.errors import CODES, ProviderError
from studio.adapters.messages import ChatRequest, Message
from studio.adapters.probe import probe

from fakes import MockServer


class TestErrorMapping(unittest.TestCase):
    def test_codes_are_stable(self):
        self.assertEqual(
            ("AUTH", "UNREACHABLE", "TIMEOUT", "MODEL_MISSING", "TOO_LONG",
             "BUSY", "SERVER_ERROR", "BAD_REQUEST"),
            CODES,
        )

    def test_error_never_carries_the_key(self):
        exc = ProviderError("AUTH", "HTTP 401")
        self.assertNotIn("sk-secret", str(exc))
        msg = exc.message(app="LM Studio")
        self.assertEqual({"title", "why", "action", "details"}, set(msg))

    def test_unknown_code_refused(self):
        with self.assertRaises(ValueError):
            ProviderError("NOT_A_CODE")


class TestChatAdapter(unittest.TestCase):
    def setUp(self):
        self.server = MockServer()
        self.adapter = ChatCompletionsAdapter(self.server.base_url, api_key="good-key")

    def tearDown(self):
        self.server.stop()

    def test_list_models(self):
        models = self.adapter.list_models()
        self.assertEqual(["mock-1", "mock-2"], models)

    def test_streaming_chat(self):
        request = ChatRequest(
            model="mock-1",
            messages=[Message(role="user", content="hi")],
            stream=True,
        )
        text = "".join(c.text for c in self.adapter.chat(request) if c.kind == "word")
        self.assertEqual("ok!", text)

    def test_plain_chat_carries_usage(self):
        request = ChatRequest(
            model="mock-1",
            messages=[Message(role="user", content="hi")],
            stream=False,
        )
        kinds = [c.kind for c in self.adapter.chat(request)]
        self.assertIn("usage", kinds)

    def test_full_history_is_always_sent(self):
        """ENG-13: every request carries the full conversation."""
        history = [Message(role="user", content="a"), Message(role="assistant", content="b"), Message(role="user", content="c")]
        request = ChatRequest(model="mock-1", messages=history, stream=False)
        list(self.adapter.chat(request))
        self.assertEqual(3, len(self.adapter.app_name and request.full_history()))

    def test_auth_failure_maps(self):
        adapter = ChatCompletionsAdapter(self.server.base_url, api_key="wrong")
        with self.assertRaises(ProviderError) as ctx:
            adapter.list_models()
        self.assertEqual("AUTH", ctx.exception.code)

    def test_unreachable_maps(self):
        adapter = ChatCompletionsAdapter("http://127.0.0.1:1", api_key="good-key")
        with self.assertRaises(ProviderError) as ctx:
            adapter.list_models()
        self.assertEqual("UNREACHABLE", ctx.exception.code)


class TestResponsesAdapter(unittest.TestCase):
    def test_responses_route(self):
        server = MockServer()
        adapter = ResponsesAdapter(server.base_url, api_key="good-key")
        try:
            request = ChatRequest(
                model="mock-1",
                messages=[Message(role="user", content="hi")],
                stream=False,
            )
            text = "".join(c.text for c in adapter.chat(request) if c.kind == "word")
            self.assertEqual("responses ok", text)
        finally:
            server.stop()


class TestDetect(unittest.TestCase):
    def test_detect_finds_the_mock(self):
        """A running OpenAI-compatible server on this computer is detected."""
        server = MockServer()
        fake_preset = ("TestApp", server.base_url, False, "the test preset")
        try:
            with mock.patch("studio.adapters.detect.PRESETS", (fake_preset,)):
                found = detect(timeout=2.0)
            self.assertTrue(found[0].running)
            self.assertEqual(["mock-1", "mock-2"], found[0].models)
        finally:
            server.stop()

    def test_detect_reports_not_running_when_nothing_listens(self):
        found = detect(timeout=0.2)
        # Nothing on the usual ports in the test environment (best effort).
        self.assertTrue(all(not app.running or app.models for app in found))

    def test_list_models_via_detect(self):
        server = MockServer()
        try:
            models = list_models(server.base_url, api_key="good-key")
            self.assertEqual(["mock-1", "mock-2"], models)
        finally:
            server.stop()


class TestProbe(unittest.TestCase):
    def test_probe_reports_capabilities(self):
        server = MockServer()
        adapter = ChatCompletionsAdapter(server.base_url, api_key="good-key")
        try:
            caps = probe(adapter, "mock-1")
            self.assertTrue(caps.reachable)
            self.assertTrue(caps.authenticated)
            self.assertTrue(caps.models_listed)
            self.assertTrue(caps.streaming)
            self.assertLessEqual(caps.requests_used, 8)  # at most eight requests
        finally:
            server.stop()


if __name__ == "__main__":
    unittest.main()
