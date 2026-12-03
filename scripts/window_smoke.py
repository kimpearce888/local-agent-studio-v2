"""The display smoke: the real GTK window under Xvfb, asserted for content.

Runs in CI (GTK 4 + libadwaita installed from the system). Builds the
window with a fixture catalog, opens the home and models screens and
asserts on the exact strings the widgets show; builds the review screen
through the real request flow with a scripted engine; sweeps every
rendered string through the banned-word scan. Without the desktop
libraries it exits 77 (skipped), honestly.
"""

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))  # test modules import siblings top-level

from studio.ui import app, screens, views
from studio.words import scan_for_banned_words

from fakes import ScriptedEngine  # noqa: E402 (tests/ on the path)
from test_flows import PLANNER_REPLIES  # noqa: E402


def write_fixture(tmp: Path) -> tuple:
    """A one-entry catalog (all build-test stages pass) and an empty models dir."""
    catalog = tmp / "catalog.json"
    models_dir = tmp / "models"
    models_dir.mkdir()
    entry = {
        "id": "smoke-model",
        "name": "Smoke Test Model",
        "tier": "Balanced",
        "good_for": "everyday scripts",
        "programming_languages": ["Python"],
        "languages": ["English"],
        "file_name": "smoke-model.gguf",
        "size_bytes": 1024**3,
        "sha256": "a" * 64,
        "source_url": "http://localhost/smoke-model.gguf",
        "window_tokens": 24_000,
        "licence_name": "MIT",
        "licence_plain": "Open licence; keep the notice.",
        "build_tests": {stage: {"pass": True} for stage in
                        ("blueprint", "checks_written", "pieces_built", "edit_format")},
    }
    catalog.write_text(json.dumps({"models": [entry]}))
    return catalog, models_dir


def check_clean(texts, where: str) -> int:
    """Sweep rendered strings through the banned-word scan; return failures."""
    bad = []
    for text in texts:
        found = scan_for_banned_words(str(text))
        if found:
            bad.append((text, found))
    if bad:
        print(f"FAIL: banned words on {where}: {bad}")
        return 1
    return 0


def make_flow():
    """The request flow with the scripted planner: the S4/S7/S10 source."""
    sys.path.insert(0, str(ROOT / "tests"))  # test modules import siblings top-level
    from fakes import ScriptedEngine

    from studio.ui.flows import RequestFlow

    flow = RequestFlow()
    flow.start("Track orders for my bakery. It should keep a customer list and a weekly summary.")
    flow.answer("kind", "app")
    flow.answer("size", "small")
    result = flow.make_blueprint(ScriptedEngine(list(PLANNER_REPLIES)),
                                 blueprint_id="bp-smoke", name="Bakery orders",
                                 created="2026-11-30T00:00:00Z")
    if not result.ok:
        print(f"FAIL: the scripted plan did not pass: {[p.message for p in result.problems]}")
        return None
    return flow


def review_lines(flow):
    """Assert and collect the review screen strings for the banned-word sweep."""
    page = views.build_review_screen(flow.review())
    texts = page.texts
    if not texts["start_enabled"]:
        print("FAIL: Start is disabled on a clean plan")
        return None
    if not page.start_button.get_sensitive():
        print("FAIL: the Start button is insensitive on a clean plan")
        return None
    if not texts["pieces"]:
        print("FAIL: the review shows no pieces")
        return None
    lines = [texts["title"], texts["goal"], texts["strategy"], texts["estimate"]]
    lines += [p["line"] for p in texts["pieces"]]
    return lines


