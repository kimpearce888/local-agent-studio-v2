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

from studio.ui import app, screens, views
from studio.words import scan_for_banned_words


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


def review_screen_texts():
    """The review screen through the real flow, with the scripted engine."""
    sys.path.insert(0, str(ROOT / "tests"))  # test modules import siblings top-level
    from fakes import ScriptedEngine
    from test_flows import PLANNER_REPLIES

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


def main() -> int:
    if not app.HAVE_GTK:
        print("SKIP: GTK 4 / libadwaita not available on this machine")
        return 77

    failures = 0

    # -- the window and its navigation -------------------------------------
    from studio.ui.app import StudioWindow

    window = StudioWindow()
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

        # -- an unbound screen is an honest placeholder --------------------
        window.open_screen("projects")
        content = window.content_box.get_first_child()
        if "isn't built yet" not in content.texts["title"]:
            print("FAIL: the unbound screen is not an honest placeholder")
            return 1

    # -- the review screen through the real flow ---------------------------
    lines = review_screen_texts()
    if lines is None:
        return 1
    failures += check_clean(lines, "review")

    if failures:
        return 1
    print("OK: window, home, models, placeholder and review screens all asserted; "
          "every rendered string passes the writing rules")
    return 0


if __name__ == "__main__":
    sys.exit(main())
