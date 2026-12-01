"""The spec's carried words: the problem catalogue, the templates, the
data names - everything the v1.10.0 session added so the audit's quoted
elements have a home in the app (spec 6.x, 7.x, 8, 9, 10.1)."""

from __future__ import annotations

import unittest
from pathlib import Path

from studio import packaging_data, problems, storage
from studio.depgate import Decision, GateDecision, library_form_text
from studio.paths import BACKUPS_DIR
from studio.results import Assumption, ORIGIN_PLANNER, ORIGIN_QUESTION
from studio.ui import views


def _parts(msg: dict) -> None:
    assert msg["title"] and msg["why"] and msg["action"]
    assert msg["details"].get("code")


class TestProblemCatalogue(unittest.TestCase):
    """S9's catalogue rows the app was missing, verbatim from the spec."""

    def test_command_refused(self):
        msg = problems.command_refused()
        _parts(msg)
        self.assertEqual(
            "A helper asked to run something that isn't allowed, so it was "
            "stopped.", msg["title"])
        self.assertEqual("No action is needed. Advanced settings can allow "
                         "more commands.", msg["action"])

    def test_secret_found(self):
        msg = problems.secret_found()
        _parts(msg)
        self.assertEqual(
            "A key or password was found in the code and kept out of the "
            "restore point.", msg["title"])
        self.assertEqual("Check the file named in Details.", msg["action"])

    def test_address_in_use(self):
        msg = problems.address_in_use("127.0.0.1:8455")
        _parts(msg)
        self.assertEqual("The address 127.0.0.1:8455 is already in use.",
                         msg["title"])
        self.assertEqual("Stop the other program, or press Run again to "
                         "use a new address.", msg["action"])

    def test_keyring_missing(self):
        msg = problems.keyring_missing()
        _parts(msg)
        self.assertEqual("Set up a password manager, or enter the key "
                         "again next time.", msg["action"])

    def test_blueprint_unreadable(self):
        msg = problems.blueprint_unreadable()
        _parts(msg)
        self.assertEqual("I couldn't finish the blueprint.", msg["title"])
        self.assertEqual("Look at what I have so far and fix the items "
                         "marked with a problem.", msg["action"])

    def test_tool_missing_whole_template(self):
        msg = problems.tool_missing("Node.js")
        _parts(msg)
        self.assertEqual("This project needs Node.js, which isn't installed.",
                         msg["title"])

    def test_download_messages(self):
        space = problems.download_space_needed("7 GB")
        self.assertEqual("You need about 7 GB of free space. Free some "
                         "space and try again.", space["title"])
        stalled = problems.download_stalled()
        self.assertEqual("The download stopped. Check your internet "
                         "connection, then press Resume.", stalled["title"])
        mid = problems.download_space_during("2 GB")
        self.assertEqual("There isn't enough free space for this download.",
                         mid["title"])
        self.assertEqual("Free about 2 GB and try again, or choose a "
                         "smaller AI model.", mid["action"])
        failed = problems.download_failed_check()
        self.assertEqual("The downloaded file didn't pass its check, so it "
                         "was deleted.", failed["title"])
        net = problems.no_internet()
        self.assertEqual("Connect and try again, or use a model file you "
                         "already have.", net["action"])
        unlisted = problems.import_unlisted()
        self.assertEqual("This file isn't in the app's list, so it hasn't "
                         "been tested. It may work poorly.",
                         unlisted["title"])


class TestDepgateWords(unittest.TestCase):
    """The library words as whole templates (D-04..D-06, S8's form)."""

    def test_misspelling_message_round_trip(self):
        gate = GateDecision("rqeuests", Decision.BLOCK_MISSPELLING,
                            "close to a popular library's name",
                            suggestion="requests")
        self.assertEqual(
            "The library rqeuests looks like a misspelling of requests. "
            "Use requests, or choose something else.", gate.plain_text())

    def test_young_library_question(self):
        self.assertEqual(
            "The app wants to add chartly. It's new and few people use it.",
            __import__("studio.depgate", fromlist=["YOUNG_LIBRARY_TMPL"])
            .YOUNG_LIBRARY_TMPL.format(name="chartly"))

    def test_library_form_example(self):
        text = library_form_text("chartly", "a small chart helper",
                                 "2 months", "it is used by about 400 "
                                 "people a week")
        self.assertIn("The app wants to add chartly", text)
        self.assertIn("It was published 2 months ago", text)