def build_and_results_lines(window, flow):
    """Assert the build (S7) and results (S10) screens through real objects."""
    import tempfile

    from studio.build.engine import BuildDriver
    from studio.results import build_report

    pieces = flow.blueprint.pieces_in_order()
    with tempfile.TemporaryDirectory() as tmp:
        driver = BuildDriver(flow.blueprint, Path(tmp), ScriptedEngine([]), model="mock")
        driver.emit("piece.ready", {"piece": pieces[0].id})
        driver.emit("piece.accepted", {"piece": pieces[0].id})
        driver.emit("piece.ready", {"piece": pieces[1].id})
        driver.emit("needs_you.raised", {"piece": pieces[1].id, "form": "question",
                                         "message": "Which port should it use?"})
        window.build_bp = flow.blueprint
        window.build_state = driver.state
        window.open_screen("S7")
        content = window.content_box.get_first_child()
        texts = content.texts
        if len(texts["rows"]) != len(pieces):
            print(f"FAIL: build screen shows {len(texts['rows'])} of {len(pieces)} pieces")
            return None
        if "1 of" not in texts["progress"] or "Needs you" != texts["rows"][1]["status_word"]:
            print(f"FAIL: build screen progress {texts['progress']!r} "
                  f"or status {texts['rows'][1]['status_word']!r} is wrong")
            return None
        if not texts["needs_you"] or not content.build_buttons[0].get_sensitive():
            print("FAIL: the needs-you line or the pause button is missing")
            return None
        # S5: the piece detail, chosen from the build session.
        window.selected_piece = pieces[0].id
        window.open_screen("S5")
        detail = window.content_box.get_first_child()
        if pieces[0].id not in detail.texts["name"] or not detail.texts["purpose"]:
            print(f"FAIL: the piece detail shows {detail.texts['name']!r}")
            return None
        # S8: the question waits; without the answer seam the action is
        # honestly disabled; with it, the answer lands in the event log.
        window.open_screen("S8")
        needs = window.content_box.get_first_child()
        if len(needs.texts["rows"]) != 1 or \
                "Which port should it use?" not in needs.texts["rows"][0]["message"]:
            print(f"FAIL: the needs-you screen shows {needs.texts['rows']}")
            return None
        if needs.answer_buttons[0].get_sensitive():
            print("FAIL: Answer is enabled without an answer seam")
            return None
        window.needs_you_answerer = (lambda form, answer:
                                     driver.emit("needs_you.answered",
                                                 {"form": form, "answer": answer}))
        window.open_screen("S8")
        needs = window.content_box.get_first_child()
        needs.answer_entries["question"].set_text("8080")
        needs.answer_buttons[0].emit("clicked")  # answers, then re-renders
        needs = window.content_box.get_first_child()
        if needs.texts["rows"]:
            print(f"FAIL: the answer did not land: {needs.texts['rows']}")
            return None
        build_texts = (
            [texts["title"], texts["progress"], texts["pause"], texts["stop"]]
            + texts["needs_you"]
            + [f"{r['label']}: {r['title']} {r['status_word']}" for r in texts["rows"]]
            + [detail.texts["name"], detail.texts["purpose"]]
        )
    window.build_report = build_report(
        criteria=[], gates=[], assumptions=[],
        not_checked_items=["Nothing was run on real hardware"],
        problems=[], run_instructions="python3 main.py", stopped=True,
    )
    window.open_screen("S10")
    content = window.content_box.get_first_child()
    texts = content.texts
    if "Not finished" not in texts["chip"] or texts["run"] != "python3 main.py":
        print(f"FAIL: results chip {texts['chip']!r} or run {texts['run']!r} is wrong")
        return None
    results_texts = (
        [texts["headline"], texts["chip"], texts["run"], texts["open_folder"]]
        + texts["criteria"] + texts["not_checked"]
    )
    # S12: how to run it; Run is honest about the missing runner seam.
    window.open_screen("S12")
    run_page = window.content_box.get_first_child()
    if run_page.texts["instructions"] != "python3 main.py" \
            or run_page.run_button.get_sensitive():
        print("FAIL: the run screen instructions or the honest gate are wrong")
        return None
    window.run_runner = lambda: None
    window.open_screen("S12")
    run_page = window.content_box.get_first_child()
    if not run_page.run_button.get_sensitive():
        print("FAIL: Run stays disabled with a runner")
        return None
    run_page.run_button.emit("clicked")
    run_texts = [run_page.texts["title"], run_page.texts["chip"],
                 run_page.texts["instructions"], run_page.texts["note"]]
    return build_texts + results_texts + run_texts


