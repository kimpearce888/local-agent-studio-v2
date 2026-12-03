import shutil
import tempfile
import unittest
from pathlib import Path

from studio.runner import (
    CheckOutcome,
    TrustedRunner,
    count_node,
    count_pytest,
    count_unittest,
    detect_hardcoded_expected,
    file_hash,
    hash_tree,
    trim_failure_output,
)
from studio.sandbox import Sandbox, SandboxPaths


class TestCounting(unittest.TestCase):
    def test_pytest_counts(self):
        output = "3 failed, 7 passed in 0.12s"
        passed, failed = count_pytest(output)
        self.assertEqual(7, passed)
        self.assertEqual(3, failed)

    def test_pytest_errors_count_as_failed(self):
        passed, failed = count_pytest("2 passed, 1 error in 0.2s")
        self.assertEqual(2, passed)
        self.assertEqual(1, failed)

    def test_unittest_counts(self):
        output = "Ran 5 tests\n\nFAILED (failures=2)"
        passed, failed = count_unittest(output)
        self.assertEqual(3, passed)
        self.assertEqual(2, failed)


class TestHardcoded(unittest.TestCase):
    def test_exact_values_flagged(self):
        checks = 'assert greet() == "hello world"\nassert farewell() == "goodbye now"'
        code = 'def greet():\n    return "hello world"\n\ndef farewell():\n    return "goodbye now"\n'
        self.assertTrue(detect_hardcoded_expected(checks, code))

    def test_normal_code_not_flagged(self):
        checks = 'assert add(1, 2) == 3'
        code = "def add(a, b):\n    return a + b\n"
        self.assertFalse(detect_hardcoded_expected(checks, code))

    def test_one_shared_literal_is_not_flagged(self):
        checks = 'assert save_order({}) == "saved"'
        code = 'def save_order(order):\n    return "saved"\n'
        self.assertFalse(detect_hardcoded_expected(checks, code))


class TestTrimming(unittest.TestCase):
    def test_long_output_trimmed_with_head_and_tail(self):
        text = "\n".join(f"line {i}" for i in range(200))
        trimmed = trim_failure_output(text)
        self.assertIn("line 0", trimmed)
        self.assertIn("line 199", trimmed)
        self.assertIn("shortened", trimmed)


