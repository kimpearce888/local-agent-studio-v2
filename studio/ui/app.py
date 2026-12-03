"""The GTK 4 / libadwaita interface (spec 4-5, PRD 14; D1 graphical-only
Linux app, D2 what the product builds).

This module imports PyGObject from the system at runtime (DST-1: the
packages depend on the system's GTK 4, libadwaita, GtkSourceView 5 and
VTE). In a headless build environment the import fails, and the failure is
honest: the app refuses to start with a clear message instead of pretending.
All wording lives in ``screens.py`` and ``views.py`` as data so the writing
rules can be checked without a display.
"""

from __future__ import annotations

from pathlib import Path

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

    def __init__(self, catalog_path=None, models_dir=None, connections_path=None,
                 store_path=None, projects_root=None):
        require_gtk()
        self.app = Adw.Application(
            application_id="io.github.kimpearce888.local-agent-studio")
        # The window belongs to the application, and the application's
        # activate signal shows it. A window presented before the main
        # loop runs never appears on screen (GLib only warns "does not
        # implement g_application_activate" and the launch shows nothing
        # - a bug a real person hit on Pop!_OS, invisible to the widget
        # smoke, which never goes through this path).
        self.window = Adw.ApplicationWindow(
            application=self.app,
            default_width=1200, default_height=760, title="Local Agent Studio",
        )
        self.app.connect("activate", self._on_activate)
        # 10.1: the keyboard map is data; the bound rows are accelerators
        # on the application, every one of which also exists as a button.
        self._install_shortcuts()
        self.catalog_path = catalog_path  # None -> the default location
        self.models_dir = models_dir  # None -> the default location
        self.connections_path = connections_path  # None -> the default config dir
        self.store_path = store_path  # None -> the default data folder
        # None -> the default projects folder (overridable for tests).
        from .. import paths

        self.projects_root = Path(projects_root) if projects_root \
            else paths.default_projects_root()
        self.current_screen: str = ""
        self._connect_page = None
        self._settings_page = None
        self._open_page = None
        self._connect_verified = None
        # The build session (S7/S10): set by Start building; None means the
        # screens honestly fall back to the placeholder.
        self.build_bp = None
        self.build_state = None
        self.build_report = None
        self.change_plan = None  # S14: set when a change plan exists
        # The request flow (S2/S3/S4): the app's main path. engine_provider
        # returns (engine, model) for Make a blueprint; None means the
        # screen says the model connection isn't set up yet.
        self.flow = None
        self.current_job = "Build something new"
        self.engine_provider = None
        # The projects screen (S15) and the history screen (S13).
        self.projects_filter = "All"
        self.history_project_id = None
        # The build-path detail screens (S5/S8/S12): selected_piece picks the
        # piece; the answer and run seams are set by the caller, and without
        # one the screens say so honestly and disable the action.
        self.selected_piece = None
        self.needs_you_answerer = None
        self.run_runner = None
        # S23/S24: the caller's writers for the archive and the redacted
        # problem file; without one the Save actions say so honestly.
        self.share_writer = None
        self.problem_writer = None
        self.problem_helpers = False
        # S26: the report from the last "Use this project", or None.
        self._open_report = None
        # S9: the problem to show, or None; the try-again and stop seams
        # are set by the caller, and without one the screen says so
        # honestly and disables the action.
        self.problem_message = None
        self.try_again_runner = None
        self.stop_builder = None
        # S16: a starter's pre-fill for the request screen, or None.
        self.pending_starter = None
        # Start (S4): the build driver once a session exists, and the
        # caller's runner that decides how the build actually runs.
        self.build_driver = None
        self.build_runner = None
        # S6: the contract on screen, chosen from the review.
        self.selected_contract = None
        # S1: the first-run guide's step, and the computer's own summary.
        self.first_run_step = 1
        self.computer_summary = None
        # S21: the current search and chosen topic; S11: the build folder
        # and the chosen file.
        self.help_query = ""
        self.selected_topic = None
        self.build_folder = None
        self.selected_file = ""
        self.content_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.root_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.sidebar_rows = {}
        self._build_sidebar()
        self.root_box.append(self.content_box)
        self.window.set_content(self.root_box)

    # -- the keyboard map bound to the application (spec 10.1) ---------------

    def _install_shortcuts(self) -> None:
        """Bind the map's rows as application accelerators.

        Nothing depends on a shortcut alone: every bound action also
        exists as a button or menu item, and the unbound rows stay in
        the Keyboard shortcuts window, where they can be changed.
        """
        from gi.repository import Gio

        from . import keys

        def act(name: str, callback) -> None:
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", lambda _a, _p: callback())
            self.app.add_action(action)

        act("new-request", lambda: self.open_screen("S2"))
        act("search", lambda: self.open_screen("S15"))
        act("settings", lambda: self.open_screen("S19"))
        act("help", lambda: self.open_screen("S17"))
        act("shortcuts", self._show_shortcuts)
        act("run", lambda: self.open_screen("S12"))
        act("map", lambda: self.open_screen("S5"))
        act("quit", self.window.close)
        act("primary", self._primary_action)
        for row in keys.window_rows():
            if row["bound"]:
                self.app.set_accels_for_action(
                    row["bound"], [keys.gtk_accel(k) for k in row["keys"]])

    def _primary_action(self) -> None:
        """Ctrl+Enter: the screen's own primary button, from the keyboard."""
        if self.flow is not None and self.flow.blueprint is not None:
            self._start_build()
            return
        self.open_screen("S2")

    def _show_shortcuts(self) -> None:
        """Ctrl+?: the Keyboard shortcuts window over the map's own data."""
        from gi.repository import Gtk

        from . import keys

        dialog = Gtk.Dialog(transient_for=self.window, modal=True,
                            title=keys.WINDOW_TITLE)
        box = dialog.get_content_area()
        box.append(Gtk.Label(label=keys.WINDOW_INTRO, wrap=True))
        for row in keys.window_rows():
            line = f"{row['action']}: {', '.join(row['keys'])}"
            label = Gtk.Label(label=line, xalign=0)
            box.append(label)
        box.append(Gtk.Label(label=keys.WINDOW_NOTE, wrap=True))
        dialog.present()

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
            content = views.build_home_screen(on_pick=self._choose_job)
        elif screen_id in ("models", "S17"):
            data = self._models_data()
            content = views.build_models_screen(data["rows"], note=data["note"])
        elif screen_id in ("first_run", "S1"):
            if self.computer_summary is None:
                from .. import computer_check

                self.computer_summary = computer_check.run_check()
            content = views.build_first_run_screen(
                views.first_run_texts(self.computer_summary,
                                      step=self.first_run_step),
                on_continue=self._first_run_continue,
                on_start=self._first_run_start)
        elif screen_id in ("request", "S2"):
            prefill = self.pending_starter or ""
            self.pending_starter = None  # the pre-fill is used once
            content = views.build_request_screen(
                self.current_job, on_continue=self._start_request)
            content.request_entry.set_text(prefill)
        elif screen_id in ("questions", "S3") and self.flow is not None:
            content = views.build_questions_screen(
                self.flow,
                on_save=self._save_answers,
                on_plan=self._plan_request,
                engine_ready=self.engine_provider is not None,
            )
        elif screen_id in ("review", "S4") and self.flow is not None \
                and self.flow.blueprint is not None:
            content = views.build_review_screen(
                self.flow.review(), on_start=self._start_build,
                on_pick_contract=self._pick_contract)
        elif screen_id in ("contract", "S6"):
            bp = self.build_bp or (self.flow.blueprint if self.flow is not None
                                   else None)
            if bp is not None and self.selected_contract is not None:
                content = views.build_contract_screen(
                    views.contract_screen_texts(bp, self.selected_contract))
            else:  # no blueprint yet: the placeholder says so honestly
                content = views.build_placeholder_screen()

        elif screen_id in ("piece", "S5") and self.build_bp is not None:
            piece_id = self.selected_piece
            if piece_id is None and self.build_bp.pieces_in_order():
                piece_id = self.build_bp.pieces_in_order()[0].id
            content = views.build_piece_detail_screen(
                views.piece_detail_texts(self.build_bp, piece_id,
                                         self.build_state))
        elif screen_id in ("needs_you", "S8") and self.build_state is not None:
            content = views.build_needs_you_screen(
                views.needs_you_screen_texts(self.build_state),
                on_answer=self._answer_needs_you,
                can_answer=self.needs_you_answerer is not None,
            )
        elif screen_id in ("run", "S12") and self.build_report is not None:
            content = views.build_run_screen(
                views.run_screen_texts(self.build_report),
                on_run=self._run_checks,
                can_run=self.run_runner is not None,
            )
        elif screen_id in ("build", "S7") and self.build_bp is not None:
            content = views.build_build_screen(self.build_bp, self.build_state)
        elif screen_id in ("results", "S10") and self.build_report is not None:
            content = views.build_results_screen(self.build_report)
        elif screen_id in ("change", "S14") and self.change_plan is not None:
            content = views.build_change_screen(self.change_plan)
        elif screen_id in ("projects", "S15"):
            content = views.build_projects_screen(
                self._projects_data(),
                on_filter=self._set_projects_filter,
                on_open_folder=self._open_projects_root,
            )
        elif screen_id in ("settings", "S19"):
            content = views.build_settings_screen(
                self._settings_data(),
                on_memory=self._set_memory,
                on_battery=self._set_battery,
                on_open_privacy=lambda: self.open_screen("S20"),
                on_look_for_models=self._look_for_models,
            )
            self._settings_page = content
        elif screen_id in ("privacy", "S20"):
            content = views.build_privacy_screen(
                views.privacy_screen_texts(self._connections()))
        elif screen_id in ("open", "S26"):
            report_texts = (views.open_folder_report_texts(self._open_report)
                            if self._open_report is not None else None)
            content = views.build_open_folder_screen(
                report_texts, on_open=self._use_project,
                on_browse=self._browse_project_folder)
            self._open_page = content
        elif screen_id in ("starters", "S16"):
            content = views.build_starters_screen(
                views.starters_screen_texts(), on_use=self._use_starter)
        elif screen_id in ("problem", "S9") and self.problem_message is not None:
            content = views.build_problem_screen(
                views.problem_screen_texts(self.problem_message),
                on_try_again=(self._try_again
                              if self.try_again_runner is not None else None),
                on_stop=(self._stop_building
                         if self.stop_builder is not None else None),
                on_choose_model=lambda: self.open_screen("S17"),
                on_open_settings=lambda: self.open_screen("S19"),
            )
        elif screen_id in ("help", "S21"):
            content = views.build_help_screen(
                views.help_screen_texts(self.help_query, self.selected_topic),
                on_pick=self._pick_topic, on_search=self._search_help)
        elif screen_id in ("welcome", "S22"):
            content = views.build_welcome_back_screen(
                views.welcome_back_texts(self._store().projects()),
                on_continue=None,  # continuing a build starts in 1.7.0
                on_look=self._look_project,
                on_not_now=lambda: self.open_screen("home"),
            )
        elif screen_id in ("save", "S23"):
            content = views.build_save_share_screen(
                views.save_share_texts(self._projects_size_gb()),
                on_save=(self._share_writer
                         if self.share_writer is not None else None),
            )
        elif screen_id in ("report", "S24"):
            content = views.build_problem_report_screen(
                views.problem_report_texts(self._problem_report_included()),
                on_save=(self._report_writer
                         if self.problem_writer is not None else None),
            )
        elif screen_id in ("about", "S25"):
            content = views.build_about_screen(
                views.about_texts(self._about_lines()[0],
                                  self._about_lines()[1]))
        elif screen_id in ("code", "S11") and self.build_bp is not None:
            content = views.build_code_screen(
                views.code_screen_texts(self.build_folder, self.build_bp,
                                        self.build_state, self.selected_file),
                on_pick_file=self._pick_file)
        elif screen_id in ("history", "S13") and self._history_events() is not None:
            content = views.build_history_screen(
                views.history_screen_texts(self._history_events()))
        elif screen_id in ("connect", "S18"):
            content = views.build_connect_screen(
                saved=self._connections(),
                on_test=self._test_connection,
                on_save=self._save_connection,
                on_no_keyring=self._show_no_keyring,
            )
            self._connect_page = content
        else:
            content = views.build_placeholder_screen()
        self.content_box.append(content)

    def _connections_store(self):
        from pathlib import Path

        from ..connections import ConnectionStore
        from ..paths import config_dir

        root = Path(self.connections_path) if self.connections_path else config_dir()
        return ConnectionStore(root)

    def _connections(self) -> list:
        """The saved connections; load() returns Connection objects."""
        return self._connections_store().load()

    def _test_connection(self, name: str, base_url: str, key_var: str) -> None:
        """Run the real connections layer; show the honest result."""
        from .. import connections as connections_data

        if self._connect_page is None:
            return
        try:
            connection = connections_data.connect(name, base_url, key_var=key_var,
                                                  timeout=3.0)
        except connections_data.ConnectionError as exc:
            self._connect_verified = None
            self._connect_page.save_button.set_sensitive(False)
            self._connect_page.result_label.set_text(
                views.connect_error_texts(exc.message)["line"]
            )
            return
        except Exception:  # noqa: BLE001 - never crash the window on a refused test
            from ..words import message

            self._connect_verified = None
            self._connect_page.save_button.set_sensitive(False)
            self._connect_page.result_label.set_text(
                views.connect_error_texts(message(
                    "The connection didn't work.",
                    "The app didn't answer.",
                    "Check that the app is running, then try again.",
                    "CONN-FAILED",
                ))["line"]
            )
            return
        self._connect_verified = connection
        self._connect_page.save_button.set_sensitive(True)
        self._connect_page.result_label.set_text(
            views.connect_result_texts(connection)["line"]
        )

    def _save_connection(self) -> None:
        """Save the verified connection (0600 file in the config folder)."""
        if self._connect_page is None or self._connect_verified is None:
            return
        self._connections_store().add(self._connect_verified)
        self._connect_page.result_label.set_text("Saved.")
        self._connect_verified = None
        self._connect_page.save_button.set_sensitive(False)

    # -- the request path (S2 -> S3 -> S4) ----------------------------------

    def _choose_job(self, job: str) -> None:
        """A kind of work chosen on Home opens the request screen."""
        from .flows import JOB_TYPES

        self.current_job = job if job in JOB_TYPES else self.current_job
        self.flow = None
        self.open_screen("S2")

    def _start_request(self, text: str) -> None:
        """The request box starts the flow; an empty box does nothing."""
        if not text.strip():
            return
        from .flows import RequestFlow

        self.flow = RequestFlow()
        self.flow.start(text, self.current_job)
        self.open_screen("S3")

    def _apply_answers(self, values: dict) -> int:
        """Save the non-empty answers; returns how many were recorded."""
        recorded = 0
        for qid, value in (values or {}).items():
            if value.strip():
                self.flow.answer(qid, value.strip())
                recorded += 1
        return recorded

    def _save_answers(self, values: dict) -> None:
        """Save the answers and re-render the questions screen."""
        self._apply_answers(values)
        self.open_screen("S3")

    def _plan_request(self, values: dict) -> None:
        """Make a blueprint: answers saved, then the planner, then review."""
        import time

        self._apply_answers(values)
        if self.flow is None or not self.flow.ready_to_plan():
            return
        if self.engine_provider is None:
            return  # the button is disabled; this is a second honest guard
        engine, model = self.engine_provider()
        result = self.flow.make_blueprint(
            engine, model=model,
            blueprint_id=f"bp-{time.strftime('%Y%m%d-%H%M%S')}",
        )
        if result.ok:
            self.open_screen("S4")  # the review screen is bound

    # -- projects (S15) and history (S13) -----------------------------------

    def _store(self):
        from pathlib import Path

        from ..paths import data_dir
        from ..storage import Store

        root = Path(self.store_path) if self.store_path else data_dir()
        return Store(root / "studio.db")

    def _projects_data(self) -> dict:
        """The store's projects with folder sizes, through the filter."""
        from ..projects import folder_size

        rows = self._store().projects()
        total = sum(folder_size(row["folder"]) for row in rows)
        return views.projects_screen_texts(rows, total_bytes=total,
                                           filter_name=self.projects_filter)

    def _set_projects_filter(self, name: str) -> None:
        self.projects_filter = name
        self.open_screen("S15")

    def _open_projects_root(self) -> None:
        """Open the projects root in the file manager (best effort)."""
        import subprocess

        from ..paths import default_projects_root

        try:
            subprocess.Popen(["xdg-open", str(default_projects_root())])
        except OSError:
            pass  # no file manager on this machine; the folder is unchanged

    def _history_events(self):
        """The chosen project's events; None keeps the honest placeholder."""
        if self.history_project_id is None:
            projects = self._store().projects()
            if not projects:
                return None
            self.history_project_id = projects[0]["id"]
        return self._store().events_for(self.history_project_id)

    # -- build-path detail screens (S5/S8/S12) ------------------------------

    def _answer_needs_you(self, form: str, answer: str) -> None:
        """Record an answer through the caller's seam, then re-render."""
        if not answer.strip() or self.needs_you_answerer is None:
            return
        self.needs_you_answerer(form, answer.strip())
        self.open_screen("S8")

    def _run_checks(self) -> None:
        """Run the checks through the caller's seam, then re-render."""
        if self.run_runner is None:
            return
        self.run_runner()
        self.open_screen("S12")

    # -- settings (S19), privacy (S20), open a folder (S26) -----------------

    def _settings_data(self) -> dict:
        """Real folders, and the two preferences from the store."""
        from .. import paths

        data_root = Path(self.store_path).parent if self.store_path \
            else paths.data_dir()
        return views.settings_screen_texts(
            paths.default_projects_root(), paths.models_dir(), data_root,
            memory_free=self._store().get_setting("free_memory", "on") == "on",
            battery_warn=self._store().get_setting("warn_battery", "off") == "on",
        )

    def _set_memory(self, active: bool) -> None:
        self._store().set_setting("free_memory", "on" if active else "off")

    def _set_battery(self, active: bool) -> None:
        self._store().set_setting("warn_battery", "on" if active else "off")

    def _look_for_models(self) -> None:
        """The settings button (S19): scan the models folder for files no
        catalog entry claims, and show what was found under the button."""
        from .. import catalog, paths

        catalog_path = Path(self.catalog_path) if self.catalog_path \
            else paths.data_dir() / "catalog.json"
        try:
            entries = catalog.load_catalog(catalog_path)
        except (OSError, ValueError):
            entries = []  # no catalog yet: the scan still runs honestly
        found = catalog.look_for_models(
            Path(self.models_dir) if self.models_dir else paths.models_dir(),
            entries,
        )
        page = getattr(self, "_settings_page", None)
        if page is not None:
            from . import views as _views

            page.look_result.set_label(
                "\n".join(_views.look_for_models_result_texts(found)))

    def _show_no_keyring(self) -> None:
        """The no-keyring message (S18) as its own dialog, parented here."""
        from . import views as _views

        self._no_keyring_dialog = _views.build_no_keyring_dialog(self.window)
        self._no_keyring_dialog.present()

    def _browse_project_folder(self) -> None:
        """S26's native chooser: the platform's own folder dialog."""
        from . import views as _views

        def picked(path):
            page = getattr(self, "_open_page", None)
            if page is not None and path:
                page.folder_entry.set_text(path)

        self._folder_chooser = _views.build_folder_chooser(
            self.window, on_pick=picked)
        self._folder_chooser.show()

    def _use_project(self, path: str) -> None:
        """Adopt an existing project, honestly (CHG-4); errors are shown."""
        if not path.strip():
            return
        from ..change import open_existing

        try:
            self._open_report = open_existing(Path(path).expanduser())
        except FileNotFoundError as exc:
            self._open_report = {"problems": [str(exc)]}
        except Exception as exc:  # every failure is shown, never hidden
            self._open_report = {"problems": [
                f"The project could not be adopted: {exc}"]}
        self.open_screen("S26")

    # -- starters (S16) and the problem screen (S9) --------------------------

    def _use_starter(self, starter_id: str) -> None:
        """Open the request screen pre-filled from a starter (BPR-13)."""
        from .. import starters

        starter = starters.find(starter_id)
        if starter is None:
            return
        self.current_job = starter.job
        self.pending_starter = starter.request_text()
        self.open_screen("S2")

    def _try_again(self) -> None:
        """Try the build again through the caller's seam, then re-render."""
        if self.try_again_runner is None:
            return
        self.try_again_runner()
        self.open_screen("S9")

    def _stop_building(self) -> None:
        """Stop the build through the caller's seam, then re-render."""
        if self.stop_builder is None:
            return
        self.stop_builder()
        self.open_screen("S9")

    # -- help (S21) and the code view (S11) ----------------------------------

    def _pick_topic(self, topic_id: str) -> None:
        self.selected_topic = topic_id
        self.open_screen("S21")

    def _search_help(self, query: str) -> None:
        self.help_query = query
        self.selected_topic = None
        self.open_screen("S21")

    def _pick_file(self, relpath: str) -> None:
        self.selected_file = relpath
        self.open_screen("S11")

    def _pick_contract(self, contract_id: str) -> None:
        """Open the contract screen (S6) for one promise in the plan."""
        self.selected_contract = contract_id
        self.open_screen("S6")

    def _first_run_continue(self, *_args) -> None:
        """S1's Continue: the next step of the guide, capped at the last."""
        self.first_run_step = min(6, self.first_run_step + 1)
        self.open_screen("S1")

    def _first_run_start(self, *_args) -> None:
        """S1's Start my first project: on to the home screen."""
        self.first_run_step = 1
        self.open_screen("home")

    # -- welcome back (S22), save and share (S23), report (S24), about (S25)

    def _look_project(self, project_id: str) -> None:
        """Look at it first: the project's history in plain words."""
        self.history_project_id = project_id
        self.open_screen("S13")

    def _share_writer(self, **_options) -> None:
        """Save through the caller's seam; without one, nothing happens."""
        if self.share_writer is None:
            return
        self.share_writer(**_options)

    def _report_writer(self, helpers: bool = False) -> None:
        """Write the redacted file through the caller's seam."""
        if self.problem_writer is None:
            return
        self.problem_helpers = helpers
        self.problem_writer(self._problem_report_text(), helpers)

    def _problem_report_included(self) -> list:
        """What the redacted problem file holds - codes, never content."""
        import studio
        from .. import computer_check

        summary = computer_check.run_check()
        codes = []
        for event in self._all_events():
            if event.kind.endswith(".failed") or \
                    event.kind == "needs_you.raised":
                code = event.details.get("code") or event.kind
                if code not in codes:
                    codes.append(code)
        return [
            f"App version: {studio.__version__}",
            f"Your computer: {summary.memory_total_gb} GB of memory, "
            f"{summary.memory_available_gb} GB free",
            "The protection level",
            "Recent problem codes: " + (", ".join(codes[:10]) or "none"),
        ]

    def _problem_report_text(self) -> str:
        lines = self._problem_report_included()
        if self.problem_helpers:
            lines.append("The helpers' work is included.")
        return "\n".join(lines) + "\n"

    def _all_events(self):
        events = []
        for project in self._store().projects():
            events.extend(self._store().events_for(project["id"]))
        return events

    def _projects_size_gb(self) -> float:
        from ..projects import folder_size

        total = 0.0
        for project in self._store().projects():
            if project.get("folder"):
                total += folder_size(project["folder"])
        return total / (1024 ** 3)

    def _about_lines(self) -> tuple:
        """The version and the licences that really ship with the app."""
        import studio

        licences = [
            "llama.cpp under the MIT licence",
            "uv under the Apache-2.0 licence or the MIT licence",
            "tree-sitter, used for reading code, under the MIT licence",
        ]
        from .. import paths

        models_root = paths.models_dir()
        if models_root.exists():
            for child in sorted(models_root.iterdir()):
                if child.is_dir():
                    licences.append(
                        f"The model {child.name} ships its own licence.")
        return studio.__version__, licences

    # -- Start (S4): create the build session --------------------------------

    def _start_build(self) -> None:
        """Start building: the project, its folder, the build session."""
        if self.flow is None or self.flow.blueprint is None:
            return
        from ..words import message

        if self.engine_provider is None:
            self.problem_message = message(
                "There is no AI model connected yet.",
                "The build needs a model to write the code with.",
                "Connect one under AI models, then start again.",
                code="NO-MODEL")
            self.open_screen("S9")
            return
        from datetime import datetime, timezone

        from ..build.engine import BuildDriver
        from ..projects import init_history, scaffold, validate_project_folder

        bp = self.flow.blueprint
        slug = "".join(ch if ch.isalnum() else "-"
                       for ch in bp.name.lower()).strip("-") or "project"
        try:
            folder = validate_project_folder(
                self.projects_root / slug,
                known_projects=[p["folder"] for p in self._store().projects()])
        except Exception:  # FolderRefused: the message is the spec's words
            self.problem_message = message(
                "This folder can't be used. Choose the folder that holds "
                "one project.",
                "The place picked for the project is already taken or not "
                "allowed.",
                "Pick a different projects folder in Settings, then start "
                "again.",
                code="FOLDER-NOT-ALLOWED")
            self.open_screen("S9")
            return
        engine, model = self.engine_provider()
        scaffold(folder, bp)
        init_history(folder)
        driver = BuildDriver(bp, folder, engine, model=model)
        now = datetime.now(timezone.utc).isoformat()
        self._store().upsert_project(driver.project_id, bp.name, str(folder),
                                     "building", now, now)
        self.build_bp = bp
        self.build_folder = folder
        self.build_driver = driver
        self.build_state = driver.state
        self.open_screen("S7")
        if self.build_runner is not None:
            self.build_runner(driver)
            self.open_screen("S7")  # re-render with the state after the run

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

    def _on_activate(self, _app) -> None:
        """The launch path: the main loop activated the application.

        The first activation picks the launch screen (home) and shows
        the window; a later activation - a second ``local-agent-studio``
        process handing over to this one - just raises the window.
        """
        if self.window.get_visible():
            self.window.present()
            return
        self.open_screen("home")
        self.window.present()

    def run(self) -> int:
        require_gtk()
        return self.app.run(None)


def main() -> int:
    require_gtk()
    window = StudioWindow()
    return window.run()


if __name__ == "__main__":
    main()

__all__ = ["StudioWindow", "main", "require_gtk", "HAVE_GTK"]
