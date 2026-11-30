import itertools
import unittest

from studio.blueprint.model import Blueprint, Criterion
from studio.estimation import piece_estimate, plain_range, project_estimate
from studio.results import build_report, chip_for, criterion_status

_counter = itertools.count(1)


def criterion(text="When I add an order, it appears", status="not_checked", reason=""):
    return Criterion(id=f"a{next(_counter)}", text=text, status=status, reason=reason)


class TestChip(unittest.TestCase):
    def test_built_only_when_everything_passed(self):
        good = [criterion(status="passed")]
        self.assertEqual("Built", chip_for(good))

    def test_not_finished_on_any_failed(self):
        criteria = [criterion(status="passed"), criterion(status="failed")]
        self.assertEqual("Not finished", chip_for(criteria))

    def test_things_to_check_on_not_checked(self):
        criteria = [criterion(status="passed"), criterion(status="not_checked", reason="no way to check")]
        self.assertEqual("Built, with things to check", chip_for(criteria))

    def test_stopped_is_never_built(self):
        self.assertEqual("Not finished", chip_for([criterion(status="passed")], stopped=True))

    def test_empty_criteria_is_never_built(self):
        self.assertEqual("Not finished", chip_for([]))


class TestCriterionStatus(unittest.TestCase):
    def test_passed_only_when_all_covering_checks_ran(self):
        status, _ = criterion_status(
            ["a1"],
            [{"covers": ["k1", "a1"], "ran": 3, "failed": 0, "file": "t.py"}],
            {"t.py": 3},
        )
        self.assertEqual("passed", status)

    def test_failed_when_any_covering_check_failed(self):
        status, reason = criterion_status(
            ["a1"],
            [{"covers": ["k1", "a1"], "ran": 3, "failed": 1, "file": "t.py"}],
            {"t.py": 3},
        )
        self.assertEqual("failed", status)

    def test_incomplete_run_is_never_passed(self):
        status, reason = criterion_status(
            ["a1"],
            [{"covers": ["k1", "a1"], "ran": 2, "failed": 0, "file": "t.py"}],
            {"t.py": 3},
        )
        self.assertEqual("not_checked", status)
        self.assertIn("did not run completely", reason)

    def test_no_check_is_not_checked_with_reason(self):
        status, reason = criterion_status(["a1"], [], {})
        self.assertEqual("not_checked", status)
        self.assertTrue(reason)


class TestReport(unittest.TestCase):
    def test_report_shape_and_honesty(self):
        bp = Blueprint(id="b", name="n", request="r", created="t", stack="python-tool")
        bp.criteria = [
            Criterion(id="a1", text="Orders appear", status="passed"),
            Criterion(id="a2", text="Phone layout", status="not_checked", reason="no way to check"),
        ]
        report = build_report(
            bp.criteria,
            gates=[{"gate": "builds_and_starts", "status": "passed"}],
            assumptions=["The shop sells in one currency"],
            not_checked_items=["How it looks on a phone"],
            problems=[],
            run_instructions="Run the app from its folder.",
        )
        self.assertEqual("Built, with things to check", report.chip)
        self.assertIn("attention", report.headline)
        self.assertEqual(2, len(report.criteria))
        self.assertIn("1 passed · 0 failed · 1 not checked", report.checked_summary)
        self.assertIn("How it looks on a phone", report.not_checked)
        # The app never shows a token count anywhere (spec 3.2).
        for text in report.not_checked + [report.headline, report.checked_summary]:
            self.assertNotIn("token", text.lower())


class TestEstimates(unittest.TestCase):
    def test_piece_estimate_is_a_range(self):
        low, high = piece_estimate(4000, reading_wps=200, writing_wps=10)
        self.assertGreater(high, low)
        self.assertGreaterEqual(low, 10)

    def test_zero_speeds_do_not_divide_by_zero(self):
        low, high = piece_estimate(1000, reading_wps=0, writing_wps=0)
        self.assertGreater(low, 0)

    def test_project_adds_assembly(self):
        pieces = [4000, 4000, 4000]
        low, high = project_estimate(pieces, 200, 10)
        self.assertGreater(high, low)

    def test_plain_range_never_shows_tokens(self):
        text = plain_range(120, 180)
        self.assertIn("estimate", text)
        self.assertNotIn("token", text)


if __name__ == "__main__":
    unittest.main()
