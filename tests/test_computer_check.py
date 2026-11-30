import unittest

from studio.catalog import CatalogEntry, cache_gb, fit_label, load_catalog, memory_needed_gb, recommend
from studio.computer_check import (
    ComputerSummary,
    detect_landlock,
    protection_level,
    read_memory,
    run_check,
)


def entry(size_gb=8.0, tier="Balanced", sha="aa", **kwargs):
    return CatalogEntry(
        id="m1",
        name="A model for building software",
        tier=tier,
        good_for="planning and writing code",
        programming_languages=["Python", "JavaScript"],
        languages=["English"],
        file_name="model.gguf",
        size_bytes=int(size_gb * 1024**3),
        sha256=sha,
        source_url="https://example.com/model.gguf",
        window_tokens=32_000,
        licence_name="MIT",
        licence_plain="Free to use, including for work",
        **kwargs,
    )


def tested_entry(**kwargs):
    return entry(
        build_tests={
            "blueprint": {"pass": True},
            "checks_written": {"pass": True},
            "pieces_built": {"pass": True},
            "edit_format": {"pass": True},
        },
        **kwargs,
    )


class TestComputerCheck(unittest.TestCase):
    def fake_memory(self):
        return 16.0, 10.0

    def test_tiers(self):
        small = run_check(memory_reader=lambda: (4.0, 2.5), test_load_wps=0)
        self.assertEqual("Lite", small.tier)
        mid = run_check(memory_reader=lambda: (16.0, 10.0), test_load_wps=0)
        self.assertEqual("Standard", mid.tier)
        big = run_check(memory_reader=lambda: (32.0, 20.0), test_load_wps=0)
        self.assertEqual("Plus", big.tier)

    def test_caps_by_tier(self):
        big = run_check(memory_reader=lambda: (32.0, 20.0), test_load_wps=0)
        self.assertEqual(32_000, big.working_space_cap)
        lite = run_check(memory_reader=lambda: (4.0, 2.0), test_load_wps=0)
        self.assertEqual(16_000, lite.working_space_cap)

    def test_cache_never_4bit(self):
        lite = run_check(memory_reader=lambda: (4.0, 2.0), test_load_wps=0)
        self.assertIn(lite.cache_bits, (8, 16))
        self.assertNotEqual(4, lite.cache_bits)

    def test_protection_levels(self):
        self.assertEqual("Full", protection_level(1, True, True))
        self.assertEqual("Partial", protection_level(1, True, False))
        self.assertEqual("Basic", protection_level(0, False, False))

    def test_landlock_detect_is_honest(self):
        abi = detect_landlock()
        self.assertIsInstance(abi, int)
        self.assertGreaterEqual(abi, 0)

    def test_verdict_is_plain(self):
        summary = run_check(memory_reader=lambda: (32.0, 20.0), test_load_wps=0)
        self.assertIn("works well", summary.verdict())
        self.assertTrue(summary.protection_line())

    def test_graphics_report(self):
        summary = run_check(
            memory_reader=lambda: (32.0, 20.0),
            vulkan_list=("AMD Radeon, discrete", 12.0, False),
            test_load_wps=12.0,
        )
        self.assertEqual(10.8, summary.usable_gb)  # 90 percent of 12
        self.assertEqual(12.0, summary.test_load_wps)


class TestCatalog(unittest.TestCase):
    def test_untested_entries_dropped(self):
        import json
        import tempfile
        from pathlib import Path

        raw = {
            "models": [
                json.loads(json.dumps(tested_entry().__dict__)) | {"id": "good"},
                entry().__dict__ | {"id": "untested"},
            ]
        }
        raw["models"][0]["size_bytes"] = int(8.0 * 1024**3)
        raw["models"][1]["size_bytes"] = int(8.0 * 1024**3)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "catalog.json"
            path.write_text(json.dumps(raw))
            entries = load_catalog(path)
        self.assertEqual(["good"], [e.id for e in entries])

    def test_fit_labels(self):
        good = tested_entry(size_gb=4.0)
        slow = tested_entry(size_gb=10.0, tier="Best quality")
        huge = tested_entry(size_gb=40.0, tier="Best quality")
        self.assertEqual("Works well", fit_label(good, usable_gb=16.0, wps=20.0, working_space=24_000))
        self.assertEqual("Works but slowly", fit_label(slow, usable_gb=16.0, wps=3.0, working_space=24_000))
        self.assertEqual("Too big for this computer", fit_label(huge, usable_gb=16.0, wps=3.0, working_space=24_000))

    def test_recommend_picks_three(self):
        entries = [
            tested_entry(size_gb=2.0, tier="Faster"),
            tested_entry(size_gb=6.0, tier="Balanced"),
            tested_entry(size_gb=12.0, tier="Best quality"),
        ]
        picks = recommend(entries, usable_gb=16.0, wps=30.0, working_space=24_000)
        self.assertIsNotNone(picks["Balanced"])
        self.assertEqual("Faster", picks["Faster"].tier)
        self.assertEqual("Best quality", picks["Best quality"].tier)

    def test_cache_rule(self):
        self.assertGreater(cache_gb(32_000, bits=16), cache_gb(32_000, bits=8))
        self.assertGreater(memory_needed_gb(entry(size_gb=4.0), 24_000), 4.0)


if __name__ == "__main__":
    unittest.main()
