"""Tests for the models screen data layer (S17, spec 6.3)."""

import tempfile
import unittest
from pathlib import Path

from studio.catalog import CatalogEntry
from studio.models import (
    inspect_file,
    load_entries,
    missing_file_message,
    model_rows,
    pair_entries,
    scan_models,
)


def entry(file_name="model-q4.gguf", size=2 * 1024**3, **overrides):
    base = dict(
        id="test-q4",
        name="Test Model Q4",
        tier="Balanced",
        good_for="everyday scripts",
        programming_languages=["Python"],
        languages=["English"],
        file_name=file_name,
        size_bytes=size,
        sha256="a" * 64,
        source_url="http://localhost/model-q4.gguf",
        window_tokens=24_000,
        licence_name="MIT",
        licence_plain="Open licence; keep the notice.",
        build_tests={stage: {"pass": True} for stage in
                     ("blueprint", "checks_written", "pieces_built", "edit_format")},
    )
    base.update(overrides)
    return CatalogEntry(**base)


class TestScan(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        import shutil

        shutil.rmtree(self.tmp, ignore_errors=True)

    def gguf(self, name, payload=b"\x00" * 100):
        path = self.tmp / name
        path.write_bytes(b"GGUF" + payload)
        return path

    def test_gguf_magic_detected(self):
        path = self.gguf("real-model.gguf")
        model = inspect_file(path)
        self.assertTrue(model.is_gguf)
        self.assertEqual("", model.quant)  # no quant in the plain name
        # quant parsed from the name when present
        model = inspect_file(self.gguf("big-model-Q5_K_M.gguf"))
        self.assertEqual("Q5_K_M", model.quant)

    def test_param_hint_parsed(self):
        model = inspect_file(self.gguf("awesome-7B-Q4_K_M.gguf"))
        self.assertEqual("7", model.params)
        self.assertEqual("Q4_K_M", model.quant)

    def test_scan_orders_and_flags(self):
        self.gguf("small.gguf", payload=b"\x00" * 10)
        self.gguf("big.gguf", payload=b"\x00" * 200)
        (self.tmp / "stopped.gguf.part").write_bytes(b"GGUFpartial")
        (self.tmp / "notes.txt").write_bytes(b"hello")
        rows = scan_models(self.tmp)
        kinds = [r["kind"] for r in rows]
        self.assertEqual(["model", "model", "unfinished", "not-a-model"], kinds)
        self.assertEqual("big.gguf", rows[0]["name"])  # bigger first
        self.assertIn("didn't finish", rows[2]["note"])

    def test_scan_missing_dir(self):
        self.assertEqual([], scan_models(self.tmp / "nope"))


class TestRows(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "model-q4.gguf").write_bytes(b"GGUF" + b"\x00" * 1024)

    def tearDown(self):
        import shutil

        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_downloaded_and_fit_labels(self):
        e = entry(size=2 * 1024**3)
        rows = model_rows([e], self.tmp, usable_gb=8.0, wps=10.0, working_space=24_000)
        self.assertEqual(1, len(rows))
        row = rows[0]
        self.assertTrue(row["downloaded"])
        self.assertEqual("Works well", row["fit"])
        # file 2.0 GB + cache 0.72 GB + 1.0 GB margin (spec 6.2)
        self.assertEqual(3.7, row["needed_gb"])

    def test_too_big_sorts_last(self):
        small = entry(id="s", file_name="s.gguf", size=1 * 1024**3)
        big = entry(id="b", file_name="b.gguf", size=30 * 1024**3)
        rows = model_rows([big, small], self.tmp, usable_gb=4.0, wps=10.0,
                          working_space=24_000)
        self.assertEqual("Too big for this computer", rows[-1]["fit"])
        self.assertEqual("s", rows[0]["id"])

    def test_unknown_speed_labels_honestly(self):
        """No measured words-per-second: no speed is invented (spec 6.2)."""
        small = entry(id="s", file_name="s.gguf", size=1 * 1024**3)
        big = entry(id="b", file_name="b.gguf", size=30 * 1024**3)
        rows = model_rows([big, small], self.tmp, usable_gb=8.0, wps=0.0,
                          working_space=24_000)
        by_id = {r["id"]: r["fit"] for r in rows}
        self.assertEqual("Fits; speed not measured here yet", by_id["s"])
        self.assertEqual("Too big for this computer", by_id["b"])
        self.assertEqual("s", rows[0]["id"])  # the too-big one sorts last

    def test_pair_entries(self):
        e = entry()
        pairs = pair_entries(self.tmp, [e])
        self.assertTrue(pairs["test-q4"])
        missing = pair_entries(self.tmp, [entry(id="x", file_name="x.gguf")])
        self.assertFalse(missing["x"])


class TestCatalogGate(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        import shutil

        shutil.rmtree(self.tmp, ignore_errors=True)

    def write_catalog(self, models):
        import json

        path = self.tmp / "catalog.json"
        path.write_text(json.dumps({"models": models}))
        return path

    def test_untested_entries_hidden_with_a_note(self):
        tested = entry()
        raw = tested.__dict__.copy()
        raw["file_name"] = raw["file_name"]
        untested = dict(raw)
        untested["id"] = "untested"
        untested["build_tests"] = {"blueprint": {"pass": True}}
        path = self.write_catalog([raw, untested])
        entries, note = load_entries(path)
        self.assertEqual(1, len(entries))
        self.assertEqual("test-q4", entries[0].id)
        self.assertIn("1 catalog entries", note)

    def test_missing_file_message(self):
        msg = missing_file_message(entry())
        self.assertEqual("MODEL-NOT-ON-DISK", msg["details"]["code"])
        self.assertIn("Press Download", msg["action"])


if __name__ == "__main__":
    unittest.main()
