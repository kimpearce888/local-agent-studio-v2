"""The store actions (S15's row menu, S16's my-starters) and the models
scan (S19's Look for new models) - v1.11.0's data layer, tested headless."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from studio import projects, starters
from studio.catalog import CatalogEntry, look_for_models
from studio.storage import Store


def _tmp_store(tmp: Path) -> Store:
    store = Store(tmp / "studio.db")
    store.upsert_project("p1", "Bakery orders", str(tmp / "bakery-orders"),
                         "done", "2026-12-01T00:00:00Z",
                         "2026-12-01T00:00:00Z")
    return store


class TestProjectActions(unittest.TestCase):
    """S15's row menu: Rename and Archive, nothing deleted silently."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.store = _tmp_store(self.root)
        (self.root / "bakery-orders").mkdir()
        (self.root / "bakery-orders" / ".studio").mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_rename_moves_the_folder_and_the_record(self):
        target = projects.rename_project(
            self.store, self.root / "bakery-orders", "p1", "Bakery orders two")
        self.assertEqual(self.root / "bakery-orders-two", target)
        self.assertTrue(target.exists())
        record = [p for p in self.store.projects() if p["id"] == "p1"][0]
        self.assertEqual("Bakery orders two", record["name"])
        self.assertEqual(str(target), record["folder"])

    def test_rename_refuses_a_taken_folder(self):
        (self.root / "taken").mkdir()
        self.store.upsert_project("p2", "Taken", str(self.root / "taken"),
                                  "done", "2026-12-01T00:00:00Z",
                                  "2026-12-01T00:00:00Z")
        with self.assertRaises(projects.FolderRefused):
            projects.rename_project(self.store, self.root / "bakery-orders",
                                    "p1", "taken")

    def test_archive_takes_the_project_out_of_the_lists(self):
        self.assertTrue(projects.archive_project(self.store, "p1"))
        record = [p for p in self.store.projects() if p["id"] == "p1"][0]
        self.assertEqual("archived", record["status"])
        self.assertTrue((self.root / "bakery-orders").exists())

    def test_archive_an_unknown_id_is_false(self):
        self.assertFalse(projects.archive_project(self.store, "nope"))


class TestMyStarters(unittest.TestCase):
    """S16's row menu: Rename and Duplicate over the person's own starters."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.mine = starters.MyStarters(Path(self.tmp.name))
        self.mine.add("Bakery site", "A site that sells cakes.",
                      "Build something new", ["Business details"])

    def tearDown(self):
        self.tmp.cleanup()

    def test_add_then_load_round_trip(self):
        mine = self.mine.load()
        self.assertEqual(1, len(mine))
        self.assertEqual("Bakery site", mine[0]["title"])
        self.assertEqual(["Business details"], mine[0]["questions"])

    def test_rename_keeps_the_line_and_questions(self):
        starter_id = self.mine.load()[0]["id"]
        self.assertTrue(self.mine.rename(starter_id, "Cake shop"))
        row = self.mine.load()[0]
        self.assertEqual("Cake shop", row["title"])
        self.assertEqual("A site that sells cakes.", row["line"])

    def test_duplicate_copies_with_a_fresh_id(self):
        starter_id = self.mine.load()[0]["id"]
        copy = self.mine.duplicate(starter_id)
        self.assertIsNotNone(copy)
        self.assertNotEqual(starter_id, copy["id"])
        self.assertEqual("Bakery site (copy)", copy["title"])
        self.assertEqual(2, len(self.mine.load()))

    def test_remove_and_unknown_ids(self):
        starter_id = self.mine.load()[0]["id"]
        self.assertTrue(self.mine.remove(starter_id))
        self.assertEqual([], self.mine.load())
        self.assertFalse(self.mine.rename(starter_id, "X"))
        self.assertIsNone(self.mine.duplicate(starter_id))


class TestLookForModels(unittest.TestCase):
    """S19's Look for new models: found files, nothing auto-added."""

    def test_files_no_entry_claims_are_found(self):
        root = Path(tempfile.mkdtemp())
        self.addCleanup(__import__("shutil").rmtree, root, True)
        (root / "new-model.gguf").write_bytes(b"x" * 32)
        (root / "listed.gguf").write_bytes(b"x" * 16)
        entry = CatalogEntry(
            id="m1", name="Listed", tier="Balanced", good_for="tests",
            programming_languages=[], languages=[], file_name="listed.gguf",
            size_bytes=16, sha256="", source_url="", window_tokens=4096,
            licence_name="", licence_plain="", build_tests={"ok": True},
        )
        found = look_for_models(root, [entry])
        self.assertEqual(["new-model.gguf"],
                         [item["name"] for item in found])
        self.assertEqual(32, found[0]["size_bytes"])

    def test_a_missing_folder_is_empty_not_an_error(self):
        self.assertEqual([], look_for_models(Path("/nonexistent-dir"), []))


if __name__ == "__main__":
    unittest.main()
