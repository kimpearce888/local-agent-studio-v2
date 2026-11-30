"""Tests for the connections layer (S18, ENG-14, SAF-12)."""

import os
import stat
import tempfile
import unittest
from pathlib import Path

from studio.connections import (
    Connection,
    ConnectionError,
    ConnectionStore,
    check_address,
    connect,
    is_local_address,
    verify,
)

from fakes import MockServer


class TestAddressRules(unittest.TestCase):
    def test_local_addresses_accepted(self):
        for url in ("http://localhost:1234", "http://127.0.0.1:8080", "http://[::1]:8000"):
            self.assertTrue(is_local_address(url))

    def test_remote_address_refused(self):
        self.assertFalse(is_local_address("https://api.example.com"))

    def test_check_address_messages(self):
        self.assertIsNone(check_address("http://localhost:1234"))
        remote = check_address("https://api.example.com")
        self.assertEqual("CONN-NOT-LOCAL", remote["details"]["code"])
        weird = check_address("ftp://x")
        self.assertEqual("CONN-ADDRESS", weird["details"]["code"])


class TestConnectionStore(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = ConnectionStore(Path(self.tmp.name))

    def tearDown(self):
        self.tmp.cleanup()

    def test_round_trip(self):
        self.store.add(Connection(name="LM Studio", base_url="http://localhost:1234", key_var="LM_API_KEY", verified=True, models=["m1"]))
        loaded = self.store.load()
        self.assertEqual(1, len(loaded))
        self.assertEqual("LM_API_KEY", loaded[0].key_var)

    def test_file_never_contains_the_key_value(self):
        """SAF-12/ENG-14: only the env-var NAME is saved, never a secret."""
        secret = "good-key"  # the value the mock app accepts
        server = MockServer()
        try:
            environ = {"LM_API_KEY": secret}
            connection = connect(
                "LM Studio", server.base_url, key_var="LM_API_KEY",
                environ=environ,
            )
        finally:
            server.stop()
        self.assertTrue(connection.verified)
        self.store.add(connection)
        text = self.store.path.read_text()
        self.assertNotIn(secret, text)
        self.assertIn("LM_API_KEY", text)
        mode = stat.S_IMODE(self.store.path.stat().st_mode)
        self.assertEqual(0o600, mode)

    def test_remove_and_get(self):
        self.store.add(Connection(name="A", base_url="http://localhost:1"))
        self.store.add(Connection(name="B", base_url="http://localhost:2"))
        self.store.remove("A")
        self.assertIsNone(self.store.get("A"))
        self.assertIsNotNone(self.store.get("B"))


class TestVerify(unittest.TestCase):
    def test_verify_against_a_running_app(self):
        server = MockServer()
        try:
            environ = {"MY_KEY": "good-key"}
            connection = connect(
                "Mock app", server.base_url, key_var="MY_KEY", environ=environ
            )
            self.assertTrue(connection.verified)
            self.assertEqual(["mock-1", "mock-2"], connection.models)
        finally:
            server.stop()

    def test_missing_key_asks_in_plain_words(self):
        connection = Connection(name="LM Studio", base_url="http://localhost:1234", key_var="LM_API_KEY")
        with self.assertRaises(ConnectionError) as ctx:
            verify(connection, environ={})
        self.assertEqual("KEY-MISSING", ctx.exception.message["details"]["code"])

    def test_remote_address_refused_before_any_traffic(self):
        connection = Connection(name="Cloud thing", base_url="https://api.example.com")
        with self.assertRaises(ConnectionError) as ctx:
            verify(connection, environ={})
        self.assertEqual("CONN-NOT-LOCAL", ctx.exception.message["details"]["code"])

    def test_keyless_app_connects(self):
        server = MockServer()
        try:
            connection = connect("Keyless", server.base_url, environ={})
            self.assertTrue(connection.verified)
        finally:
            server.stop()


class TestKnownApps(unittest.TestCase):
    def test_five_known_apps(self):
        from studio.connections import KNOWN_APPS

        self.assertEqual(5, len(KNOWN_APPS))
        for name, base_url, needs_key in KNOWN_APPS:
            self.assertTrue(base_url.startswith("http://localhost"))
            self.assertIsInstance(needs_key, bool)


if __name__ == "__main__":
    unittest.main()