def main() -> int:
    if not app.HAVE_GTK:
        print("SKIP: GTK 4 / libadwaita not available on this machine")
        return 77

    failures = 0

    # -- the window and its navigation -------------------------------------
    from studio.ui.app import StudioWindow

    window = StudioWindow()
    # The launch path a real person takes: activating the application
    # must show the window and land on the home screen. (A window
    # presented before the main loop never shows - GLib only warns -
    # and the widget checks below never exercise this path on their own.)
    window.app.emit("activate")
    if not window.window.get_visible():
        print("FAIL: activating the application does not show the window")
        return 1
    if window.content_box.get_first_child() is None:
        print("FAIL: the launch screen (home) never rendered")
        return 1
    # 10.1: the bound accelerators come from the map's own rows, on the
    # application, where every one of them also exists as a button.
    from studio.ui import keys

    for row in keys.window_rows():
        if not row["bound"]:
            continue
        expected_accels = [keys.norm_accel(keys.gtk_accel(k)) for k in row["keys"]]
        got = [keys.norm_accel(a) for a in window.app.get_accels_for_action(row["bound"])]
        if [a.lower() for a in got] != [a.lower() for a in expected_accels]:
            print(f"FAIL: accels for {row['bound']} are {got}, "
                  f"expected {expected_accels} (the map's own row)")
            return 1
    expected = set(screens.NAVIGATION.keys())
    if set(window.sidebar_rows.keys()) != expected:
        print(f"FAIL: sidebar screens {sorted(window.sidebar_rows.keys())} != {sorted(expected)}")
        return 1
    for screen_id in sorted(expected):
        title = window.open_screen(screen_id)
        if window.sidebar_rows[screen_id].get_label() != title:
            print(f"FAIL: sidebar label for {screen_id} does not match the screen title")
            return 1

    # -- home: the four kinds of work, really rendered ---------------------
    window.open_screen("home")
    content = window.content_box.get_first_child()
    texts = content.texts
    if texts["jobs"] != list(screens.JOB_TYPES):
        print("FAIL: home screen jobs do not match the screen data")
        return 1
    if len(content.job_buttons) != len(screens.JOB_TYPES):
        print("FAIL: home screen did not build one button per kind of work")
        return 1
    failures += check_clean(texts["jobs"] + [texts["title"], texts["hint"]], "home")

    # -- models: a fixture catalog rendered with honest labels --------------
    with tempfile.TemporaryDirectory() as tmp:
        catalog, models_dir = write_fixture(Path(tmp))
        window = StudioWindow(catalog_path=catalog, models_dir=models_dir)
        window.open_screen("models")
        content = window.content_box.get_first_child()
        texts = content.texts
        if len(texts["rows"]) != 1:
            print(f"FAIL: expected 1 model row, got {len(texts['rows'])}")
            return 1
        row = texts["rows"][0]
        if row["title"] != "Smoke Test Model":
            print(f"FAIL: row title is {row['title']!r}")
            return 1
        honest_fits = ("Fits; speed not measured here yet", "Too big for this computer",
                       "Works well", "Works but slowly")
        if row["fit"] not in honest_fits:
            print(f"FAIL: fit label {row['fit']!r} is not an honest label")
            return 1
        if row["button"] != "Download" or not content.download_buttons[0].get_sensitive():
            print("FAIL: a missing model must show an enabled Download button")
            return 1
        failures += check_clean(
            [row["title"], row["purpose"], row["size"], row["licence"], row["fit"]],
            "models",
        )

        # The first-run guide (S1): six steps over the real computer check.
        window.first_run_step = 1
        window.open_screen("S1")
        page = window.content_box.get_first_child()
        if page.texts["title"] != "Welcome" or \
                not page.texts["get_started"]:
            print("FAIL: the first-run guide opens on Welcome")
            return 1
        page.buttons[0].emit("clicked")  # Get started
        if window.first_run_step != 2 or window.current_screen != "S1":
            print(f"FAIL: Get started landed on step "
                  f"{window.first_run_step}, screen {window.current_screen!r}")
            return 1
        page = window.content_box.get_first_child()
        texts = page.texts
        if texts["step_line"] != "Step 2 of 6" or len(texts["rows"]) != 5:
            print(f"FAIL: the check step shows {texts['step_line']!r} and "
                  f"{len(texts['rows'])} rows")
            return 1
        if not texts["verdict"]:
            print("FAIL: the check step has no verdict")
            return 1
        failures += check_clean(
            [texts["title"], texts["step_line"], texts["intro"],
             texts["checking"], texts["verdict"], texts["ready"], texts["can"],
             texts["cannot"], texts["start"]]
            + [f"{name}: {value}" for name, value in texts["rows"]],
            "first-run",
        )
        for _step in range(4):  # walk to step 6, re-reading the page
            page.buttons[0].emit("clicked")
            page = window.content_box.get_first_child()
        if window.first_run_step != 6 or \
                "Start my first project" != page.texts["start"]:
            print(f"FAIL: continuing landed on step {window.first_run_step}")
            return 1
        if not page.texts["rows"]:
            print("FAIL: step 6 lost the computer check rows")
            return 1
        window.first_run_step = 1  # leave the guide as we found it

        # -- every spec screen renders something honest ----------------------
        # A fresh window: each screen shows real content or a placeholder
        # that says the widget work isn't done. Nothing may crash, and at
        # least one data-dependent screen must still show its placeholder.
        placeholders = 0
        for sid in sorted(screens.SCREENS):
            window.open_screen(sid)
            content = window.content_box.get_first_child()
            if content is None or not hasattr(content, "texts"):
                print(f"FAIL: screen {sid} renders nothing")
                return 1
            if "isn't built yet" in content.texts["title"]:
                placeholders += 1
        if placeholders == 0:
            print("FAIL: a fresh window should still have honest placeholders")
            return 1

    # -- review, build and results through the real flow -------------------
    flow = make_flow()
    if flow is None:
        return 1
    lines = review_lines(flow)
    if lines is None:
        return 1
    failures += check_clean(lines, "review")
    more = build_and_results_lines(window, flow)
    if more is None:
        return 1
    failures += check_clean(more, "build/results")

    # -- connect (S18): a real click-through against a loopback server -----
    from fakes import MockServer

    server = MockServer()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            window = StudioWindow(connections_path=Path(tmp) / "config")
            window.open_screen("S18")
            page = window.content_box.get_first_child()
            page.entries["name"].set_text("Test app")
            page.entries["address"].set_text(server.base_url)
            page.test_button.emit("clicked")
            line = page.result_label.get_text()
            if "Connected to Test app" not in line or "models were found" not in line:
                print(f"FAIL: the connect test line is {line!r}")
                return 1
            if not page.save_button.get_sensitive():
                print("FAIL: Save is not enabled after a verified test")
                return 1
            page.save_button.emit("clicked")
            if page.result_label.get_text() != "Saved.":
                print("FAIL: the save did not confirm")
                return 1
            saved = window._connections_store().load()
            if not saved or saved[0].name != "Test app":
                print("FAIL: the verified connection was not saved")
                return 1
            # An address outside this computer is refused with the honest message.
            page.entries["address"].set_text("http://example.com:1234")
            page.test_button.emit("clicked")
            refusal = page.result_label.get_text()
            if "Connections are for apps on this computer" not in refusal:
                print(f"FAIL: a non-local address was not refused honestly: {refusal!r}")
                return 1
            if page.save_button.get_sensitive():
                print("FAIL: Save is enabled after a refused test")
                return 1
            sweep = [page.texts["title"], page.texts["hint"], page.texts["name"],
                     page.texts["address"], page.texts["key"], page.texts["test"],
                     page.texts["save"], line, refusal]
            sweep += [row["line"] for row in page.texts["saved"]]
            failures += check_clean(sweep, "connect")  # KNOWN_APPS names are data
    finally:
        server.stop()

    # -- the three widget remainders: the no-keyring dialog (S18), the
    # settings look button (S19), the native folder chooser (S26) ---------
    import gi

    gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk

    with tempfile.TemporaryDirectory() as tmp:
        window = StudioWindow(
            models_dir=Path(tmp) / "models",
            connections_path=Path(tmp) / "config",
        )
        window.open_screen("S18")
        page = window.content_box.get_first_child()
        page.no_keyring_button.emit("clicked")
        dialog = getattr(window, "_no_keyring_dialog", None)
        if not isinstance(dialog, Gtk.Dialog):
            print("FAIL: the no-keyring button opened no dialog")
            return 1
        labels = []
        child = dialog.get_content_area().get_first_child()
        while child is not None:
            if isinstance(child, Gtk.Label):
                labels.append(child.get_text())
            child = child.get_next_sibling()
        if views.no_keyring_dialog_texts()["body"] not in labels:
            print("FAIL: the no-keyring dialog lost the bound message")
            return 1
        dialog.response(Gtk.ResponseType.CLOSE)

        window.open_screen("S19")
        page = window.content_box.get_first_child()
        page.look_button.emit("clicked")
        result = page.look_result.get_text()
        if views.LABELS["look_result_none"] not in result:
            print(f"FAIL: the look result line is {result!r}")
            return 1

        window.open_screen("S26")
        page = window.content_box.get_first_child()
        page.browse_button.emit("clicked")
        chooser = getattr(window, "_folder_chooser", None)
        if not isinstance(chooser, Gtk.FileChooserNative) or \
                chooser.get_action() != Gtk.FileChooserAction.SELECT_FOLDER:
            print("FAIL: S26's browse did not build the native chooser")
            return 1
        if chooser.texts["title"] != screens.SCREENS["S26"]["title"]:
            print("FAIL: the chooser is not titled with S26's title")
            return 1
        chooser.destroy()

    # -- starters (S16) and the problem screen (S9) --------------------------
    from studio.problems import engine_stopped

    window.open_screen("S16")
    page = window.content_box.get_first_child()
    if len(page.texts["cards"]) != 10 or \
            page.texts["cards"][6]["title"] != "File-organising script":
        print(f"FAIL: the starters screen shows {len(page.texts['cards'])} cards")
        return 1
    page.use_buttons[6].emit("clicked")  # opens the request screen pre-filled
    if window.current_screen != "S2":
        print(f"FAIL: Use this starter landed on {window.current_screen!r}")
        return 1
    page = window.content_box.get_first_child()
    if "Tidy a folder by rules you set" not in page.request_entry.get_text() \
            or window.current_job != "Build a script":
        print(f"FAIL: the starter pre-fill is {page.request_entry.get_text()!r} "
              f"with job {window.current_job!r}")
        return 1
    window.problem_message = engine_stopped()
    window.open_screen("S9")
    page = window.content_box.get_first_child()
    if "ENGINE-STOPPED" not in page.texts["code"] or \
            "out of memory" not in page.texts["what_happened"]:
        print(f"FAIL: the problem screen shows {page.texts['what_happened']!r}")
        return 1
    if page.try_button.get_sensitive():
        print("FAIL: Try again is enabled without a seam")
        return 1
    window.try_again_runner = lambda: None
    window.open_screen("S9")
    page = window.content_box.get_first_child()
    if not page.try_button.get_sensitive():
        print("FAIL: Try again stays disabled with a seam")
        return 1
    page.settings_button.emit("clicked")
    if window.current_screen != "S19":
        print(f"FAIL: Open settings landed on {window.current_screen!r}")
        return 1
    window.open_screen("S9")
    page = window.content_box.get_first_child()
    failures += check_clean(
        [page.texts["title"], page.texts["what_happened"], page.texts["why"],
         page.texts["what_to_do"], page.texts["code"], page.texts["note"],
         page.texts["try_again"], page.texts["choose_model"],
         page.texts["open_settings"], page.texts["stop_building"]],
        "problem",
    )

    # -- welcome back (S22), save and share (S23), report (S24), about (S25)
    from studio.storage import Event

    with tempfile.TemporaryDirectory() as dtmp:
        dwin = StudioWindow(store_path=Path(dtmp) / "studio.db",
                              connections_path=Path(dtmp) / "config")
        store = dwin._store()
        store.upsert_project("w1", "Bakery orders", str(Path(dtmp) / "w"),
                             "paused", "2026-11-30T09:00:00Z",
                             "2026-11-30T11:00:00Z")
        store.append_event(Event(project_id="w1", seq=1,
                                 time="2026-11-30T10:00:00Z",
                                 kind="piece.failed",
                                 details={"code": "PIECE-FAILING"}))
        dwin.open_screen("S22")
        page = dwin.content_box.get_first_child()
        if len(page.texts["rows"]) != 1 or \
                "Bakery orders stopped unexpectedly" not in page.texts["rows"][0]["line"]:
            print(f"FAIL: welcome back shows {page.texts['rows']}")
            return 1
        if page.continue_buttons[0].get_sensitive():
            print("FAIL: Continue is enabled without the build connection")
            return 1
        dwin.open_screen("S23")
        page = dwin.content_box.get_first_child()
        if page.save_button.get_sensitive():
            print("FAIL: Save is enabled without a writer")
            return 1

        def write_share(archive=True, report=True, keep_note=True):
            import zipfile
            with zipfile.ZipFile(Path(dtmp) / "Bakery orders.zip", "w") as z:
                z.writestr("README.md", "# Bakery orders\n" if keep_note else "")
            (Path(dtmp) / "report.md").write_text("# The report\n")

        dwin.share_writer = write_share
        dwin.open_screen("S23")
        page = dwin.content_box.get_first_child()
        if not page.save_button.get_sensitive():
            print("FAIL: Save stays disabled with a writer")
            return 1
        page.save_button.emit("clicked")
        if not (Path(dtmp) / "Bakery orders.zip").exists() or \
                not (Path(dtmp) / "report.md").exists():
            print("FAIL: the share writer wrote nothing")
            return 1
        dwin.open_screen("S24")
        page = dwin.content_box.get_first_child()
        if not any("App version" in line for line in page.texts["included"]):
            print(f"FAIL: the problem report shows {page.texts['included']}")
            return 1
        written = []

        def write_report(text, helpers):
            written.append(text)

        dwin.problem_writer = write_report
        dwin.open_screen("S24")
        page = dwin.content_box.get_first_child()
        page.helpers_switch.set_active(True)
        page.save_button.emit("clicked")
        if not written or "PIECE-FAILING" not in written[0] or \
                "helpers' work" not in written[0]:
            print(f"FAIL: the redacted report is {written}")
            return 1
        failures += check_clean(
            [page.texts["title"], page.texts["explain"],
             page.texts["included_heading"], page.texts["not_included"],
             page.texts["not_included_items"], page.texts["include_helpers"],
             page.texts["helpers_warn"], page.texts["save_the_file"],
             page.texts["note"]]
            + page.texts["included"],
            "problem report",
        )
        dwin.open_screen("S25")
        page = dwin.content_box.get_first_child()
        if not page.texts["version"] or "AI assistance" not in page.texts["ai_note"] \
                or not page.texts["licences"]:
            print(f"FAIL: the about screen shows {page.texts['version']!r}")
            return 1
        failures += check_clean(
            [page.texts["title"], page.texts["version"], page.texts["ai_note"],
             page.texts["licences_heading"], page.texts["support"]]
            + page.texts["licences"],
            "about",
        )

    # -- help (S21) and the code view (S11) ----------------------------------
    window.open_screen("S21")
    page = window.content_box.get_first_child()
    if len(page.texts["rows"]) != 17 or not page.texts["chosen_body"]:
        print(f"FAIL: the help screen shows {len(page.texts['rows'])} topics")
        return 1
    page.search_entry.set_text("restore point")
    page.search_button.emit("clicked")
    page = window.content_box.get_first_child()
    if page.texts["rows"] != ["Words used in this app"]:
        print(f"FAIL: the help search shows {page.texts['rows']}")
        return 1
    page.topic_buttons[0].emit("clicked")
    page = window.content_box.get_first_child()
    if page.texts["chosen_title"] != "Words used in this app" or \
            "restore point" not in " ".join(page.texts["chosen_body"]).lower():
        print(f"FAIL: the help topic shows {page.texts['chosen_title']!r}")
        return 1
    failures += check_clean(
        [page.texts["title"], page.texts["search"], page.texts["search_hint"],
         page.texts["body_heading"], page.texts["chosen_title"]]
        + page.texts["chosen_body"] + page.texts["rows"],
        "help",
    )

    with tempfile.TemporaryDirectory() as ctmp:
        (Path(ctmp) / "app").mkdir()
        (Path(ctmp) / "app" / "store.py").write_text("ORDERS = []\n")
        window.build_bp = flow.blueprint
        window.build_folder = Path(ctmp)
        window.selected_file = "app/store.py"
        window.open_screen("S11")
        page = window.content_box.get_first_child()
        if "app/store.py" not in page.texts["files"] or \
                "ORDERS = []" not in page.texts["content"]:
            print(f"FAIL: the code screen shows {page.texts['files']} "
                  f"and {page.texts['content']!r}")
            return 1
        if "k1" not in page.texts["about"].get("piece", ""):
            print(f"FAIL: the about panel shows {page.texts['about']}")
            return 1
        page.file_buttons[1].emit("clicked")  # switch to the second file
        page = window.content_box.get_first_child()
        if page.texts["selected"] != "app/rules.py":
            print(f"FAIL: the code screen stayed on {page.texts['selected']!r}")
            return 1
        if not page.texts["note"]:  # that file was never written on disk
            print("FAIL: a missing file did not say so")
            return 1
        failures += check_clean(
            [page.texts["title"], page.texts["headings"][0],
             page.texts["headings"][1], page.texts["note"], page.texts["empty"]]
            + page.texts["files"],
            "code",
        )
    window.build_bp = None
    window.build_folder = None

    # -- change (S14): the plan card through the real change layer ---------
    from studio.change import ChangePlan, plan_change

    fixture_plan_reply = json.dumps({
        "pieces_to_change": ["k1"],
        "new_pieces": [{"title": "Correct totals", "purpose": "recompute the week",
                        "files": ["app/orders.py"]}],
        "contracts_changed": [], "contracts_new": ["c9"],
        "checks_to_add": ["the totals match the week's orders"],
    })
    cand = {"files": ["app/orders.py"],
            "contracts": [{"id": "c1", "piece": "k1", "file": "app/orders.py",
                           "signature": {"name": "weekly_orders_summary"}}]}
    with tempfile.TemporaryDirectory() as tmp:
        plan = plan_change(ScriptedEngine([fixture_plan_reply]),
                           "Fix the wrong totals", "fix", cand)
        window = StudioWindow(connections_path=Path(tmp) / "config")
        window.change_plan = plan
        window.open_screen("S14")
        content = window.content_box.get_first_child()
        texts = content.texts
        if "Fix a problem" not in texts["kind"] or not texts["can_build"]:
            print(f"FAIL: the change card is wrong: {texts['kind']!r}, "
                  f"can_build={texts['can_build']}")
            return 1
        if not content.build_button.get_sensitive():
            print("FAIL: Build the change is disabled on a clean plan")
            return 1
        # A plan with problems renders them and disables the button.
        broken = ChangePlan(kind="fix", request="Fix the wrong totals",
                            problems=["The change plan does not name any piece to build."])
        window.change_plan = broken
        window.open_screen("S14")
        content = window.content_box.get_first_child()
        if content.build_button.get_sensitive() or not content.texts["problems"]:
            print("FAIL: a broken plan must disable Build and show its problems")
            return 1
        failures += check_clean(
            [texts["title"], texts["kind"], texts["request"], texts["card"],
             texts["separate_copy"], texts["build_button"]]
            + texts["changed"] + texts["rebuild"] + texts["new_pieces"]
            + texts["checks"],
            "change",
        )

    # -- the request path: Home -> S2 -> S3 -> S4, the app's main loop -----
    with tempfile.TemporaryDirectory() as tmp:
        window = StudioWindow(connections_path=Path(tmp) / "config",
                              store_path=Path(tmp) / "studio.db",
                              projects_root=Path(tmp) / "Projects")
        window.engine_provider = lambda: (ScriptedEngine(list(PLANNER_REPLIES)),
                                          "mock")
        window.open_screen("home")
        home = window.content_box.get_first_child()
        home.job_buttons[0].emit("clicked")  # a kind of work chosen
        if window.current_screen != "S2":
            print(f"FAIL: choosing a job landed on {window.current_screen!r}, not S2")
            return 1
        page = window.content_box.get_first_child()
        if page.texts["job"] != home.texts["jobs"][0]:
            print("FAIL: the request screen does not carry the chosen job")
            return 1
        page.request_entry.set_text(
            "Track orders for my bakery. It should keep a customer list "
            "and a weekly summary."
        )
        page.continue_button.emit("clicked")
        if window.current_screen != "S3":
            print(f"FAIL: Continue landed on {window.current_screen!r}, not S3")
            return 1
        page = window.content_box.get_first_child()
        if page.plan_button.get_sensitive():
            print("FAIL: Make a blueprint is enabled before the questions are answered")
            return 1
        answers = {"kind": "app", "size": "small"}
        for qid, entry in page.question_entries.items():
            entry.set_text(answers.get(qid, "the shop"))
        page.save_button.emit("clicked")  # re-render with the answers saved
        page = window.content_box.get_first_child()
        if not page.plan_button.get_sensitive():
            print("FAIL: Make a blueprint is still disabled with the flow ready")
            return 1
        page.plan_button.emit("clicked")  # the planner, then the review screen
        if window.current_screen != "S4":
            print(f"FAIL: Make a blueprint landed on {window.current_screen!r}, not S4")
            return 1
        review = window.content_box.get_first_child()
        if not review.texts["pieces"]:
            print("FAIL: the review after the request path shows no pieces")
            return 1
        failures += check_clean(
            [page.texts["title"], page.texts["save"], page.texts["plan_button"]]
            + [row["text"] for row in page.texts["rows"]],
            "request path",
        )

        # The contract screen (S6) from the review's contract buttons.
        if not review.contract_buttons:
            print("FAIL: the review shows no contract buttons")
            return 1
        review.contract_buttons[0].emit("clicked")
        if window.current_screen != "S6":
            print(f"FAIL: a contract button landed on "
                  f"{window.current_screen!r}, not S6")
            return 1
        page = window.content_box.get_first_child()
        if "Save an order" not in page.texts["name"] or                 "def save_order" not in page.texts["as_code"] or                 "Piece 1" not in page.texts["used_by"]:
            print(f"FAIL: the contract screen shows {page.texts['name']!r}, "
                  f"{page.texts['used_by']!r}")
            return 1
        failures += check_clean(
            [page.texts["title"], page.texts["name"], page.texts["plain"],
             page.texts["inputs"], page.texts["outputs"], page.texts["errors"],
             page.texts["example"], page.texts["offered_by"],
             page.texts["used_by"], page.texts["edit_note"]],
            "contract",
        )
        window.open_screen("S4")
        review = window.content_box.get_first_child()

        # Start without a model connection shows the problem honestly.
        window.engine_provider = None
        review.start_button.emit("clicked")
        if window.current_screen != "S9":
            print(f"FAIL: Start without a model landed on "
                  f"{window.current_screen!r}, not S9")
            return 1
        page = window.content_box.get_first_child()
        if "no AI model connected" not in page.texts["what_happened"]:
            print(f"FAIL: the no-model problem shows "
                  f"{page.texts['what_happened']!r}")
            return 1
        # Start with a model: the project, its folder, the build session.
        window.engine_provider = lambda: (ScriptedEngine(list(PLANNER_REPLIES)),
                                          "mock")

        def run_build(driver):
            pieces = driver.bp.pieces_in_order()
            driver.emit("piece.ready", {"piece": pieces[0].id})
            driver.emit("piece.accepted", {"piece": pieces[0].id})

        window.build_runner = run_build
        window.open_screen("S4")
        review = window.content_box.get_first_child()
        review.start_button.emit("clicked")
        if window.current_screen != "S7":
            print(f"FAIL: Start landed on {window.current_screen!r}, not S7")
            return 1
        page = window.content_box.get_first_child()
        if "1 of" not in page.texts["progress"]:
            print(f"FAIL: the build screen shows {page.texts['progress']!r}")
            return 1
        records = window._store().projects()
        if len(records) != 1 or records[0]["status"] != "building":
            print(f"FAIL: the store has {records}")
            return 1
        if not Path(records[0]["folder"]).exists():
            print(f"FAIL: the project folder was not scaffolded at "
                  f"{records[0]['folder']!r}")
            return 1
        failures += check_clean(
            [page.texts["title"], page.texts["progress"]]
            + page.texts["needs_you"]
            + [f"{r['label']}: {r['title']} {r['status_word']}"
               for r in page.texts["rows"]],
            "start build",
        )

    # -- projects (S15) and history (S13) through the real store -----------
    from studio.events import Event
    from studio.storage import Store

    with tempfile.TemporaryDirectory() as tmp:
        window = StudioWindow(store_path=Path(tmp) / "studio.db",
                              connections_path=Path(tmp) / "config")
        store = window._store()
        store.upsert_project("p1", "Bakery orders", str(Path(tmp) / "a"),
                             "done", "2026-11-30T10:00:00Z", "2026-11-30T12:00:00Z")
        store.upsert_project("p2", "Note export", str(Path(tmp) / "b"),
                             "paused", "2026-11-30T09:00:00Z", "2026-11-30T11:00:00Z")
        store.append_event(Event(project_id="p1", seq=1,
                                 time="2026-11-30T10:00:00Z",
                                 kind="piece.accepted", details={}))
        store.append_event(Event(project_id="p1", seq=2,
                                 time="2026-11-30T10:05:00Z",
                                 kind="needs_you.raised", details={}))
        window.open_screen("S15")
        page = window.content_box.get_first_child()
        texts = page.texts
        if len(texts["rows"]) != 2 or "Projects use" not in texts["footer"]:
            print(f"FAIL: the projects screen shows {len(texts['rows'])} rows")
            return 1
        built_index = texts["filters"].index("Built")
        page.filter_buttons[built_index].emit("clicked")  # re-render filtered
        texts = window.content_box.get_first_child().texts
        if [r["name"] for r in texts["rows"]] != ["Bakery orders"]:
            print(f"FAIL: the Built filter shows {texts['rows']}")
            return 1
        window.history_project_id = "p1"
        window.open_screen("S13")
        page = window.content_box.get_first_child()
        if len(page.texts["rows"]) != 2:
            print(f"FAIL: the history shows {len(page.texts['rows'])} of 2 events")
            return 1
        if "A piece was accepted" not in page.texts["rows"][0]:
            print(f"FAIL: the history line is {page.texts['rows'][0]!r}")
            return 1
        failures += check_clean(
            [texts["title"], texts["footer"], texts["open_folder"]]
            + [row["line"] for row in texts["rows"]]
            + [page.texts["title"]] + page.texts["rows"],
            "projects/history",
        )

        # -- settings (S19), privacy (S20), open a folder (S26) -------------
        from studio.connections import Connection

        window.open_screen("S19")
        page = window.content_box.get_first_child()
        if len(page.texts["folders"]) != 3 or not page.texts["memory_free"]:
            print(f"FAIL: the settings screen shows {page.texts['folders']}")
            return 1
        if page.delete_button.get_sensitive():
            print("FAIL: Delete all my data is enabled")
            return 1
        page.switches[1].set_active(True)  # persists through the store
        if window._store().get_setting("warn_battery", "off") != "on":
            print("FAIL: the battery switch did not persist")
            return 1
        page.privacy_button.emit("clicked")
        if window.current_screen != "S20":
            print(f"FAIL: Privacy activity landed on {window.current_screen!r}")
            return 1
        page = window.content_box.get_first_child()
        if page.texts["rows"] or not page.texts["empty"]:
            print(f"FAIL: the privacy screen shows {page.texts['rows']}")
            return 1
        if page.clear_button.get_sensitive():
            print("FAIL: Clear this list is enabled with no history to clear")
            return 1
        window._connections_store().add(Connection(
            name="LM Studio", base_url="http://127.0.0.1:1234"))
        window.open_screen("S20")
        page = window.content_box.get_first_child()
        if len(page.texts["rows"]) != 1 or "LM Studio" not in page.texts["rows"][0]:
            print(f"FAIL: the privacy screen shows {page.texts['rows']}")
            return 1
        window.open_screen("S26")
        page = window.content_box.get_first_child()
        page.folder_entry.set_text(str(Path(tmp) / "tiny"))
        (Path(tmp) / "tiny").mkdir(exist_ok=True)
        (Path(tmp) / "tiny" / "pyproject.toml").write_text(
            '[project]\nname = "tiny"\nversion = "0.1.0"\n')
        page.use_button.emit("clicked")  # adopts the folder, then reports
        page = window.content_box.get_first_child()
        if not page.texts.get("language_line") or \
                "Python" not in page.texts["language_line"]:
            print(f"FAIL: the open-folder report shows "
                  f"{page.texts.get('language_line')!r}")
            return 1
        page.folder_entry.set_text(str(Path(tmp) / "nowhere"))
        page.use_button.emit("clicked")
        page = window.content_box.get_first_child()
        if not page.texts["problems"]:
            print("FAIL: a missing folder did not produce an honest problem")
            return 1
        failures += check_clean(
            [page.texts["title"], page.texts["folder_label"],
             page.texts["use_project"]]
            + page.texts["problems"],
            "open folder",
        )

    if failures:
        return 1
    print("OK: window, home, the request path through Start with a real "
          "build session, contracts, starters, models, review, build, code, "
          "piece detail, needs-you with an answer, results, run, problem, "
          "help, connect, change, welcome back, save and share, report, "
          "about, projects, history, settings, privacy and open-folder "
          "screens all asserted; every rendered string passes the writing "
          "rules")
    return 0


if __name__ == "__main__":
    sys.exit(main())
