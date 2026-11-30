import json
import unittest

from studio.events import Event, EventLog


def make_log(n=3, project="p1"):
    log = EventLog()
    for i in range(n):
        log.append(project, "piece.ready", {"piece": f"k{i + 1}"})
    return log


class TestEventChain(unittest.TestCase):
    def test_chain_links(self):
        log = make_log()
        events = log.events_for("p1")
        self.assertEqual(3, len(events))
        self.assertEqual("", events[0].previous_hash)
        for previous, event in zip(events, events[1:]):
            self.assertEqual(previous.hash, event.previous_hash)
        self.assertIsNone(log.verify("p1"))

    def test_seq_is_sequential(self):
        events = make_log(5).events_for("p1")
        self.assertEqual([1, 2, 3, 4, 5], [e.seq for e in events])

    def test_tampering_detected(self):
        log = make_log()
        event = log.events_for("p1")[1]
        event.details = {"piece": "tampered"}
        reason = log.verify("p1")
        self.assertIsNotNone(reason)
        self.assertIn("fingerprint", reason)

    def test_projects_are_isolated(self):
        log = EventLog()
        log.append("a", "project.created", {})
        log.append("b", "project.created", {})
        self.assertEqual(1, len(log.events_for("a")))
        self.assertEqual(1, len(log.events_for("b")))

    def test_row_round_trip(self):
        log = make_log(1)
        event = log.events_for("p1")[0]
        restored = Event.from_row(event.to_row())
        self.assertEqual(event.hash, restored.hash)
        self.assertEqual(event.details, restored.details)

    def test_first_bad_seq(self):
        log = make_log(3)
        events = log.events_for("p1")
        events[2].details = {"piece": "changed"}
        self.assertEqual(3, EventLog.first_bad_seq(events))


if __name__ == "__main__":
    unittest.main()