class TestCarriedScreenWords(unittest.TestCase):
    """The screen words carried verbatim in LABELS (S2..S20, S26)."""

    def test_estimate_pill_formats_to_the_spec_example(self):
        text = views.LABELS["estimate_pill"].format(
            tier="Medium", n=11, lo=2, hi=3)
        self.assertEqual("Medium · 11 pieces · about 2 to 3 hours (estimate)",
                         text)

    def test_time_left_line(self):
        text = views.LABELS["time_left_line"].format(
            mins=48, hours=1, rest=20)
        self.assertEqual("Time so far 48 minutes. About 1 hour 20 minutes "
                         "left (estimate).", text)

    def test_change_estimate_line(self):
        text = views.LABELS["change_estimate_line"].format(
            n=3, m=2, lo=25, hi=40)
        self.assertEqual("This will change 3 pieces and add 2 checks. "
                         "About 25 to 40 minutes (estimate).", text)

    def test_activity_lines(self):
        self.assertEqual("Paused after piece 4. Continue when you're ready.",
                         views.LABELS["paused_line"].format(n=4))
        self.assertEqual("This project may take about 3 hours and your "
                         "computer is on battery.",
                         views.LABELS["battery_line"].format(hours=3))
        self.assertEqual("Wait until it's plugged in",
                         views.LABELS["wait_plugged"])
        self.assertEqual("Your disk is almost full. Free some space, then "
                         "press Continue.", views.LABELS["disk_note_line"])
        self.assertEqual("Dismiss", views.LABELS["dismiss"])
        self.assertEqual("Paused because the computer went to sleep. "
                         "Continuing...", views.LABELS["sleep_line"])

    def test_run_and_request_lines(self):
        self.assertEqual("Opened in your browser at http://127.0.0.1:8080",
                         views.LABELS["browser_line"].format(
                             address="http://127.0.0.1:8080"))
        self.assertEqual("Starting the AI engine... about 10 seconds",
                         views.LABELS["engine_start_line"].format(n=10))

    def test_library_activity_lines(self):
        self.assertEqual("Checking the library chartly on the package "
                         "registry", views.LABELS["library_check_line"].format(
                             name="chartly"))
        self.assertEqual("Downloading the library flask for Bakery orders",
                         views.LABELS["library_download_line"].format(
                             name="flask", use="Bakery orders"))

    def test_row_menu_words(self):
        for key in ("rename", "duplicate", "archive", "use_request_again",
                    "sort_fast", "sort_slow", "licence_free",
                    "show_advanced", "look_for_models"):
            self.assertTrue(views.LABELS[key], key)
        self.assertEqual("Delete this project and its files? This can't be "
                         "undone.", views.LABELS["delete_confirm"])

    def test_version_history_lines(self):
        self.assertEqual("Version history: none. Create it?",
                         views.LABELS["version_history_none"])
        self.assertEqual("Version history: found",
                         views.LABELS["version_history_found"])


class TestActivityTexts(unittest.TestCase):
    """The build screen's activity words from replayed facts (S7)."""

    def test_lines_from_facts(self):
        texts = views.build_activity_texts({
            "mins_so_far": 48, "hours_left": 1, "mins_left": 20,
            "assembly": ("data", "logic"), "paused_after": 4,
            "asleep": True, "hours_total": 3, "on_battery": True,
            "disk_low": True,
        })
        self.assertEqual("Joining the data part to the logic part",
                         texts["assembly_line"])
        self.assertEqual("Time so far 48 minutes. About 1 hour 20 minutes "
                         "left (estimate).", texts["time_left_line"])
        self.assertEqual("Paused after piece 4. Continue when you're ready.",
                         texts["paused_line"])
        self.assertTrue(texts["sleep_line"] and texts["battery_line"])
        self.assertEqual("Wait until it's plugged in", texts["wait_plugged"])
        self.assertTrue(texts["disk_note_line"])
        self.assertEqual("Dismiss", texts["dismiss"])

    def test_quiet_facts_leave_the_lines_empty(self):
        texts = views.build_activity_texts({})
        self.assertEqual("", texts["assembly_line"])
        self.assertEqual("", texts["paused_line"])
        self.assertEqual("", texts["battery_line"])
        self.assertEqual("Dismiss", texts["dismiss"])


