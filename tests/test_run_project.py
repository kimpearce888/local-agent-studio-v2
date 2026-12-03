"""Tests for running a finished project (CODE-4, SAF-8, AC-28): the
stack's own run command, sandboxed, with the internet off by default and
the switch turning it on - and the honest note when a kernel cannot
enforce the switch."""

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from studio.run_project import open_in_browser, run_project
from studio.stacks import STACKS


class FakeResult:
    def __init__(self, protection):
        self.returncode = 0
        self.stdout = ""
        self.stderr = ""
        self.duration = 0.1
        self.protection = protection


class FakeSandbox:
    def __init__(self, protection="Full"):
        self.protection = protection
        self.specs = []

    def run(self, spec, root):
        self.specs.append(spec)
        return FakeResult(self.protection)


class TestRunProject(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def test_runs_the_stack_runbook_internet_off_by_default(self):
        sandbox = FakeSandbox("Full")
        outcome = run_project(self.tmp, STACKS["website-static"],
                              sandbox_factory=lambda: sandbox)
        self.assertEqual(["python", "-m", "http.server", "8000"], outcome.argv)
        self.assertEqual(1, len(sandbox.specs))
        spec = sandbox.specs[0]
        self.assertFalse(spec.network)
        self.assertEqual("run", spec.command_class)
        self.assertEqual(8000, outcome.port)
        self.assertEqual("http://127.0.0.1:8000", outcome.url())
        self.assertIn("internet was off", outcome.network_note)

    def test_the_switch_turns_the_internet_on(self):
        sandbox = FakeSandbox("Full")
        outcome = run_project(self.tmp, STACKS["website-static"],
                              allow_network=True, sandbox_factory=lambda: sandbox)
        self.assertTrue(sandbox.specs[0].network)
        self.assertIn("you switched it on", outcome.network_note)

    def test_older_kernels_get_the_honest_note(self):
        """On a kernel without Landlock network scoping the switch cannot
        be enforced, and the result says so in plain words (ADR-0003)."""
        sandbox = FakeSandbox("Basic")
        outcome = run_project(self.tmp, STACKS["website-python"],
                              sandbox_factory=lambda: sandbox)
        self.assertEqual("Basic", outcome.protection)
        self.assertIn("newer kernel", outcome.network_note)
        self.assertIn("could not be", outcome.network_note)

    def test_open_in_browser_is_argv_only(self):
        calls = []
        self.assertTrue(open_in_browser(
            "http://127.0.0.1:8000", opener=lambda argv: calls.append(argv)))
        self.assertEqual([["xdg-open", "http://127.0.0.1:8000"]], calls)
        self.assertFalse(open_in_browser(""))


if __name__ == "__main__":
    unittest.main()
