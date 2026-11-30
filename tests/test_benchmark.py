"""Tests for the benchmark harness: structure, honesty, catalog shape.

The scripted engine proves the harness's pass/fail logic and the
`build_tests` shape the catalog gate validates - no real speed is ever
invented here; real numbers come from the benchmark machine.
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))  # test modules import siblings top-level

from fakes import ScriptedEngine  # noqa: E402
from test_build import (  # noqa: E402
    BUILDER_NOTE,
    BUILDER_TOOL_CALL,
    TESTER_REPLY,
    make_blueprint,
)

from studio.benchmark import (  # noqa: E402
    REQUIRED_STAGES,
    measure_speed,
    run_benchmark,
    run_build_stages,
)
from studio.catalog import CatalogEntry  # noqa: E402

ENTRY = {
    "id": "bench-q4",
    "name": "Bench Model",
    "file_name": "bench-q4.gguf",
    "sha256": "b" * 64,
}


class TestMeasureSpeed(unittest.TestCase):
    def test_median_of_rounds(self):
        # Three rounds of the same scripted generation: five words per round.
        engine = ScriptedEngine(["one two three four five"] * 3)
        wps = measure_speed(engine, "mock", rounds=3)
        self.assertGreater(wps, 0.0)  # measured, not assumed

    def test_no_measurements_is_honest_zero(self):
        engine = ScriptedEngine([])  # never finishes a round
        self.assertEqual(0.0, measure_speed(engine, "mock", rounds=2))


class TestBuildStages(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def _stages(self, replies):
        return run_build_stages(
            ScriptedEngine(replies), "mock", self.root,
            blueprint=make_blueprint(),
            checks_command=["python3", "-m", "unittest", "discover",
                            "-s", "tests_check", "-v"],
            check_counter="unittest",
            build_command=["python3", "-m", "compileall", "-q", "app"],
        )

    def test_full_build_passes_all_stages(self):
        stages = self._stages([TESTER_REPLY, BUILDER_TOOL_CALL, BUILDER_NOTE])
        by_stage = {s.stage: s for s in stages}
        self.assertEqual(set(REQUIRED_STAGES), set(by_stage))
        for stage in REQUIRED_STAGES:
            self.assertTrue(by_stage[stage].passed,
                            f"{stage} failed: {by_stage[stage].note}")
            self.assertGreaterEqual(by_stage[stage].seconds, 0.0)

    def test_failed_build_fails_the_stages_honestly(self):
        # The tester never writes checks: checks_written and the rest fail.
        stages = self._stages(["{}"])
        by_stage = {s.stage: s for s in stages}
        self.assertTrue(by_stage["blueprint"].passed)
        self.assertFalse(by_stage["checks_written"].passed)
        self.assertFalse(by_stage["pieces_built"].passed)


class TestRunBenchmark(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def test_result_shape_and_catalog_block(self):
        result = run_benchmark(
            ENTRY, ScriptedEngine([TESTER_REPLY, BUILDER_TOOL_CALL, BUILDER_NOTE]),
            self.root, blueprint=make_blueprint(), rounds=1, date="2026-11-30",
            app_version="test",
            checks_command=["python3", "-m", "unittest", "discover",
                            "-s", "tests_check", "-v"],
            check_counter="unittest",
            build_command=["python3", "-m", "compileall", "-q", "app"],
        )
        self.assertEqual("bench-q4", result.entry_id)
        self.assertEqual("2026-11-30", result.date)
        self.assertTrue(result.app_version)
        self.assertGreaterEqual(result.words_per_second, 0.0)
        block = result.catalog_block()
        self.assertEqual(set(REQUIRED_STAGES), set(block))
        for stage in REQUIRED_STAGES:
            self.assertTrue(block[stage]["pass"], stage)
            self.assertEqual("2026-11-30", block[stage]["date"])
            self.assertTrue(block[stage]["version"])
        # The block is exactly what the catalog gate validates (spec 6.3).
        entry = CatalogEntry(
            id="bench-q4", name="Bench Model", tier="Balanced",
            good_for="everyday scripts",
            programming_languages=["Python"], languages=["English"],
            file_name="bench-q4.gguf",
            size_bytes=1, sha256="b" * 64, source_url="http://localhost/x",
            window_tokens=24_000, licence_name="MIT",
            licence_plain="Open licence; keep the notice.",
            build_tests=block,
        )
        self.assertTrue(entry.tested())
        # JSON-serialisable, so the benchmark machine can persist it.
        json.dumps(result.to_dict())


if __name__ == "__main__":
    unittest.main()
