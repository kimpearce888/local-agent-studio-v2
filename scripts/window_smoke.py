"""A real display smoke test for the GTK window (bring-up, run in CI).

Runs under Xvfb on a machine with GTK 4 and libadwaita installed. Builds
the actual window, checks the five navigation entries against the screen
data, and opens every navigation screen. Without the desktop libraries
it exits 77 (skipped) so headless environments are honest, not failing.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from studio.ui import app, screens


def main() -> int:
    if not app.HAVE_GTK:
        print("SKIP: GTK 4 / libadwaita not available on this machine")
        return 77
    from studio.ui.app import StudioWindow

    window = StudioWindow()
    expected = set(screens.NAVIGATION.keys())
    built = set(window.sidebar_rows.keys())
    if built != expected:
        print(f"FAIL: sidebar screens {sorted(built)} != navigation {sorted(expected)}")
        return 1
    for screen_id in sorted(expected):
        title = window.open_screen(screen_id)
        if not title:
            print(f"FAIL: screen {screen_id} has no title")
            return 1
        if window.sidebar_rows[screen_id].get_label() != title:
            print(f"FAIL: sidebar label for {screen_id} does not match the screen title")
            return 1
    print(f"OK: window built; {len(expected)} navigation screens open cleanly")
    return 0


if __name__ == "__main__":
    sys.exit(main())
