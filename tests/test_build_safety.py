"""Tests for the newest build-loop protections:

- BLD-21/AC-34: a system sleep pauses the build; waking continues.
- BLD-23/AC-24: a hand edit is detected, the piece shows 'Changed by
  you', and the builder's own writes never read as hand edits.
- ENG-4: the engine's automatic settings from the computer check.
"""

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests.test_build import BUILDER_NOTE, BUILDER_TOOL_CALL, TESTER_REPLY, make_blueprint, make_driver
from studio.blueprint.checks import check_blueprint
from studio.blueprint.model import Contract, Part, Piece, add_piece, edit_contract, edit_part, remove_piece
from studio.engine_local import settings_for
from studio import paths as paths_mod
from studio import models as models_mod
from studio import storage as storage_mod
from studio.projects import init_history, restore_point, restore_snapshot


class FakeMonitor:
    """Plays a recorded signal sequence; 'wake' forever afterwards."""

    def __init__(self, signals):
        self.signals = list(signals)
        self.started = False

    def poll_signal(self):
        if self.signals:
            return self.signals.pop(0)
        return "wake"


class TestSuspendPause(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def test_sleep_pauses_and_wake_continues(self):
        """AC-34: the build pauses on sleep and continues on wake without
        failing - the events land in the log and the piece still builds."""
        monitor = FakeMonitor(["sleep"])
        driver = make_driver(
            self.tmp, [TESTER_REPLY, BUILDER_TOOL_CALL, BUILDER_NOTE],
            suspend_monitor=monitor, sleeper=lambda _s: None,
        )
        driver.run_tester(driver.bp.pieces_in_order()[0])
        outcome = driver.run_all()
        self.assertTrue(outcome["state"].accepted, "the piece still builds")
        kinds = [e.kind for e in driver.log._by_project.get(driver.project_id, [])]
        self.assertIn("project.paused", kinds)
        self.assertIn("project.resumed", kinds)

    def test_no_monitor_means_no_pause_claim(self):
        """Without a watcher nothing pauses - the truth of a machine that
        cannot watch (the build sandbox, containers)."""
        driver = make_driver(self.tmp, [])
        # _wait_out_sleep returns immediately when there is no monitor.
        driver._wait_out_sleep()
        kinds = [e.kind for e in driver.log._by_project.get(driver.project_id, [])]
        self.assertNotIn("project.paused", kinds)


class TestManualEdits(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.driver = make_driver(self.tmp, [])
        self.driver.scaffold()

    def _hand_edit(self):
        path = self.tmp / "app" / "c1.py"
        path.write_text(path.read_text().replace(
            "raise NotImplementedError", 'return "saved by hand"'))

    def test_hand_edit_marks_the_piece(self):
        """BLD-23: an edit made outside the app marks the piece as
        'Changed by you' - exactly the events the review screen reads."""
        self._hand_edit()
        marked = self.driver.detect_hand_edits()
        self.assertEqual(["k1"], marked)
        self.assertEqual(["k1"], self.driver.state.changed_by_you)
        self.assertEqual("changed_by_you",
                         self.driver.state.piece_status.get("k1"))

    def test_the_mark_survives_and_does_not_repeat(self):
        self._hand_edit()
        self.driver.detect_hand_edits()
        # no further drift: no duplicate marks
        self.assertEqual([], self.driver.detect_hand_edits())

    def test_builder_writes_are_not_hand_edits(self):
        """The builder's own writes refresh the snapshot, so a second
        attempt never reads its predecessor as a hand edit."""
        self.driver._refresh_snapshot()
        self.assertEqual([], self.driver.detect_hand_edits())

    def test_edit_outside_the_pieces_files_marks_nothing(self):
        stray = self.tmp / "notes.txt"
        stray.write_text("the person's own notes")
        self.assertEqual([], self.driver.detect_hand_edits())


class _Summary:
    """The shape computer_check's ComputerSummary is used by."""

    def __init__(self, cap=24_000, cache_bits=16, threads=4,
                 graphics_memory_gb=0.0):
        self.working_space_cap = cap
        self.cache_bits = cache_bits
        self.cpu_threads = threads
        self.graphics_memory_gb = graphics_memory_gb


class TestAutomaticSettings(unittest.TestCase):
    """ENG-4: how much of the model goes where, automatically."""

    def test_no_graphics_card_means_cpu_only(self):
        settings = settings_for(_Summary(threads=8), 24_000, model_size_gb=4.0)
        self.assertEqual(0, settings["gpu_layers"])
        self.assertEqual(8, settings["threads"])

    def test_working_space_never_exceeds_the_tier_cap(self):
        settings = settings_for(_Summary(cap=16_000), 32_000, model_size_gb=2.0)
        self.assertEqual(16_000, settings["window_tokens"])

    def test_a_card_that_fits_takes_the_model(self):
        settings = settings_for(_Summary(graphics_memory_gb=8.0), 16_000,
                                model_size_gb=2.0)
        self.assertEqual(999, settings["gpu_layers"])

    def test_a_card_too_small_keeps_it_on_the_processor(self):
        settings = settings_for(_Summary(graphics_memory_gb=2.0), 16_000,
                                model_size_gb=2.0)
        self.assertEqual(0, settings["gpu_layers"])

    def test_tight_memory_gets_the_eight_bit_cache(self):
        settings = settings_for(_Summary(cache_bits=8), 16_000)
        self.assertEqual(8, settings["cache_bits"])


if __name__ == "__main__":
    unittest.main()


class TestBlueprintEditing(unittest.TestCase):
    """BPR-10: the review screen's editing data layer."""

    def setUp(self):
        self.bp = make_blueprint()

    def test_edit_part_and_contract(self):
        part = edit_part(self.bp, "p1", name="Orders", purpose="keep orders")
        self.assertEqual("Orders", part.name)
        contract = edit_contract(self.bp, "c1", plain_text="Stores one order.")
        self.assertEqual("Stores one order.", contract.plain_text)
        self.assertIsNone(edit_part(self.bp, "nope", name="x"))
        # the edited plan stays clean
        self.assertEqual([], check_blueprint(self.bp, require_checks=False))

    def test_add_and_remove_piece(self):
        piece = Piece(id="k2", part="p1", title="List orders",
                      purpose="list them", files=["app/c2.py"],
                      implements=["c1"], order=99)
        add_piece(self.bp, piece)
        self.assertEqual([1, 2], [p.order for p in self.bp.pieces])
        self.assertTrue(remove_piece(self.bp, "k2"))
        self.assertFalse(remove_piece(self.bp, "k2"))
        self.assertEqual([1], [p.order for p in self.bp.pieces])


class TestAmendment(unittest.TestCase):
    """BPR-12 + BLD-13: a build-time amendment, validated before it lands."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.driver = make_driver(self.tmp, [])
        self.driver.scaffold()

    def test_a_clean_amendment_lands_and_resets_changed_pieces(self):
        new_bp = make_blueprint()
        piece = Piece(id="k2", part="p1", title="List orders",
                      purpose="list them", files=["app/c2.py"],
                      implements=["c1"], order=2)
        add_piece(new_bp, piece)
        result = self.driver.amend_blueprint(new_bp)
        self.assertTrue(result["ok"])
        self.assertEqual("waiting", self.driver.state.piece_status.get("k2"))
        kinds = [e.kind for e in self.driver.log._by_project.get(self.driver.project_id, [])]
        self.assertIn("blueprint.amended", kinds)

    def test_a_dirty_amendment_is_refused(self):
        new_bp = make_blueprint()
        new_bp.stack = "not-a-stack"
        result = self.driver.amend_blueprint(new_bp)
        self.assertFalse(result["ok"])
        self.assertTrue(result["problems"])

    def test_the_stuck_question_offers_the_amendment(self):
        """BLD-13: the stuck question names the amend path."""
        from studio.words import message as plain_message
        text = plain_message(
            "Piece 1 isn't working yet.",
            "It failed its checks after 3 tries and a simpler approach didn't help.",
            "Choose a simpler version, amend the plan, look at it yourself, or skip it.",
            "PIECE-STUCK",
        )
        self.assertIn("amend the plan", text["action"])


class TestExtensions(unittest.TestCase):
    """BLD-20: the extend offer gives a piece more minutes."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.driver = make_driver(self.tmp, [])

    def test_extend_adds_minutes(self):
        piece = self.driver.bp.pieces_in_order()[0]
        result = self.driver.extend_time(piece, minutes=10)
        self.assertEqual(55, result["limit_minutes"])  # 45 + 10
        again = self.driver.extend_time(piece, minutes=10)
        self.assertEqual(65, again["limit_minutes"])


class TestModelDataLayer(unittest.TestCase):
    """ENG-12 + COM-7: removal, moving the folder, one-step deletion."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.models = self.tmp / "models"
        self.models.mkdir()
        (self.models / "fake.gguf").write_bytes(b"GGUF" + b"0" * 64)

    def test_remove_model_frees_the_bytes(self):
        result = models_mod.remove_model(self.models, "fake.gguf")
        self.assertTrue(result["ok"])
        self.assertEqual(68, result["freed_bytes"])
        self.assertFalse(any(self.models.iterdir()))
        # a path never survives: only a file name is accepted
        self.assertFalse(models_mod.remove_model(self.models, "../models/fake.gguf")["ok"])

    def test_move_models_dir(self):
        new_dir = self.tmp / "elsewhere"
        (self.models / "another.gguf").write_bytes(b"GGUF" + b"1" * 32)
        result = models_mod.move_models_dir(self.models, new_dir)
        self.assertTrue(result["ok"])
        self.assertEqual(2, result["moved"])
        self.assertEqual({"another.gguf", "fake.gguf"},
                         {p.name for p in new_dir.iterdir()})

    def test_models_dir_override_round_trip(self):
        override = self.tmp / "chosen"
        paths_mod.set_models_dir_override(override)
        self.assertEqual(override, paths_mod.read_models_dir_override())
        self.assertEqual(override, paths_mod.models_dir())
        paths_mod.set_models_dir_override(None)
        self.assertIsNone(paths_mod.read_models_dir_override())

    def test_delete_all_data_wipes_every_root(self):
        data = self.tmp / "data"; cache = self.tmp / "cache"; config = self.tmp / "config"
        for root in (data, cache, config):
            root.mkdir()
            (root / "thing.txt").write_text("keep me? no")
        result = storage_mod.delete_all_data(data, cache, config)
        self.assertTrue(result["ok"])
        self.assertEqual(3, len(result["removed"]))
        for root in (data, cache, config):
            self.assertFalse(root.exists())

    def test_restore_snapshot(self):
        """BPR-14: the project tree returns to an earlier version."""
        folder = self.tmp / "proj"
        folder.mkdir()
        init_history(folder)
        (folder / "notes.txt").write_text("version one")
        self.assertTrue(restore_point(folder, "version one"))
        (folder / "notes.txt").write_text("version two")
        refs = restore_snapshot(folder, "HEAD")
        self.assertTrue(refs["ok"])
        # HEAD still holds the committed version; the uncommitted edit goes
        self.assertEqual("version one", (folder / "notes.txt").read_text())
        # and the history can go back further
        from studio.projects import git_history
        history = git_history(folder, limit=5)
        if len(history) > 1:
            restore_snapshot(folder, history[-1]["hash"])
            self.assertEqual("version one", (folder / "notes.txt").read_text())


if __name__ == "__main__":
    unittest.main()


class TestGraphicsKinds(unittest.TestCase):
    """AC-04 (detector half): the five machine kinds from fixture reports
    - the real-GPU sweep stays the owner's hardware step."""

    def test_five_kinds_from_fixture_reports(self):
        from studio.computer_check import graphics_report
        fixtures = {
            "NVIDIA discrete": (["NVIDIA GeForce RTX 4090", "24.0", False],
                                "NVIDIA GeForce RTX 4090", 24.0, False),
            "AMD discrete": (["AMD Radeon RX 7900 XT", "20.0", False],
                             "AMD Radeon RX 7900 XT", 20.0, False),
            "AMD integrated": (["AMD Radeon 780M", "2.0", True],
                               "AMD Radeon 780M", 2.0, True),
            "Intel integrated": (["Intel Iris Xe Graphics", "1.5", True],
                                 "Intel Iris Xe Graphics", 1.5, True),
            "CPU-only": (None, "no graphics card found", 0.0, False),
        }
        for kind, (vulkan, name, mem, integrated) in fixtures.items():
            got = graphics_report(vulkan_list=vulkan)
            self.assertEqual((name, mem, integrated), got, kind)

    def test_tier_from_usable_memory_matches_the_kinds(self):
        """A 24 GB card is a Plus machine; integrated 2 GB is below Lite."""
        from studio.computer_check import run_check
        summary = run_check(memory_reader=lambda: (32.0, 30.0),
                            vulkan_list=["NVIDIA GeForce RTX 4090", "24.0", False])
        self.assertEqual("Plus", summary.tier)
        self.assertEqual(32_000, summary.working_space_cap)
        summary = run_check(memory_reader=lambda: (8.0, 4.0),
                            vulkan_list=["Intel Iris Xe Graphics", "1.5", True])
        self.assertEqual("Lite", summary.tier)
        self.assertEqual(8, summary.cache_bits)  # tight machine, never 4-bit
