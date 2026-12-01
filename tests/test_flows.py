"""Tests for the request-to-blueprint flow (S2 -> S3 -> S4)."""

import unittest

from studio.ui import screens
from studio.ui.flows import FlowResult, PieceView, RequestFlow, questions_for

from fakes import ScriptedEngine

PLANNER_REPLIES = [
    # layer 1: system
    '{"summary": {"goal": "Track bakery orders", "users": "the shop", '
    '"features": ["orders", "weekly summary"], "non_goals": ["payments"]}, '
    '"criteria": ["When I add an order, it appears in the list", '
    '"When I remove an order, it disappears"], "stack": "python-tool", '
    '"size_class": "Small", "strategy": "layers", "assumptions": ["Works offline"]}',
    # parts
    '{"parts": [{"name": "Data", "purpose": "store orders", "depends_on": []}, '
    '{"name": "Logic", "purpose": "apply rules", "depends_on": ["Data"]}]}',
    # contracts: Data
    '{"contracts": [{"name": "Save an order", "plain_text": "Stores one order", '
    '"signature": {"name": "save_order", "parameters": [{"name": "order", "type": "dict"}], '
    '"returns": "None", "errors": []}, "examples": []}]}',
    # contracts: Logic
    '{"contracts": [{"name": "Count orders", "plain_text": "Counts orders", '
    '"signature": {"name": "count_orders", "parameters": [], "returns": "int", "errors": []}, '
    '"examples": []}]}',
    # pieces: Data
    '{"pieces": [{"title": "Store orders", "purpose": "keep orders on disk", '
    '"files": ["app/store.py"], "implements": ["Save an order"], "uses": []}]}',
    # pieces: Logic
    '{"pieces": [{"title": "Apply rules", "purpose": "count and validate", '
    '"files": ["app/rules.py"], "implements": ["Count orders"], "uses": ["Save an order"]}]}',
]

GARBAGE = "I cannot answer that."


class TestQuestions(unittest.TestCase):
    def test_every_job_type_has_questions(self):
        for job_type in screens.JOB_TYPES:
            questions = questions_for(job_type)
            self.assertTrue(questions, job_type)

    def test_new_project_questions(self):
        questions = questions_for("Build something new")
        ids = [q["id"] for q in questions]
        self.assertEqual(["kind", "users", "size", "not_do"], ids)
        self.assertEqual("choice", questions[0]["kind"])

    def test_change_questions_differ(self):
        questions = questions_for("Fix a problem")
        ids = [q["id"] for q in questions]
        self.assertIn("project", ids)
        self.assertIn("problem", ids)
        self.assertNotIn("kind", ids)


class TestRequestFlow(unittest.TestCase):
    def test_start_requires_a_request(self):
        flow = RequestFlow()
        with self.assertRaises(ValueError):
            flow.start("   ")
        flow.start("Track orders for my bakery")
        self.assertEqual("Track orders for my bakery", flow.request)

    def test_unknown_job_type_falls_back(self):
        flow = RequestFlow()
        flow.start("Track orders", job_type="Something odd")
        self.assertEqual("Build something new", flow.job_type)

    def test_ready_to_plan_needs_choices(self):
        flow = RequestFlow()
        flow.start("Track orders", "Build something new")
        self.assertFalse(flow.ready_to_plan())
        flow.answer("kind", "app")
        flow.answer("users", "My team")
        flow.answer("size", "small")
        self.assertTrue(flow.ready_to_plan())
        # A skipped text question does not block.
        self.assertNotIn("not_do", flow.answers)

    def test_questions_are_word_clean(self):
        """The S3 questions follow the writing rules (spec 3.2)."""
        from studio.words import is_clean

        for job_type in screens.JOB_TYPES:
            for question in questions_for(job_type):
                self.assertTrue(is_clean(question["text"]), question["text"])

    def test_full_flow_to_review(self):
        flow = RequestFlow()
        flow.start("Track orders for my bakery. It should keep a customer list and a weekly summary.")
        flow.answer("kind", "app")
        flow.answer("size", "small")
        result = flow.make_blueprint(
            ScriptedEngine(list(PLANNER_REPLIES)),
            blueprint_id="bp-flow",
            name="Bakery orders",
            created="2026-11-30T00:00:00Z",
        )
        self.assertTrue(result.ok, [p.message for p in result.problems])
        review = flow.review()
        self.assertEqual("Track bakery orders", review.goal)
        self.assertEqual(2, len(review.parts))
        self.assertEqual(2, len(review.pieces))
        self.assertEqual(["Piece 1", "Piece 2"], [p.label for p in review.pieces])
        self.assertEqual("layer by layer", review.strategy_word)
        self.assertEqual("A Python program or tool", review.stack_name)
        self.assertEqual(2, len(review.criteria))
        self.assertTrue(review.can_start())
        # Every piece shows a size word and an estimate range, never tokens.
        for piece in review.pieces:
            self.assertTrue(piece.size_word)
            self.assertIn("estimate", piece.estimate)
            self.assertNotIn("token", piece.estimate)
            self.assertNotIn("token", piece.size_word)

    def test_invalid_blueprint_blocks_start(self):
        """BPR-9: a blueprint that fails the code checks can never start."""
        replies = list(PLANNER_REPLIES)
        # Break layer 1: an unsupported stack.
        replies[0] = replies[0].replace('"python-tool"', '"brainfuck-meta"')
        flow = RequestFlow()
        flow.start("Track orders", "Build something new")
        flow.answer("kind", "app")
        flow.answer("size", "small")
        result = flow.make_blueprint(ScriptedEngine(replies))
        self.assertFalse(result.ok)
        self.assertTrue(any(p.code == "BP-10" for p in result.problems))
        review = flow.review()
        self.assertFalse(review.can_start())
        self.assertTrue(any("technology" in p for p in review.problems))
        with self.assertRaises(ValueError):
            flow.start_building(folder="/tmp/x", engine=ScriptedEngine([]))

    def test_unreadable_plan_becomes_a_needs_you(self):
        flow = RequestFlow()
        flow.start("Track orders", "Build something new")
        flow.answer("kind", "app")
        flow.answer("size", "small")
        engine = ScriptedEngine([GARBAGE] * 3)  # the system layer fails 3 times
        result = flow.make_blueprint(engine)
        self.assertFalse(result.ok)
        self.assertEqual("PLAN-UNREADABLE", result.needs_you["details"]["code"])
        self.assertIn("three tries", result.needs_you["why"])

    def test_review_before_plan_raises(self):
        flow = RequestFlow()
        flow.start("Track orders")
        with self.assertRaises(ValueError):
            flow.review()


if __name__ == "__main__":
    unittest.main()
