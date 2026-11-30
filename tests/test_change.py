"""Tests for the change layer: candidates, change plans, closure, the
fix-first check, opening an existing project, and the bring-in flow."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from fakes import ScriptedEngine  # noqa: E402

from studio.change import (  # noqa: E402
    bring_in,
    candidates,
    closure,
    diff_summary,
    fix_first_check,
    ledger_candidates,
    open_existing,
    plan_change,
    ChangePlan,
)
from studio.codemap import CodeMap  # noqa: E402


def plan_reply(data: dict) -> str:
    return json.dumps(data)


class TestCandidates(unittest.TestCase):
    def test_files_rank_by_the_request(self):
        code_map = CodeMap()
        code_map.hashes = {"app/orders.py": "a", "app/ui.py": "b",
                           "app/orders_summary.py": "c"}
        cand = candidates("Change the orders weekly summary", code_map)
        self.assertIn("app/orders.py", cand["files"])
        self.assertIn("app/orders_summary.py", cand["files"])
        self.assertLess(cand["files"].index("app/orders.py"),
                        cand["files"].index("app/ui.py"))

    def test_ledger_candidates_rank_by_the_request(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / ".studio").mkdir()
            (folder / ".studio" / "ledger.json").write_text(json.dumps({
                "c1": {"signature": {"name": "weekly_orders_summary"},
                       "file": "app/orders.py", "piece": "k1"},
                "c2": {"signature": {"name": "render_button"},
                       "file": "app/ui.py", "piece": "k2"},
            }))
            picked = ledger_candidates("fix the weekly orders summary", folder)
            self.assertEqual("c1", picked[0]["id"])
            self.assertEqual("k1", picked[0]["piece"])


PLAN_OK = {
    "pieces_to_change": ["k1"],
    "new_pieces": [{"title": "Faster summary", "purpose": "compute weekly",
                    "files": ["app/orders.py"]}],
    "contracts_changed": [],
    "contracts_new": ["c9"],
    "checks_to_add": ["the weekly summary keeps the same totals"],
}


class TestPlanChange(unittest.TestCase):
    def _cand(self):
        return {"files": ["app/orders.py"],
                "contracts": [{"id": "c1", "piece": "k1", "file": "app/orders.py",
                               "signature": {"name": "weekly_orders_summary"}}]}

    def test_a_readable_plan_passes(self):
        engine = ScriptedEngine([plan_reply(PLAN_OK)])
        plan = plan_change(engine, "Improve the weekly summary", "add", self._cand())
        self.assertTrue(plan.clean(), plan.problems)
        self.assertEqual(["k1"], plan.pieces_to_change)
        self.assertEqual(1, len(plan.new_pieces))

    def test_a_fix_needs_its_failing_check(self):
        data = dict(PLAN_OK, checks_to_add=[])
        engine = ScriptedEngine([plan_reply(data)])
        plan = plan_change(engine, "Fix the wrong totals", "fix", self._cand())
        self.assertFalse(plan.clean())
        self.assertTrue(any("failing check first" in p for p in plan.problems))

    def test_an_improvement_needs_a_measured_goal(self):
        data = dict(PLAN_OK, checks_to_add=[])
        engine = ScriptedEngine([plan_reply(data)])
        plan = plan_change(engine, "Make it faster", "improve", self._cand())
        self.assertFalse(plan.clean())
        self.assertTrue(any("states its goal" in p for p in plan.problems))

    def test_unreadable_replies_are_a_problem_not_a_crash(self):
        engine = ScriptedEngine(["garbage {", "", "not json at all"])
        plan = plan_change(engine, "Add a report", "add", self._cand())
        self.assertFalse(plan.clean())
        self.assertTrue(any("could not be read" in p for p in plan.problems))

    def test_unknown_pieces_are_flagged(self):
        data = dict(PLAN_OK, pieces_to_change=["k99"])
        engine = ScriptedEngine([plan_reply(data)])
        plan = plan_change(engine, "Change orders", "add", self._cand())
        self.assertFalse(plan.clean())
        self.assertTrue(any("not in the project's contracts" in p
                            for p in plan.problems))


class TestClosure(unittest.TestCase):
    def test_dependents_rebuild_and_covered_checks_run(self):
        plan = ChangePlan(kind="add", request="Improve the summary",
                          pieces_to_change=["k1"], contracts_changed=["c9"])
        ledger = {
            "c1": {"piece": "k1"},
            "c9": {"piece": "k5"},   # c9 changed by the plan: k5 rebuilds
            "c3": {"piece": "k5"},   # k5's other contract changes with it
        }
        checks = [{"id": "x1", "covers": ["k1"]},
                  {"id": "x2", "covers": ["k3"]},
                  {"id": "x3", "covers": ["k5"]}]
        plan = closure(plan, ledger, checks)
        self.assertIn("k5", plan.rebuild)
        self.assertIn("c3", plan.contracts_changed)
        self.assertEqual(["x1", "x3"], plan.checks_to_run)

    def test_summary_line_counts(self):
        plan = ChangePlan(kind="add", request="Improve", pieces_to_change=["k1"],
                          rebuild=["k5"], checks_to_add=["one", "two"])
        line = plan.summary_line("About 10 to 15 minutes")
        self.assertIn("2 pieces", line)
        self.assertIn("add 2 checks", line)
        self.assertIn("About 10 to 15 minutes (estimate)", line)

    def test_fix_first_check_names_the_order(self):
        plan = ChangePlan(kind="fix", request="Fix totals",
                          checks_to_add=["the totals match the week's orders"])
        self.assertIn("written first", fix_first_check(plan))


class TestOpenExisting(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def _git(self, *args):
        subprocess.run(["git", "-C", str(self.folder), "-c",
                        "user.name=t", "-c", "user.email=t@t", *args],
                       check=True, capture_output=True)

    def _project(self):
        (self.folder / "pyproject.toml").write_text("[project]\nname = 'x'\n")
        (self.folder / "tests").mkdir()
        (self.folder / "tests" / "test_ok.py").write_text(
            "import unittest\n\n\nclass TOk(unittest.TestCase):\n"
            "    def test_ok(self):\n        self.assertTrue(True)\n"
        )
        self._git("init", "-b", "main")
        self._git("add", "-A")
        self._git("commit", "-m", "the person's project")

    def test_language_baseline_branch(self):
        self._project()
        report = open_existing(self.folder)
        self.assertEqual("Python", report["language"])
        self.assertEqual([], report["problems"])
        self.assertEqual("local-agent-studio-work", report["branch"])
        self.assertGreaterEqual(report["baseline"]["passed"], 1)
        self.assertTrue((self.folder / ".studio" / "existing_project.json").exists())
        # The work branch exists; the person's branch is untouched.
        head = subprocess.run(["git", "-C", str(self.folder), "branch",
                               "--show-current"],
                              capture_output=True, text=True).stdout.strip()
        self.assertEqual("main", head)

    def test_no_manifest_is_honest(self):
        (self.folder / "readme.txt").write_text("not a project")
        report = open_existing(self.folder)
        self.assertEqual("", report["language"])
        self.assertTrue(any("No project manifest" in p for p in report["problems"]))
        self.assertTrue(report["baseline"]["not_run"])


class TestBringIn(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self._git = lambda *a: subprocess.run(
            ["git", "-C", str(self.folder), "-c", "user.name=t",
             "-c", "user.email=t@t", *a], check=True, capture_output=True)

    def test_selected_files_move_and_nothing_else(self):
        (self.folder / "app.py").write_text("print('base')\n")
        self._git("init", "-b", "main")
        self._git("add", "-A")
        self._git("commit", "-m", "base")
        # The work branch changes two files.
        self._git("checkout", "-b", "local-agent-studio-work")
        (self.folder / "app.py").write_text("print('changed')\n")
        (self.folder / "new.txt").write_text("from the studio\n")
        self._git("add", "-A")
        self._git("commit", "-m", "the studio's work")
        self._git("checkout", "main")
        self.assertIn(diff_summary(self.folder), (["app.py", "new.txt"],
                                                  ["new.txt", "app.py"]))
        # Bring in only the new file.
        result = bring_in(self.folder, ["new.txt"])
        self.assertEqual(["new.txt"], result["brought"])
        self.assertTrue((self.folder / "new.txt").exists())
        self.assertEqual("print('base')\n", (self.folder / "app.py").read_text())
        # Leave it: nothing moves.
        (self.folder / "new.txt").unlink()
        self._git("checkout", "local-agent-studio-work")
        self._git("checkout", "main")
        result = bring_in(self.folder, [])
        self.assertEqual([], result["brought"])

    def test_no_history_is_a_problem_not_a_crash(self):
        result = bring_in(self.folder, ["x"])
        self.assertEqual([], result["brought"])
        self.assertTrue(result["problem"])


if __name__ == "__main__":
    unittest.main()
