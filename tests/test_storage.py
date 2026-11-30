import tempfile
import unittest
from pathlib import Path

from studio.events import EventLog
from studio.storage import Store, StoreIncompatible


class TestStore(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "studio.db"

    def tearDown(self):
        self.tmp.cleanup()

    def test_settings_round_trip(self):
        store = Store(self.path)
        store.set_setting("engine", "built-in")
        self.assertEqual("built-in", store.get_setting("engine"))
        self.assertIsNone(store.get_setting("missing", None))
        store.close()

    def test_wal_mode(self):
        store = Store(self.path)
        mode = store._conn.execute("PRAGMA journal_mode").fetchone()[0]
        self.assertEqual("wal", mode)
        store.close()

    def test_projects(self):
        store = Store(self.path)
        store.upsert_project("p1", "Bakery orders", "/tmp/x", "building", "t0", "t1")
        store.upsert_project("p1", "Bakery orders", "/tmp/x", "paused", "t0", "t2")
        rows = store.projects()
        self.assertEqual(1, len(rows))
        self.assertEqual("paused", rows[0]["status"])
        store.close()

    def test_events_round_trip_and_verify(self):
        store = Store(self.path)
        log = EventLog()
        for i in range(3):
            store.append_event(log.append("p1", "piece.ready", {"piece": f"k{i + 1}"}))
        events = store.events_for("p1")
        self.assertEqual(3, len(events))
        self.assertIsNone(store.verify_project("p1"))
        # Tamper with the stored content through a direct write.
        tampered = events[1]
        tampered.details = {"piece": "k2-changed"}
        store.append_event = lambda e: None  # no-op for clarity
        self.assertIsNotNone(_verify_with_tamper(store, "p1"))
        store.close()

    def test_newer_data_refused(self):
        store = Store(self.path)
        store._conn.execute(
            "UPDATE meta SET value=? WHERE key=?", ("999", "data_schema_version")
        )
        store._conn.commit()
        store.close()
        with self.assertRaises(StoreIncompatible):
            Store(self.path)

    def test_concurrent_access_is_serialized(self):
        import threading

        store = Store(self.path)
        errors = []

        def reader():
            for _ in range(200):
                try:
                    store.projects()
                except Exception as exc:  # sqlite errors surface here
                    errors.append(exc)

        def writer():
            for i in range(200):
                store.set_setting(f"key{i}", str(i))

        threads = [threading.Thread(target=reader) for _ in range(2)]
        threads.append(threading.Thread(target=writer))
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual([], errors)
        store.close()


def _verify_with_tamper(store: Store, project_id: str):
    # Rewrite one stored row's details directly to simulate tampering.
    conn = store._conn
    conn.execute(
        "UPDATE events SET details_json=? WHERE project_id=? AND seq=2",
        ('{"piece": "k2-changed"}', project_id),
    )
    conn.commit()
    return store.verify_project(project_id)


if __name__ == "__main__":
    unittest.main()
