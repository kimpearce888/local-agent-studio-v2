import json
import unittest

from studio.blueprint.checks import BlueprintProblem, check_blueprint, valid_prefix
from studio.blueprint.model import (
    Blueprint,
    Check,
    Contract,
    Criterion,
    Part,
    Piece,
)


def make_blueprint(**overrides) -> Blueprint:
    bp = Blueprint(
        id="bp1",
        name="Bakery orders",
        request="Track orders for my bakery",
        created="2026-11-30T00:00:00Z",
        stack="python-tool",
        size_class="Small",
        strategy="layers",
        summary={"goal": "Track orders", "users": "the shop", "features": ["orders"], "non_goals": []},
    )
    bp.parts = [
        Part(id="p1", name="Data", purpose="store orders", depends_on=[]),
        Part(id="p2", name="Logic", purpose="order rules", depends_on=["p1"]),
    ]
    bp.contracts = [
        Contract(
            id="c11",
            part="p1",
            name="Save an order",
            plain_text="Stores one order",
            signature={"name": "save_order", "parameters": [{"name": "order", "type": "Order"}], "returns": "None", "errors": ["OrderError"]},
            examples=[{"input": {"order": 1}, "output": "saved"}],
            stub={"file": "app/c11.py", "symbol": "save_order"},
        )
    ]
    bp.pieces = [
        Piece(id="k1", part="p1", title="Store orders", purpose="keep orders",
              files=["app/store.py"], implements=["c11"], order=1),
        Piece(id="k2", part="p2", title="Order rules", purpose="apply rules",
              files=["app/rules.py"], uses=["c11"], depends_on=["k1"], order=2),
    ]
    bp.criteria = [Criterion(id="a1", text="When I add an order, it appears in the list")]
    bp.checks = [Check(id="x1", kind="acceptance", covers=["a1"], file="tests/test_acceptance.py", expected_count=2)]
    for key, value in overrides.items():
        setattr(bp, key, value)
    return bp


class TestModel(unittest.TestCase):
    def test_json_round_trip(self):
        bp = make_blueprint()
        restored = Blueprint.from_json(bp.to_json())
        self.assertEqual(bp.name, restored.name)
        self.assertEqual([p.id for p in bp.parts], [p.id for p in restored.parts])
        self.assertEqual(bp.pieces[0].implements, restored.pieces[0].implements)

    def test_format_version_enforced(self):
        bp = make_blueprint()
        data = bp.to_dict()
        data["format_version"] = 99
        with self.assertRaises(ValueError):
            Blueprint.from_dict(data)

    def test_labels(self):
        piece = make_blueprint().pieces[1]
        self.assertEqual("Piece 2", piece.label())


class TestStubText(unittest.TestCase):
    def test_stub_renders_signature_and_error(self):
        contract = make_blueprint().contracts[0]
        text = contract.stub_text()
        self.assertIn("def save_order(", text)
        self.assertIn("order: Order", text)
        self.assertIn("OrderError", text)
        self.assertIn("NotImplementedError", text)


class TestChecks(unittest.TestCase):
    def test_valid_blueprint_has_no_problems(self):
        self.assertEqual([], check_blueprint(make_blueprint()))

    def test_bp02_missing_contract(self):
        bp = make_blueprint()
        bp.pieces[0].uses = ["c99"]
        problems = check_blueprint(bp)
        self.assertTrue(any(p.code == "BP-02" for p in problems))

    def test_bp03_dependency_loop(self):
        bp = make_blueprint()
        bp.parts[0].depends_on = ["p2"]
        problems = check_blueprint(bp)
        self.assertTrue(any(p.code == "BP-03" for p in problems))
        self.assertIn("loop", [p.message for p in problems if p.code == "BP-03"][0])

    def test_bp05_criterion_without_check(self):
        bp = make_blueprint()
        bp.criteria.append(Criterion(id="a2", text="When I export, a file exists"))
        problems = check_blueprint(bp)
        self.assertTrue(any(p.code == "BP-05" for p in problems))

    def test_bp06_file_too_long(self):
        bp = make_blueprint()
        bp.pieces[0].files = ["app/store.py:400"]
        problems = check_blueprint(bp)
        self.assertTrue(any(p.code == "BP-06" and "exceeds" in p.message for p in problems))

    def test_bp06_piece_without_part(self):
        bp = make_blueprint()
        bp.pieces[0].part = "p9"
        problems = check_blueprint(bp)
        self.assertTrue(any(p.code == "BP-06" for p in problems))

    def test_bp07_inconsistent_contract_names(self):
        bp = make_blueprint()
        bp.contracts[0].signature = dict(bp.contracts[0].signature, aliases=["Store order"])
        problems = check_blueprint(bp)
        self.assertTrue(any(p.code == "BP-07" for p in problems))

    def test_bp08_too_many_pieces(self):
        bp = make_blueprint()
        bp.pieces = [
            Piece(id=f"k{i + 1}", part="p1", title=f"t{i}", purpose="p", files=[], order=i + 1)
            for i in range(90)
        ]
        problems = check_blueprint(bp)
        self.assertTrue(any(p.code == "BP-08" and "limit is 80" in p.message for p in problems))

    def test_bp09_order_breaks_dependency(self):
        bp = make_blueprint()
        bp.pieces[1].order = 1
        bp.pieces[0].order = 2
        problems = check_blueprint(bp)
        self.assertTrue(any(p.code == "BP-09" for p in problems))

    def test_bp10_untested_stack(self):
        bp = make_blueprint(stack="brainfuck-meta")
        problems = check_blueprint(bp)
        self.assertTrue(any(p.code == "BP-10" for p in problems))

    def test_bp10_unknown_strategy(self):
        bp = make_blueprint(strategy="random")
        problems = check_blueprint(bp)
        self.assertTrue(any(p.code == "BP-10" for p in problems))

    def test_an_invalid_blueprint_never_passes_clean(self):
        bp = make_blueprint()
        bp.pieces[0].uses = ["c99"]
        bp.criteria.append(Criterion(id="a2", text="no check for me"))
        problems = check_blueprint(bp)
        self.assertGreaterEqual(len(problems), 2)


class TestValidPrefix(unittest.TestCase):
    def test_keeps_longest_valid_beginning(self):
        bp = make_blueprint()
        bad = Piece(id="k3", part="p9", title="orphan", purpose="p", files=["x.py"], order=3)
        bp.pieces.append(bad)
        kept = valid_prefix(bp)
        self.assertFalse(any(p.id == "k3" for p in kept.pieces))
        self.assertEqual([], check_blueprint(kept))


if __name__ == "__main__":
    unittest.main()


class TestRoundTrip(unittest.TestCase):
    """The blueprint's JSON round-trip keeps every part - the resume path
    reads this file back from disk, so nothing may be lost."""

    def test_contracts_survive_the_round_trip(self):
        from tests.test_build import make_blueprint
        bp = make_blueprint()
        clone = Blueprint.from_json(bp.to_json())
        self.assertEqual(1, len(clone.contracts))
        self.assertEqual("Save an order", clone.contract("c1").name)
        self.assertEqual([], Blueprint.from_dict(
            {**json.loads(bp.to_json()), "contracts": []}).contracts)
