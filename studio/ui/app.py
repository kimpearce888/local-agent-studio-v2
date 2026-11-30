"""The GTK 4 / libadwaita interface (spec 4-5, PRD 14).

This module imports PyGObject from the system at runtime (DST-1: the
packages depend on the system's GTK 4, libadwaita, GtkSourceView 5 and
VTE). In a headless build environment the import fails, and the failure is
honest: the app refuses to start with a clear message instead of pretending.
All wording lives in ``screens.py`` as data so the writing rules can be
checked without a display.
"""

from __future__ import annotations

from . import screens

try:  # PyGObject comes from the system package, never from pip
    import gi  # noqa: F401

    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    from gi.repository import Adw, GLib, Gtk  # noqa: F401

    HAVE_GTK = True
except (ImportError, ValueError):  # ValueError: required version not available
    HAVE_GTK = False


def require_gtk() -> None:
    if not HAVE_GTK:
        raise RuntimeError(
            "The desktop libraries (GTK 4 and libadwaita) are not available. "
            "Install the app with its system packages, or run the engine and "
            "tests, which work everywhere."
        )


class StudioWindow:
    """The main window: header bar, sidebar, content area (spec 4)."""

    def __init__(self):
        require_gtk()
        self.app = Adw.Application(application_id="io.github.kimpearce888.LocalAgentStudio")
        self.window = Adw.ApplicationWindow(
            default_width=1200, default_height=760, title="Local Agent Studio"
        )
        self.navigation = Adw.NavigationView()
        self.sidebar_rows = {}
        self._build_sidebar()

    def _build_sidebar(self) -> None:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        header = Adw.HeaderBar()
        title = Adw.WindowTitle()
        title.set_title("Local Agent Studio")
        header.set_title_widget(title)
        box.append(header)
        for screen_id, screen in screens.NAVIGATION.items():
            row = Gtk.Button(label=screen["title"])
            row.add_css_class("flat")
            self.sidebar_rows[screen_id] = row
            box.append(row)
        self.window.set_content(box)

    def open_screen(self, screen_id: str) -> str:
        """Show a screen; returns its title (kept data-driven for tests).

        Accepts both the navigation ids from the sidebar ('home') and the
        spec screen numbers ('S2'); anything else is a loud error.
        """
        screen = screens.SCREENS.get(screen_id) or screens.NAVIGATION.get(screen_id)
        if screen is None:
            raise KeyError(f"no screen named {screen_id}")
        return screen["title"]

    def run(self) -> int:
        require_gtk()
        self.window.present()
        return self.app.run(None)


def main() -> int:
    require_gtk()
    window = StudioWindow()
    return window.run()


if __name__ == "__main__":
    main()

__all__ = ["StudioWindow", "main", "require_gtk", "HAVE_GTK"]
