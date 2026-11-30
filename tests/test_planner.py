import unittest

from studio.blueprint.checks import check_blueprint
from studio.blueprint.planner import PlannerConfig, PlanningError, plan_blueprint
from studio.blueprint.model import Blueprint

from fakes import ScriptedEngine

REPLIES = [
    # layer 1: system
    '{"summary": {"goal": "Track bakery orders", "users": "the shop", '
    '"features": ["orders", "weekly summary"], "non_goals": ["payments"]}, '
    '"criteria": ["When I add an order, it appears in the list", '
    '"When I remove an order, it disappears from the list"], '
    '"stack": "python-tool", "size_class": "Small", "strategy": "layers", '
    '"assumptions": ["It works without internet"]}',
    # layer 2a: parts
    '{"parts": ['
    '{"name": "Data", "purpose": "store orders", "depends_on": []}, '
    '{"name": "Logic", "purpose": "apply rules", "depends_on": ["Data"]}]}',
    # layer 2b: contracts for Data (dependency order)
    '{"contracts": [{"name": "Save an order", "plain_text": "Stores one order", '
    '"signature": {"name": "save_order", "parameters": [{"name": "order", "type": "dict"}], '
    '"returns": "None", "errors": ["OrderError"]}, '
    '"examples": [{"input": {"o": 1}, "output": "saved"}]}]}',
    # contracts for Logic
    '{"contracts": [{"name": "Count orders", "plain_text": "Counts the orders", '
    '"signature": {"name": "count_orders", "parameters": [], "returns": "int", "errors": []}, '
    '"examples": [{"input": {}, "output": 2}]}]}',
    # layer 3: pieces for Data
    '{"pieces": [{"title": "Store orders", "purpose": "keep orders on disk", '
    '"files": ["app/store.py"], "implements": ["Save an order"], "uses": []}]}',
    # pieces for Logic
    '{"pieces": [{"title": "Apply rules", "purpose": "count and validate", '
    '"files": ["app/rules.py"], "implements": ["Count orders"], '
    '"uses": ["Save an order"], "depends_on": ["Store orders"]}]}',
]

GARBAGE = "I am sorry, I cannot do that."  # unreadable: BP-01 repair round


class TestPlanner(unittest.TestCase):
    def config(self):
        return PlannerConfig(model="mock", window_tokens=24_000)

    def plan(self, engine=None):
        engine = engine or ScriptedEngine(list(REPLIES))
        bp = plan_blueprint(
            engine,
            self.config(),
            request="Track orders for my bakery",
            answers={},
            blueprint_id="bp1",
            name="Bakery orders",
            created="2026-11-30T00:00:00Z",
        )
        return bp, engine

    def test_layers_produce_a_valid_blueprint(self):
        bp, _ = self.plan()
        # Every layer's output is in the blueprint.
        self.assertEqual("Track bakery orders", bp.summary["goal"])
        self.assertEqual(["Data", "Logic"], [p.name for p in bp.parts])
        self.assertEqual(2, len(bp.contracts))
        self.assertEqual(2, len(bp.pieces))
        # The blueprint passes the code checks (checks come later, so BP-05 waits).
        self.assertEqual([], check_blueprint(bp, require_checks=False))

    def test_order_respects_dependencies(self):
        bp, _ = self.plan()
        ordered = bp.pieces_in_order()
        self.assertEqual("Store orders", ordered[0].title)
        self.assertEqual("Apply rules", ordered[1].title)
        self.assertEqual(["k1"], ordered[1].depends_on)

    def test_milestone_covers_all_pieces(self):
        bp, _ = self.plan()
        self.assertEqual(1, len(bp.milestones))
        self.assertEqual({"k1", "k2"}, set(bp.milestones[0].pieces))

    def test_each_layer_is_a_fresh_session(self):
        bp, engine = self.plan()
        # Six sessions: system, parts, 2x contracts, 2x pieces.
        self.assertEqual(6, len(engine.requests))
        # Every session carries only system + user messages (fresh, no history).
        for request in engine.requests:
            self.assertTrue(all(m.role in ("system", "user") for m in request.messages))

    def test_format_failure_repaired_within_budget(self):
        """BP-01: unreadable replies go back to the layer, up to three times."""
        replies = [REPLIES[0], GARBAGE, REPLIES[1]] + REPLIES[2:]
        engine = ScriptedEngine(replies)
        bp, _ = self.plan(engine)
        self.assertEqual(2, len(bp.parts))
        self.assertEqual(7, len(engine.requests))  # one extra repair round

    def test_persistent_failure_raises_planning_error(self):
        replies = [REPLIES[0]] + [GARBAGE] * 3  # parts layer fails 3 times
        engine = ScriptedEngine(replies)
        with self.assertRaises(PlanningError) as ctx:
            self.plan(engine)
        self.assertEqual("parts", ctx.exception.layer)

    def test_stubs_carry_the_contracts(self):
        bp, _ = self.plan()
        stub_text = bp.contracts[0].stub_text()
        self.assertIn("def save_order", stub_text)
        # Every contract a piece uses exists as a stub (BPR-3).
        for piece in bp.pieces:
            for cid in piece.implements + piece.uses:
                self.assertIsNotNone(bp.contract(cid))


if __name__ == "__main__":
    unittest.main()
