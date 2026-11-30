"""The GTK 4 / libadwaita interface (spec 4-5, PRD 14).

This module imports PyGObject from the system at runtime (DST-1: the
packages depend on the system's GTK 4, libadwaita, GtkSourceView 5 and
VTE). In a headless build environment the import fails, and the failure is
honest: the app refuses to start with a clear message instead of pretending.
All wording lives in ``screens.py`` and ``views.py`` as data so the writing
rules can be checked without a display.
"""

from __future__ import annotations

from . import screens, views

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

    def __init__(self, catalog_path=None, models_dir=None):
        require_gtk()
        self.app = Adw.Application(application_id="io.github.kimpearce888.LocalAgentStudio")
        self.window = Adw.ApplicationWindow(
            default_width=1200, default_height=760, title="Local Agent Studio"
        )
        self.catalog_path = catalog_path  # None -> the default location
        self.models_dir = models_dir  # None -> the default location
        self.current_screen: str = ""
        # The build session (S7/S10): set by Start building; None means the
        # screens honestly fall back to the placeholder.
        self.build_bp = None
        self.build_state = None
        self.build_report = None
        self.content_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.root_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.sidebar_rows = {}
        self._build_sidebar()
        self.root_box.append(self.content_box)
        self.window.set_content(self.root_box)

    def _build_sidebar(self) -> None:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.set_size_request(200, -1)
        header = Adw.HeaderBar()
        title = Adw.WindowTitle()
        title.set_title("Local Agent Studio")
        header.set_title_widget(title)
        box.append(header)
        for screen_id, screen in screens.NAVIGATION.items():
            row = Gtk.Button(label=screen["title"])
            row.add_css_class("flat")
            row.connect("clicked", lambda _b, sid=screen_id: self.open_screen(sid))
            self.sidebar_rows[screen_id] = row
            box.append(row)
        self.root_box.append(box)

    def open_screen(self, screen_id: str) -> str:
        """Show a screen; returns its title (kept data-driven for tests).

        Accepts both the navigation ids from the sidebar ('home') and the
        spec screen numbers ('S2'); anything else is a loud error. The
        content area is rebuilt from the data for every bound screen;
        screens whose widgets aren't built yet show an honest placeholder.
        """
        screen = screens.SCREENS.get(screen_id) or screens.NAVIGATION.get(screen_id)
        if screen is None:
            raise KeyError(f"no screen named {screen_id}")
        self.current_screen = screen_id
        self._set_content(screen_id)
        return screen["title"]

    def _set_content(self, screen_id: str) -> None:
        while self.content_box.get_first_child() is not None:
            child = self.content_box.get_first_child()
            self.content_box.remove(child)
        if screen_id == "home":
            content = views.build_home_screen()
        elif screen_id in ("models", "S17"):
            data = self._models_data()
            content = views.build_models_screen(data["rows"], note=data["note"])
        elif screen_id in ("build", "S7") and self.build_bp is not None:
            content = views.build_build_screen(self.build_bp, self.build_state)
        elif screen_id in ("results", "S10") and self.build_report is not None:
            content = views.build_results_screen(self.build_report)
        else:
            content = views.build_placeholder_screen()
        self.content_box.append(content)

    def _models_data(self) -> dict:
        """Catalog entries through the computer check, honestly labelled."""
        from pathlib import Path

        from .. import computer_check, models as models_data, paths

        catalog = Path(self.catalog_path) if self.catalog_path else (
            paths.data_dir() / "catalog.json"
        )
        models_root = Path(self.models_dir) if self.models_dir else paths.models_dir()
        entries, note = ([], "")
        if catalog.exists():
            entries, note = models_data.load_entries(catalog)
        summary = computer_check.run_check()
        rows = models_data.model_rows(
            entries,
            models_root,
            summary.usable_gb,
            summary.test_load_wps,  # 0.0 until the test load ran: no invented speed
            summary.working_space_cap,
        )
        return {"rows": rows, "note": note}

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
