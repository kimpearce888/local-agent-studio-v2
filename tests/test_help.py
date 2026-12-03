"""Tests for the help topics (SYS-3)."""

import unittest

from studio import help as help_data
from studio.words import scan_for_banned_words


class TestHelp(unittest.TestCase):
    def test_sixteen_topics_in_spec_order(self):
        topics = help_data.all_topics()
        self.assertEqual(17, len(topics))
        self.assertEqual("What can this app build, and what can't it?",
                         topics[0].title)
        self.assertEqual("If something goes wrong", topics[-1].title)

    def test_every_topic_has_body(self):
        for topic in help_data.all_topics():
            self.assertGreaterEqual(len(topic.body), 2, topic.id)

    def test_search_finds_by_title_and_body(self):
        found = help_data.search("privacy")
        self.assertTrue(any(t.id == "privacy" for t in found))
        found = help_data.search("restore point")
        self.assertTrue(any(t.id == "words" for t in found))
        self.assertEqual(17, len(help_data.search("")))
        self.assertEqual(17, len(help_data.search("   ")))
        self.assertEqual([], help_data.search("quantumflux"))

    def test_topic_for_code(self):
        topic = help_data.topic_for_code("MODEL-TOO-BIG")
        self.assertEqual("models-computer", topic.id)
        self.assertIsNone(help_data.topic_for_code("NO-SUCH-CODE"))

    def test_bodies_are_clean(self):
        for topic in help_data.all_topics():
            joined = " ".join([topic.title] + topic.body)
            self.assertEqual([], scan_for_banned_words(joined), topic.id)


if __name__ == "__main__":
    unittest.main()
