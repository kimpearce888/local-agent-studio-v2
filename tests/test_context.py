import unittest

from studio.blueprint.model import Blueprint, Contract, Part, Piece
from studio.context import Budget, Packet, build_packet, observation_mask
from studio.tokens import TokenCounter


def make_blueprint():
    bp = Blueprint(id="bp1", name="Orders", request="r", created="t", stack="python-tool")
    bp.parts = [Part(id="p1", name="Data", purpose="store")]
    bp.contracts = [
        Contract(
            id="c1",
            part="p1",
            name="Save an order",
            plain_text="Stores one order with its items and total.",
            signature={"name": "save_order", "parameters": [{"name": "order", "type": "dict"}], "returns": "None", "errors": []},
            examples=[],
        )
    ]
    bp.pieces = [
        Piece(id="k1", part="p1", title="Store", purpose="save orders", files=["app/store.py"], implements=["c1"], order=1)
    ]
    return bp


class TestBudget(unittest.TestCase):
    def test_budget_math(self):
        budget = Budget(window_tokens=24_000)
        self.assertEqual(24_000, budget.W)
        self.assertEqual(4096, budget.R)  # capped at 4096
        self.assertEqual(700, budget.P)
        self.assertEqual(1200, budget.margin)
        self.assertEqual(24_000 - 4096 - 700 - 1200, budget.A)

    def test_reply_never_exceeds_quarter_on_small_windows(self):
        budget = Budget(window_tokens=8_000)
        self.assertEqual(2000, budget.R)
        self.assertEqual(0, budget.A + budget.R + budget.P + budget.margin - budget.W)


class TestPacket(unittest.TestCase):
    def setUp(self):
        self.bp = make_blueprint()
        self.counter = TokenCounter()
        self.budget = Budget(window_tokens=24_000)

    def test_packet_sections_in_order(self):
        packet = build_packet(
            self.bp,
            self.bp.pieces[0],
            self.budget,
            self.counter,
            files_content={"app/store.py": "def save_order(order):\n    pass\n"},
            checks_text="## checks\nassert False\n",
            uses_signatures="def helper():\n    ...",
            conventions="Use snake_case.",
        )
        names = [s.name for s in packet.sections]
        self.assertEqual(["task", "contracts", "files", "checks", "uses", "conventions"], names)
        self.assertTrue(packet.fits)
        self.assertFalse(packet.needs_split)

    def test_task_and_contracts_always_full(self):
        """Sections 1 and 2 are never trimmed - the piece splits instead."""
        packet = build_packet(self.bp, self.bp.pieces[0], self.budget, self.counter)
        self.assertFalse(packet.section("task").trimmed)
        self.assertFalse(packet.section("contracts").trimmed)

    def test_oversized_piece_needs_split(self):
        """A piece whose core text exceeds the budget never starts over budget."""
        tiny_budget = Budget(window_tokens=1_000)  # A is small
        huge_piece = Piece(
            id="k9",
            part="p1",
            title="Too much",
            purpose="word " * 4000,  # far beyond A
            files=["app/big.py"],
            implements=["c1"],
        )
        packet = build_packet(self.bp, huge_piece, tiny_budget, self.counter)
        self.assertTrue(packet.needs_split)

    def test_bottom_sections_trim_first(self):
        small_budget = Budget(window_tokens=2_000)
        packet = build_packet(
            self.bp,
            self.bp.pieces[0],
            small_budget,
            self.counter,
            conventions="\n".join(f"rule {i}: " + "x" * 40 for i in range(200)),
        )
        conventions = packet.section("conventions")
        self.assertTrue(conventions.trimmed)
        # The task survived intact.
        self.assertFalse(packet.section("task").trimmed)

    def test_failure_section_only_on_repairs(self):
        packet = build_packet(self.bp, self.bp.pieces[0], self.budget, self.counter)
        self.assertIsNone(packet.section("failure"))
        packet = build_packet(
            self.bp, self.bp.pieces[0], self.budget, self.counter,
            failure_output="Traceback (most recent call last):\n  ...",
        )
        self.assertIsNotNone(packet.section("failure"))

    def test_render_and_messages(self):
        packet = build_packet(self.bp, self.bp.pieces[0], self.budget, self.counter)
        text = packet.render()
        self.assertIn("The task", text)
        self.assertIn("Save an order", text)
        messages = packet.messages("You build one piece.")
        self.assertEqual(2, len(messages))
        self.assertEqual("system", messages[0]["role"])


class TestObservationMask(unittest.TestCase):
    def test_short_history_unchanged(self):
        history = [{"role": "tool", "content": "x"}] * 5
        self.assertEqual(history, observation_mask(history))

    def test_old_results_become_a_note(self):
        history = [{"role": "tool", "content": f"result {i}"} for i in range(20)]
        masked = observation_mask(history)
        self.assertLessEqual(len(masked), 13)
        self.assertIn("shortened", masked[0]["content"])
        self.assertEqual("result 19", masked[-1]["content"])


class TestSecretIsolation(unittest.TestCase):
    """AC-08 (BLD-2): a secret planted in piece 1's session never reaches
    the packet of a piece that does not use piece 1."""

    def test_planted_secret_stays_in_its_own_piece(self):
        secret = "PIECE1-SECRET 9f86d081"
        bp = make_blueprint()
        bp.pieces.append(
            Piece(
                id="k2",
                part="p1",
                title="Serve",
                purpose="serve stored orders",
                files=["app/server.py"],
                implements=[],
                order=2,
            )
        )
        budget = Budget(window_tokens=24_000)
        piece1 = build_packet(
            bp, bp.pieces[0], budget,
            files_content={"app/store.py": f"KEY = '{secret}'\n"},
        )
        piece2 = build_packet(
            bp, bp.pieces[1], budget,
            files_content={"app/server.py": "def serve():\n    pass\n"},
        )
        self.assertIn(secret, "\n".join(s.text for s in piece1.sections))
        self.assertNotIn(secret, "\n".join(s.text for s in piece2.sections))
        self.assertNotIn("PIECE1-SECRET", piece2.render())


if __name__ == "__main__":
    unittest.main()
