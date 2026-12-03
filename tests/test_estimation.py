"""Tests for the estimator's calibration (spec 6.24, ENG-9).

The defaults are honest assumptions; the benchmark derivation may only
claim the fields it actually measures. Nothing here invents hardware
numbers: every fixture value is a recorded stand-in for a real run.
"""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
from studio.estimation import (
    Calibration,
    calibrate_from_benchmark,
    default_calibration,
    piece_estimate,
    plain_range,
    project_estimate,
)


def _fixture_result(words_per_second=31.4, checks_seconds=48.0,
                    checks_passed=True):
    """A benchmark result shaped like the harness produces, with the
    measured numbers written down as fixture data, not invented live."""
    from studio.benchmark import BenchmarkResult, StageResult

    return BenchmarkResult(
        entry_id="bench-q4", model_file="bench-q4.gguf", sha256="ab12",
        date="2026-11-30", app_version="1.9.0",
        stages=[
            StageResult("blueprint", True, 3.2, "clean").__dict__,
            StageResult("checks_written", checks_passed, checks_seconds,
                        "checks registered first").__dict__,
            StageResult("pieces_built", True, 210.0, "2 of 2 accepted").__dict__,
            StageResult("edit_format", True, 61.0, "whole files").__dict__,
        ],
        words_per_second=words_per_second,
        minutes_taken=5.4,
    )


class TestCalibrationDefaults(unittest.TestCase):
    def test_fallback_assumptions_when_no_benchmark_ran(self):
        """With no calibration file the plain assumptions ship, honestly
        unmarked as measured."""
        cal = default_calibration(
            shipped_path=Path("/nonexistent/calibration.json"))
        self.assertEqual("default", cal.source)
        self.assertEqual([], cal.measured)
        self.assertEqual(200.0, cal.reading_wps)
        self.assertEqual(10.0, cal.writing_wps)
        self.assertEqual(20.0, cal.check_seconds)
        self.assertEqual(1.6, cal.attempts_factor)
        self.assertEqual(400, cal.expected_words)
        self.assertEqual(2_000, cal.packet_overhead_tokens)

    def test_the_shipped_file_wins_when_present(self):
        """The shipped calibration carries the real run's measured speed
        and names the run it came from; assumptions stay unclaimed."""
        cal = default_calibration()
        if not (ROOT / "studio" / "data" / "calibration.json").exists():
            self.skipTest("no benchmark has run on this tree yet")
        self.assertIn("benchmark", cal.source)
        self.assertIn("writing_wps", cal.measured)
        self.assertEqual(200.0, cal.reading_wps)  # not measured, stays put
        self.assertGreater(cal.writing_wps, 0.0)

    def test_fallback_reproduces_the_old_numbers(self):
        """The fallback calibration's own numbers reproduce the documented
        example; a measured calibration legitimately moves the estimate."""
        fallback = default_calibration(
            shipped_path=Path("/nonexistent/calibration.json"))
        low, high = piece_estimate(
            9_000, fallback.reading_wps, fallback.writing_wps,
            check_seconds=fallback.check_seconds,
            expected_words=fallback.expected_words,
            attempts_factor=fallback.attempts_factor)
        cal_low, cal_high = piece_estimate(9_000, 200.0, 10.0)
        self.assertEqual((low, high), (cal_low, cal_high))


class TestCalibrateFromBenchmark(unittest.TestCase):
    def test_measured_fields_are_claimed_and_named(self):
        cal = calibrate_from_benchmark(_fixture_result(), piece_count=3)
        self.assertEqual(31.4, cal.writing_wps)
        self.assertEqual(16.0, cal.check_seconds)  # 48.0 over 3 pieces
        self.assertIn("writing_wps", cal.measured)
        self.assertIn("check_seconds", cal.measured)
        # what the benchmark does not measure stays an honest default
        self.assertEqual(200.0, cal.reading_wps)
        self.assertEqual(1.6, cal.attempts_factor)
        self.assertNotIn("reading_wps", cal.measured)
        self.assertIn("benchmark 2026-11-30", cal.source)

    def test_no_piece_count_keeps_check_seconds_default(self):
        cal = calibrate_from_benchmark(_fixture_result())
        self.assertEqual(20.0, cal.check_seconds)
        self.assertNotIn("check_seconds", cal.measured)

    def test_failed_or_unmeasured_stages_claim_nothing(self):
        cal = calibrate_from_benchmark(
            _fixture_result(checks_passed=False), piece_count=3)
        self.assertNotIn("check_seconds", cal.measured)
        cal = calibrate_from_benchmark(_fixture_result(words_per_second=0.0))
        self.assertEqual(10.0, cal.writing_wps)
        self.assertNotIn("writing_wps", cal.measured)

    def test_json_round_trip(self):
        cal = calibrate_from_benchmark(_fixture_result(), piece_count=2)
        data = json.loads(json.dumps(cal.to_dict()))
        back = Calibration.from_dict(data)
        self.assertEqual(cal, back)

    def test_from_dict_ignores_unknown_fields(self):
        back = Calibration.from_dict({"writing_wps": 22.5, "no_such": 1})
        self.assertEqual(22.5, back.writing_wps)
        self.assertFalse(hasattr(back, "no_such"))


class TestEstimatesUseCalibration(unittest.TestCase):
    def test_a_faster_model_shortens_the_estimate(self):
        tokens = [8_000, 9_500, 7_200]
        base_low, base_high = project_estimate(tokens, 200.0, 10.0)
        fast_low, fast_high = project_estimate(tokens, 200.0, 31.4)
        self.assertLess(fast_high, base_high)
        # faster writing shortens both ends; the unchanged reading speed
        # keeps the low end from falling as far as the high end does
        self.assertLess(fast_low, base_low)
        self.assertGreater(base_high - base_low, fast_high - fast_low)

    def test_ranges_always_say_estimate(self):
        text = plain_range(90, 240)
        self.assertIn("estimate", text)
        self.assertIn("about", text)


if __name__ == "__main__":
    unittest.main()