class TestProviderNotes(unittest.TestCase):
    """S18's provider notes live under Details (spec 3.2's word rules)."""

    def test_unsloth_notes_verbatim(self):
        notes = views.PROVIDER_NOTES["unsloth"]
        self.assertIn("Unsloth Studio: create a key under Settings, then "
                      "API.", notes)
        self.assertIn("Unsloth Studio can run its own tools. This app "
                      "switches them off for every request.", notes)
        self.assertIn("This app has tools turned on. Turn them off in "
                      "Unsloth Studio for extra safety.", notes)

    def test_connect_texts_carry_the_notes(self):
        texts = views.connect_screen_texts([])
        self.assertTrue(texts["provider_notes"])


class TestS26Findings(unittest.TestCase):
    """The open-a-project report's findings card (S26, CHG-4)."""

    def _report(self, **over):
        base = {
            "folder": "/tmp/demo", "language": "Python",
            "commands": {"checks": ["pytest", "-q"], "build": []},
            "baseline": {"passed": [1, 2, 3], "failed": [], "not_run": []},
            "branch": "studio/work", "version_history": "found",
            "files_read": 48, "problems": [],
        }
        base.update(over)
        return base

    def test_findings_lines(self):
        texts = views.open_folder_report_texts(self._report())
        self.assertEqual("Files: 48", texts["files_line"])
        self.assertEqual("Checks found: 3", texts["checks_found_line"])
        self.assertEqual("How to run: pytest -q", texts["how_to_run_line"])
        self.assertEqual("Version history: found",
                         texts["version_history_line"])

    def test_version_history_none_asks_to_create(self):
        texts = views.open_folder_report_texts(
            self._report(version_history="none"))
        self.assertEqual("Version history: none. Create it?",
                         texts["version_history_line"])
        self.assertEqual("Create", texts["create_history"])
        self.assertEqual("Skip", texts["skip_history"])

    def test_open_existing_records_the_history(self):
        from studio.change import open_existing

        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "pyproject.toml").write_text("[project]\n")
            report = open_existing(Path(tmp))
            self.assertEqual("none", report["version_history"])
            (Path(tmp) / ".git").mkdir()
            report = open_existing(Path(tmp))
            self.assertEqual("found", report["version_history"])


class TestDataNames(unittest.TestCase):
    """The data names the spec fixes (7.2, 7.5, 7.6, 8)."""

    def test_storage_table_inventory(self):
        self.assertEqual(("engines", "projects", "blueprints", "starters",
                          "settings"), storage.DATA_TABLES)
        self.assertIn("downloads", storage.DERIVED_TABLES)

    def test_backups_dir(self):
        self.assertEqual("backups", BACKUPS_DIR)

    def test_assumption_shape(self):
        a = Assumption("a1", "Works offline", ORIGIN_QUESTION,
                       affects="pieces 2, 3")
        self.assertEqual("question", a.origin)
        b = Assumption("a2", "Single user")
        self.assertEqual("planner", b.origin)
        self.assertEqual("", b.affects)

    def test_packaging_data_drift_check(self):
        desktop = (Path(__file__).resolve().parent.parent
                   / "packaging" / "desktop"
                   / "io.github.kimpearce888.local-agent-studio.desktop")
        text = desktop.read_text()
        for key in packaging_data.DESKTOP_KEYS:
            self.assertIn(f"{key}=", text, key)
        self.assertEqual(4, len(packaging_data.INSTALL_PATHS))
        self.assertIn("/usr/share/applications", packaging_data.INSTALL_PATHS)


if __name__ == "__main__":
    unittest.main()