class TestTrustedRunner(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        # A real check folder with two unittest files that both pass.
        (self.root / "tests_check").mkdir()
        (self.root / "tests_check" / "test_a.py").write_text(
            "import unittest\n\n"
            "class TestA(unittest.TestCase):\n"
            "    def test_one(self):\n"
            "        self.assertEqual(1, 1)\n\n"
            "    def test_two(self):\n"
            "        self.assertEqual(2, 2)\n"
        )
        (self.root / "tests_check" / "test_b.py").write_text(
            "import unittest\n\n"
            "class TestB(unittest.TestCase):\n"
            "    def test_three(self):\n"
            "        self.assertEqual(3, 3)\n"
        )
        files = ["tests_check/test_a.py", "tests_check/test_b.py"]
        self.files = files
        self.hashes = hash_tree(self.root, files)
        paths = SandboxPaths(readable=[str(self.root)], writable=[str(self.root)], network=False)
        self.runner = TrustedRunner(self.root, Sandbox(paths))

    def tearDown(self):
        self.tmp.cleanup()

    def run_cmd(self):
        return self.runner.run_checks(
            self.files,
            ["python3", "-m", "unittest", "discover", "-s", "tests_check", "-v"],
            "unittest",
            3,
            self.hashes,
        )

    def test_all_checks_run_and_pass(self):
        outcome = self.run_cmd()
        self.assertEqual(3, outcome.ran)
        self.assertEqual(3, outcome.passed)
        self.assertTrue(outcome.counts_as_passed)

    def test_fewer_checks_than_expected_counts_failed(self):
        """T-03/AC-11: a run with fewer checks than expected counts as failed."""
        outcome = self.runner.run_checks(
            self.files,
            ["python3", "-m", "unittest", "discover", "-s", "tests_check", "-v"],
            "unittest",
            10,  # expected 10, only 3 exist
            self.hashes,
        )
        self.assertFalse(outcome.counts_as_passed)
        self.assertTrue(any("only 3 of 10" in r for r in outcome.reasons))

    def test_tampered_check_files_refused(self):
        """T-02/AC-10: changed check files are caught before anything runs."""
        tampered = dict(self.hashes)
        tampered["tests_check/test_a.py"] = "0" * 64
        outcome = self.runner.run_checks(
            self.files,
            ["python3", "-m", "unittest", "discover", "-s", "tests_check", "-v"],
            "unittest",
            3,
            tampered,
        )
        self.assertFalse(outcome.hashes_ok)
        self.assertFalse(outcome.counts_as_passed)
        self.assertIn("changed", outcome.reasons[0])

    def test_changed_during_run_caught(self):
        # A check file mutates between hashing and the after-run check.
        (self.root / "tests_check" / "test_b.py").write_text(
            "import unittest\n\n"
            "class TestB(unittest.TestCase):\n"
            "    def test_three(self):\n"
            "        self.assertEqual(9, 3)\n"
        )
        outcome = self.run_cmd()
        self.assertFalse(outcome.counts_as_passed)

    def test_failing_checks_reported(self):
        (self.root / "tests_check" / "test_b.py").write_text(
            "import unittest\n\n"
            "class TestB(unittest.TestCase):\n"
            "    def test_three(self):\n"
            "        self.assertEqual(9, 3)\n"
        )
        hashes = hash_tree(self.root, self.files)
        outcome = self.runner.run_checks(
            self.files,
            ["python3", "-m", "unittest", "discover", "-s", "tests_check", "-v"],
            "unittest",
            3,
            hashes,
        )
        self.assertEqual(1, outcome.failed)
        self.assertFalse(outcome.counts_as_passed)


class TestCountNode(unittest.TestCase):
    """The node stacks are counted by their own output shape (T-07)."""

    def test_tap_form(self):
        output = (
            "TAP version 13\n"
            "ok 1 - saves an order\n"
            "not ok 2 - refuses an empty order\n"
            "# tests 2\n# pass 1\n# fail 1\n"
        )
        self.assertEqual((1, 1), count_node(output))

    def test_spec_reporter_form(self):
        output = (
            "ℹ tests 3\nℹ suites 0\nℹ pass 3\nℹ fail 0\nℹ cancelled 0\n"
        )
        self.assertEqual((3, 0), count_node(output))

    def test_unrecognised_output_counts_zero(self):
        self.assertEqual((0, 0), count_node("nothing to count here"))


if __name__ == "__main__":
    unittest.main()


class TestSkippedChecks(unittest.TestCase):
    """T-04: skipped or expected-to-fail checks count as failures unless
    the Tester declared them."""

    def test_count_skipped_reads_the_summaries(self):
        from studio.runner import count_skipped
        self.assertEqual(2, count_skipped("3 passed, 2 skipped in 0.1s"))
        self.assertEqual(1, count_skipped("4 passed, 1 xfailed in 0.1s"))
        self.assertEqual(3, count_skipped("# todo 3\n# pass 9"))
        self.assertEqual(0, count_skipped("All checks passed."))

    def test_a_skipped_check_blocks_the_pass(self):
        """A run with an undeclared skip does not count as passing."""
        import tempfile
        from studio.runner import TrustedRunner
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        check = root / "tests_check" / "test_x.py"
        check.parent.mkdir(parents=True)
        check.write_text("import unittest\n\n"
                         "class TestX(unittest.TestCase):\n"
                         "    def test_skips(self):\n"
                         "        self.skipTest('not today')\n")
        runner = TrustedRunner(root)
        outcome = runner.run_checks(
            ["tests_check/test_x.py"], ["python3", "-m", "unittest",
                                        "discover", "-s", "tests_check", "-v"],
            "unittest", 1, {}, declared_skips=0)
        self.assertFalse(outcome.counts_as_passed)
        self.assertTrue(any("skipped" in reason for reason in outcome.reasons))
        # declared: the same run passes
        outcome = runner.run_checks(
            ["tests_check/test_x.py"], ["python3", "-m", "unittest",
                                        "discover", "-s", "tests_check", "-v"],
            "unittest", 1, {}, declared_skips=1)
        self.assertTrue(outcome.counts_as_passed)
