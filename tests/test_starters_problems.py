"""Tests for the ready-made starters (BPR-13) and the system problems."""

import unittest

from studio import problems, starters
from studio.words import scan_for_banned_words


class TestStarters(unittest.TestCase):
    def test_ten_ready_made_in_spec_order(self):
        made = starters.ready_made()
        self.assertEqual(10, len(made))
        self.assertEqual("Personal website", made[0].title)
        self.assertEqual("Invoice maker", made[-1].title)

    def test_find_round_trip(self):
        starter = starters.find("budget-tracker")
        self.assertIsNotNone(starter)
        self.assertEqual("Budget tracker", starter.title)
        self.assertIsNone(starters.find("no-such-starter"))

    def test_every_form_ends_with_the_never_do_question(self):
        for starter in starters.ready_made():
            questions = starters.form_questions(starter)
            self.assertEqual("Anything it must never do?", questions[-1])
            self.assertGreaterEqual(len(questions), 2, starter.id)

    def test_request_text_carries_line_and_parts(self):
        starter = starters.find("file-organiser")
        text = starter.request_text()
        self.assertIn(starter.line, text)
        self.assertIn("Scanner, rules, mover", text)

    def test_lines_are_clean(self):
        for starter in starters.ready_made():
            joined = " ".join([starter.title, starter.line,
                               starter.typical_parts,
                               starter.request_text()]
                              + starters.form_questions(starter))
            self.assertEqual([], scan_for_banned_words(joined), starter.id)


class TestSystemProblems(unittest.TestCase):
    def test_three_parts_and_code(self):
        msg = problems.engine_stopped()
        self.assertEqual(
            {"title", "why", "action", "details"}, set(msg.keys()))
        self.assertTrue(msg["details"]["code"])

    def test_catalogue_situations(self):
        self.assertIn("out of memory", problems.engine_stopped()["title"])
        self.assertIn("TOO-BIG",
                      problems.piece_too_big(3)["details"]["code"])
        self.assertIn("pytest", problems.tool_missing("pytest")["title"])
        self.assertIn("7 minutes",
                      problems.helper_stuck("7 minutes")["title"])
        self.assertIn("isn't available",
                      problems.model_missing("Tiny 3B")["title"])

    def test_messages_are_clean(self):
        made = [problems.engine_stopped(), problems.model_too_big(),
                problems.model_missing("Tiny 3B"), problems.piece_too_big(3),
                problems.helper_stuck("7 minutes"), problems.piece_failing(3),
                problems.tool_missing("pytest"), problems.disk_full(),
                problems.run_failed(), problems.time_limit(3, 45),
                problems.app_unreachable("LM Studio")]
        for msg in made:
            joined = " ".join([msg["title"], msg["why"], msg["action"]])
            self.assertEqual([], scan_for_banned_words(joined),
                             msg["details"]["code"])


if __name__ == "__main__":
    unittest.main()
