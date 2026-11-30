import tempfile
import unittest
from pathlib import Path

from studio.codemap import build_map, extract_python, rank, render
from studio.tokens import TokenCounter


def write_project(root: Path):
    (root / "app").mkdir()
    (root / "app" / "__init__.py").write_text("")
    (root / "app" / "models.py").write_text(
        '"""Data shapes."""\n\n\nclass Order:\n    """An order."""\n\n'
        "    def total(self):\n        return 0\n"
    )
    (root / "app" / "service.py").write_text(
        "from app.models import Order\n\n\ndef place_order(items):\n"
        '    """Place an order."""\n    return Order()\n\n\ndef cancel(order):\n'
        "    return None\n"
    )
    (root / "app" / "screen.py").write_text(
        "from app.service import place_order\n\n\ndef render():\n    return 0\n"
    )


class TestExtraction(unittest.TestCase):
    def test_python_symbols_and_references(self):
        symbols, refs = extract_python(
            "from app.models import Order\n\ndef place():\n    pass\n", "a.py"
        )
        self.assertEqual(1, len(symbols))
        self.assertEqual("place", symbols[0].name)
        self.assertIn("app.models", refs)


class TestBuildMap(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        write_project(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_map_finds_files_and_edges(self):
        code_map = build_map(self.root)
        self.assertIn("app/service.py", code_map.hashes)
        self.assertIn("app/screen.py", code_map.edges)
        self.assertIn("app/service.py", code_map.edges["app/screen.py"])

    def test_rank_seeds_the_files_in_play(self):
        code_map = build_map(self.root)
        scores = rank(code_map, ["app/screen.py"])
        # screen.py's dependency service.py should rank above an unrelated file.
        self.assertGreater(scores["app/service.py"], scores["app/models.py"])

    def test_render_fits_budget(self):
        code_map = build_map(self.root)
        counter = TokenCounter()
        text = render(code_map, 60, ["app/screen.py"], counter)
        self.assertGreaterEqual(counter.count(text), 1)
        self.assertLessEqual(counter.count(text), 60)

    def test_incremental_only_changed_reparsed(self):
        first = build_map(self.root)
        # Touch nothing: the second build reuses every hash and symbol.
        second = build_map(self.root, previous=first)
        self.assertEqual(first.hashes, second.hashes)
        self.assertEqual(len(first.symbols), len(second.symbols))
        # Change one file: its hash changes, others stay.
        (self.root / "app" / "screen.py").write_text("def render():\n    return 1\n")
        third = build_map(self.root, previous=second)
        self.assertNotEqual(second.hashes["app/screen.py"], third.hashes["app/screen.py"])
        self.assertEqual(second.hashes["app/service.py"], third.hashes["app/service.py"])

    def test_hidden_and_cache_dirs_skipped(self):
        (self.root / ".git").mkdir()
        (self.root / ".git" / "config.py").write_text("def x():\n    pass\n")
        (self.root / "__pycache__").mkdir()
        (self.root / "__pycache__" / "junk.py").write_text("def y():\n    pass\n")
        code_map = build_map(self.root)
        self.assertNotIn(".git/config.py", code_map.hashes)
        self.assertNotIn("__pycache__/junk.py", code_map.hashes)


if __name__ == "__main__":
    unittest.main()
