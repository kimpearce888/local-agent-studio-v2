"""The screen views: data-driven text builders plus the GTK assembly.

Requirement homes in this file: REQ-1, REQ-2, REQ-4 and REQ-7 (the
request flow texts), SYS-1 and SYS-2 (settings pages, Advanced),
SYS-7, SYS-9 and SYS-10 (privacy, problem report, about), SAF-8 (the
Allow-internet-for-this-run switch), RES-5 and RES-6 (export formats,
projects list) and CODE-6 (open folder, copy path, archive).

The text builders are pure functions from view-models to the exact
strings the widgets will show, so the writing rules are checked headless
(`tests/test_views.py`). The widget builders need GTK 4 / libadwaita and
are exercised by the CI display smoke under Xvfb. Every string here goes
through the banned-word scan like the rest of the interface wording.
"""

from __future__ import annotations

from . import screens
from ..words import message as plain_message

try:  # PyGObject comes from the system package, never from pip (DST-1)
    import gi

    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    from gi.repository import Adw, Gtk

    HAVE_GTK = True
except (ImportError, ValueError):
    HAVE_GTK = False

# Fixed wording (spec 3.3, 6.3). Plain words only; sizes in GB, speed in
# words per second, estimates in minutes - never the jargon list.
LABELS = {
    "models_title": "AI models on this computer",
    "models_empty": "No models in the catalog yet.",
    "models_note": "{note}",
    "download": "Download",
    "downloaded": "On this computer",
    "size_line": "{size} GB on disk; about {needed} GB of memory while running",
    "licence_line": "Licence: {licence}",
    "purpose_line": "{tier}, good for {good_for}",
    # v1.10.0: the spec's screen words carried verbatim (audit backlog).
    "draft_chip": "Draft",
    "overview_section": "Overview",
    "estimate_pill": "{tier} · {n} pieces · about {lo} to {hi} hours (estimate)",
    "engine_start_line": "Starting the AI engine... about {n} seconds",
    "time_left_line": ("Time so far {mins} minutes. About {hours} hour "
                       "{rest} minutes left (estimate)."),
    "assembly_line": "Joining the {first} part to the {second} part",
    "paused_line": "Paused after piece {n}. Continue when you're ready.",
    "sleep_line": "Paused because the computer went to sleep. Continuing...",
    "battery_line": ("This project may take about {hours} hours and your "
                     "computer is on battery."),
    "wait_plugged": "Wait until it's plugged in",
    "disk_note_line": "Your disk is almost full. Free some space, then press Continue.",
    "dismiss": "Dismiss",
    "browser_line": "Opened in your browser at {address}",
    "change_estimate_line": ("This will change {n} pieces and add {m} checks. "
                             "About {lo} to {hi} minutes (estimate)."),
    "rename": "Rename",
    "duplicate": "Duplicate",
    "archive": "Archive",
    "use_request_again": "Use this request again",
    "delete_confirm": "Delete this project and its files? This can't be undone.",
    "sort_fast": "Fast",
    "sort_slow": "Slow",
    "licence_free": "Free to use, including for work",
    "show_advanced": "Show advanced settings",
    "look_for_models": "Look for new models",
    "library_check_line": "Checking the library {name} on the package registry",
    "library_download_line": "Downloading the library {name} for {use}",
    "files_line": "Files: {n}",
    "checks_found_line": "Checks found: {n}",
    "how_to_run_line": "How to run: {command}",
    "version_history_found": "Version history: found",
    "version_history_none": "Version history: none. Create it?",
    "create_history": "Create",
    "skip_history": "Skip",
    "review_title": "The plan, in plain words",
    "goal_line": "Goal: {goal}",
    "features_header": "It will",
    "non_goals_header": "It will not",
    "parts_header": "Parts, in order",
    "pieces_header": "Pieces, in order",
    "criteria_header": "How we know it worked",
    "assumptions_header": "Assumptions to check",
    "problems_header": "Fix these before starting",
    "strategy_line": "Built {strategy}, as a {size_class} project ({stack_name})",
    "estimate_line": "The whole job: {estimate}",
    "start": "Start building",
    "cannot_start": "The plan has problems; starting is disabled.",
    "build_title": "The build",
    "build_progress": "Progress: {progress}",
    "pause": "Pause",
    "stop": "Stop building",
    "needs_you_line": "Piece {piece}: {message}",
    "needs_you_header": "The build needs you",
    "results_title": "Results",
    "chip_line": "Result: {chip}",
    "criteria_header": "How we know it worked",
    "criterion_line": "{text}: {status}",
    "criterion_reason": " Because: {reason}",
    "not_checked_header": "Not checked here",
    "run_header": "How to run it",
    "open_folder": "Open the folder",
    "connect_title": "Connect another app",
    "change_title": "What would you like to change?",
    "change_kind": "Kind of change: {kind}",
    "change_request": "Your request: {request}",
    "change_card": "{summary}",
    "rebuild_header": "These pieces are rebuilt",
    "new_pieces_header": "New pieces",
    "checks_affected_header": "Checks affected",
    "make_plan": "Make a change plan",
    "build_change": "Build the change",
    "separate_copy": "Your changes are made on a separate copy. You choose "
                     "what to bring into your project.",
    "connect_hint": "Connect an app on this computer that serves models, "
                    "like LM Studio or Ollama. Addresses outside this "
                    "computer are refused.",
    "name_label": "Name",
    "address_label": "Address on this computer",
    "key_label": "Environment variable that holds the access key (optional)",
    "test_connection": "Test the connection",
    "save_connection": "Save this connection",
    "verified_line": "Connected to {name}.",
    "one_model": "1 model was found.",
    "models_found": "{count} models were found.",
    "not_verified": "The app answered, but no models were listed.",
    "saved_line": "{name} at {url}",
    "saved_verified": " (checked)",
    "saved_header": "Saved connections",
    "known_header": "Known apps",
    "placeholder_title": "This screen isn't built yet.",
    "placeholder_body": "The data behind it is tested; the widgets are on the way.",
    "home_title": "What do you want to do?",
    "job_hint": "Choose the kind of work, then describe it in your own words.",
    "request_label": "Describe it in your own words.",
    "continue": "Continue",
    "make_blueprint": "Make a blueprint",
    "save_answers": "Save the answers",
    "options_hint": "One of: {options}",
    "answers_missing": "{count} questions still need an answer.",
    "no_engine": "The model connection isn't set up yet, so no plan can be "
                 "made on this screen yet.",
    "projects_title": "Projects",
    "search_label": "Search",
    "up_next_header": "Up next",
    "projects_row": "{name} - {status_word}, {updated}",
    "projects_footer": "Projects use {size}.",
    "open_project_folder": "Open a project folder...",
    "projects_empty": "No projects yet. Describe what you'd like to build on Home.",
    "history_title": "History",
    "history_empty": "Nothing has happened in this project yet.",
    "history_line": "{time} - {kind_word}",
    "size_gb": "{gb} GB",
    "purpose_label": "Purpose",
    "files_label": "Files",
    "checks_label": "Checks",
    "depends_label": "Depends on",
    "implements_label": "Implements",
    "uses_label": "Uses",
    "no_piece": "No piece is selected yet.",
    "needs_you_empty": "Nothing needs you right now.",
    "answer_label": "Your answer",
    "answer": "Answer",
    "needs_you_note": "The answer goes into the build; it continues where "
                      "it paused.",
    "needs_you_no_writer": "The build connection isn't set up here, so "
                           "answers can't be recorded from this screen yet.",
    "run_note": "The checks ran in their own place on this computer during "
                "the build. Run them again from the project folder anytime.",
    "run_here": "Run the checks here",
    "run_no_runner": "Running the checks here needs a runner that isn't "
                     "set up on this screen yet.",
    "engine_page": "AI engine and models",
    "engine_line": "Built-in, or another app on this computer. Change it "
                   "on the AI models screen.",
    "folders_page": "Folders",
    "projects_folder": "Projects folder: {path}",
    "models_folder": "Models folder: {path}",
    "data_folder": "App data folder: {path}",
    "building_page": "Building",
    "free_memory": "Free memory after 10 minutes of no use",
    "warn_battery": "Warn me before long builds on battery power",
    "privacy_page": "Privacy",
    "never_sends": "This app never sends usage data.",
    "open_privacy": "Privacy activity",
    "delete_all": "Delete all my data",
    "delete_disabled": "Deleting everything needs a second look; this "
                       "button stays off in this build.",
    "appearance_line": "Text size, contrast and animation follow your "
                       "system settings.",
    "language_line": "The interface follows your system language. English "
                     "is available.",
    "privacy_empty": "No connections have been made yet.",
    "privacy_row": "Connected to {name} at {address} (on this computer)",
    "clear_list": "Clear this list",
    "clear_note": "The app doesn't keep a connection history yet, so there "
                  "is nothing to clear.",
    "folder_label": "The project folder",
    "use_project": "Use this project",
    "language_word": "Language: {language}",
    "baseline_line": "The project's checks: {passed} passed, {failed} failed, "
                     "{not_run} not run",
    "branch_line": "The app works on its own copy of the project, named "
                   "{copy_name}.",
    "branch_pending": "The app hasn't made its own copy yet.",
    "commands_line": "How to run it: {commands}",
    "no_commands": "No commands were found.",
    "ready_made": "Ready-made",
    "my_starters": "My starters",
    "my_starters_empty": "You haven't saved a starter yet. You can save one "
                         "from the blueprint's menu.",
    "use_starter": "Use this starter",
    "starter_parts": "Typical parts: {parts}",
    "problem_title": "Problem",
    "try_again": "Try again",
    "choose_model": "Choose another AI model",
    "open_settings": "Open settings",
    "stop_building": "Stop building",
    "details_label": "Details",
    "try_no_seam": "Try again needs the build connection, which isn't set "
                   "up on this screen yet.",
    "help_search_hint": "Search the help",
    "help_search": "Search",
    "help_body_heading": "About this topic",
    "file_tree_heading": "Files",
    "file_about_heading": "About this file",
    "file_piece_line": "Piece: {piece}",
    "file_part_line": "Part: {part}",
    "file_checks_line": "Checks: {checks}",
    "file_contracts_line": "It keeps its promise to: {contracts}",
    "file_changed_badge": "You changed this file. The app will keep your "
                          "version.",
    "code_no_folder": "Nothing has been built here yet, so there is no "
                      "code to look at.",
    "code_no_file": "Choose a file to look at.",
    "code_missing_file": "That file isn't in the project folder.",
    "welcome_title": "Welcome back",
    "welcome_line": "{name} stopped unexpectedly. What was finished is "
                    "saved.",
    "continue_label": "Continue",
    "look_first": "Look at it first",
    "not_now": "Not now",
    "welcome_empty": "Nothing was interrupted. Everything is where you "
                     "left it.",
    "continue_no_seam": "Continuing the build needs the build connection, "
                        "which isn't set up on this screen yet.",
    "save_title": "Save and share",
    "what_save": "What to save",
    "save_archive": "The project as an archive",
    "save_report": "The report",
    "report_format": "Report format",
    "keep_note": "Keep the AI-assistance note in the README",
    "save_button": "Save",
    "save_no_seam": "Saving needs a folder to write to, which isn't set up "
                    "on this screen yet.",
    "report_title": "Report a problem",
    "report_explain": "This creates a file on your computer with details "
                      "that help fix the problem. Nothing is sent anywhere.",
    "included": "Included:",
    "not_included": "Not included:",
    "not_included_items": "Your requests, files and projects.",
    "include_helpers": "Also include the text of the helpers' work",
    "helpers_warn": "This may contain your code.",
    "save_the_file": "Save the file...",
    "report_no_seam": "Saving the file needs a folder to write to, which "
                      "isn't set up on this screen yet.",
    "about_title": "About",
    "first_run_welcome": "Welcome",
    "first_run_intro": "This app plans and builds software for you, on "
                       "this computer. Nothing is sent anywhere unless you "
                       "allow it.",
    "first_run_get_started": "Get started",
    "first_run_continue": "Continue setup",
    "first_run_checking": "Looking at your computer...",
    "first_run_step_line": "Step {n} of 6",
    "first_run_path_title": "I already use another AI app",
    "first_run_path_setup": "Set it up for me (recommended)",
    "first_run_path_existing": "Use an AI app I already have",
    "first_run_path_file": "I have a model file",
    "first_run_path_note": "Downloads about 5 GB once. Works offline "
                           "afterwards.",
    "first_run_quality_title": "How should it balance speed and quality?",
    "first_run_download_title": "Download and continue",
    "first_run_download_waiting": "The download starts when you connect. "
                                  "It continues where it left off if it "
                                  "stops.",
    "first_run_tiny_title": "Let's build something tiny",
    "first_run_tiny_waiting": "When the AI engine is ready, this step "
                              "builds one tiny thing to test it. Nothing "
                              "is guessed here.",
    "first_run_ready": "You're ready.",
    "first_run_can": "It can: build websites, apps, games, scripts and "
                     "tools; change and fix projects; and explain code.",
    "first_run_cannot": "It can't: build Android or iPhone apps, or use "
                        "the internet while it tests.",
    "first_run_start": "Start my first project",
    "first_run_memory": "Memory",
    "first_run_graphics": "Graphics",
    "first_run_free_space": "Free space",
    "first_run_tools_found": "Tools found",
    "first_run_protection": "Protection",
    "contracts_heading": "The promises between the parts",
    "contract_offer_line": "The part that offers it: {part}",
    "contract_used_by_line": "Used by: {pieces}",
    "contract_inputs_line": "What comes in: {inputs}",
    "contract_outputs_line": "What comes out: {outputs}",
    "contract_errors_line": "What can go wrong: {errors}",
    "contract_example_line": "Example: {example}",
    "contract_as_code": "As code",
    "contract_edit_note": "To change this contract, ask for a change and "
                          "the planner will rewrite the stub with it.",
    "contract_no_seam": "There is no contract named {name} in this "
                        "blueprint.",
    "first_run_download_paused": "You can keep using your computer.",
    "first_run_download_no_internet": "No internet connection. You can use "
                                      "a model file instead.",
    "size_note": "Small apps usually work well. Large projects may need "
                 "your help along the way.",
    "may_add_libraries": "Use the internet only to add libraries, after "
                         "asking you",
    "checks_note": "The builders can't see or change these.",
    "plan_failed": "I couldn't finish the blueprint. Here is what I have "
                   "so far.",
    "preview_heading": "Preview what the helper will see",
    "activity_heading": "What the helper is doing",
    "activity_writing": "Writing the code",
    "activity_checking": "Running the checks",
    "activity_fixing": "Fixing {n} failing checks (try {m} of {k})",
    "activity_assembling": "Joining the pieces together",
    "paused_after": "Pause after this piece",
    "state_stopped": "Stopped. You can continue, or rebuild from any "
                     "restore point.",
    "restore_saved": "Saved: {message}",
    "piece_failed_note": "It failed its checks after several tries and a "
                         "simpler approach didn't help.",
    "protection_warn": "Your system can't fully protect your files while "
                       "testing software. Continue only if you trust this "
                       "request.",
    "protection_action": ("Continue only if you trust this request, or see "
                          "Help to improve it."),
    "mistakes_note": "AI can make mistakes. Check anything important "
                     "before you rely on it.",
    "run_window_note": "The app is running in its own window.",
    "allow_internet": "Allow internet for this run",
    "allow_internet_note": "The software will be able to reach the "
                           "internet.",
    "allow_internet_trust": "This lets the software act as you on this "
                            "computer. Only continue if you trust it.",
    "go_back_confirm": "Go back to this point? Later work is kept in "
                       "history and you can return to it.",
    "paste_placeholder": "Paste any error message",
    "plan_summary": "This will change {pieces} and add {checks} checks.",
    "remove_confirm": "Remove this model? This frees its space. You can "
                      "download it again later.",
    "key_password_manager": "Your key is kept in your system's password "
                            "manager.",
    "no_password_manager": "Your system has no password manager set up, "
                           "so the key will be forgotten when you close "
                           "the app.",
    "no_password_manager_button": "No password manager?",
    "no_keyring_heading": "A key without a password manager",
    "close": "Close",
    "cancel": "Cancel",
    "browse": "Browse folders...",
    "look_result_none": "No new model files in your models folder.",
    "ai_note": "Parts of this software were written with AI assistance.",
    "licences": "Licences",
    "support": "Support and security contact: see the project's page.",
}


def _require() -> None:
    if not HAVE_GTK:
        raise RuntimeError(
            "The desktop libraries (GTK 4 and libadwaita) are not available. "
            "The text builders in this module work everywhere."
        )


# -- pure text builders (headless-tested) --------------------------------------


def model_row_texts(row: dict) -> dict:
    """One models-screen row: title, details, fit badge, button."""
    texts = {
        "title": row["name"],
        "purpose": LABELS["purpose_line"].format(
            tier=row["tier"], good_for=row["good_for"]
        ),
        "size": LABELS["size_line"].format(size=row["size_gb"], needed=row["needed_gb"]),
        "licence": LABELS["licence_line"].format(licence=row["licence"])
        if row["licence"]
        else "",
        "fit": row["fit"],
        "button": LABELS["downloaded"] if row["downloaded"] else LABELS["download"],
        "downloaded": bool(row["downloaded"]),
    }
    return texts


def models_screen_texts(rows: list, note: str = "") -> dict:
    """The whole models screen as strings, in display order."""
    return {
        "title": LABELS["models_title"],
        "note": note,
        "empty": LABELS["models_empty"] if not rows else "",
        "rows": [model_row_texts(row) for row in rows],
        "remove_confirm": LABELS["remove_confirm"],
        "sort_fast": LABELS["sort_fast"],
        "sort_slow": LABELS["sort_slow"],
        "licence_free": LABELS["licence_free"],
    }


def review_row_texts(piece) -> dict:
    """One review piece: label, title, size word, estimate range."""
    return {
        "label": piece.label,
        "title": piece.title,
        "size_word": piece.size_word,
        "estimate": piece.estimate,
        "line": f"{piece.label}: {piece.title} - {piece.size_word}, {piece.estimate}",
    }


def review_screen_texts(review) -> dict:
    """The whole review screen as strings, in display order.

    The blueprint starts as a Draft until Start is pressed, and the
    Overview section carries the goal and strategy. The spec's example
    plan note (S4): 'I'll build the data part first, then the logic,
    then the screens, and check each part works with the one before it.'
    """
    texts = {
        "title": LABELS["review_title"],
        "goal": LABELS["goal_line"].format(goal=review.goal),
        "strategy": LABELS["strategy_line"].format(
            strategy=review.strategy_word, size_class=review.size_class,
            stack_name=review.stack_name,
        ) if review.strategy_word else "",
        "estimate": LABELS["estimate_line"].format(estimate=review.estimate_text)
        if review.estimate_text
        else "",
        "features": list(review.features),
        "non_goals": list(review.non_goals),
        "parts": [part["name"] for part in review.parts],
        "pieces": [review_row_texts(piece) for piece in review.pieces],
        "criteria": list(review.criteria),
        "assumptions": list(review.assumptions),
        "contracts": [dict(row) for row in review.contracts],
        "problems": list(review.problems),
        "size_note": LABELS["size_note"],
        "may_add_libraries": LABELS["may_add_libraries"],
        "checks_note": LABELS["checks_note"],
        "plan_failed": LABELS["plan_failed"] if review.problems else "",
        "start_button": LABELS["start"],
        "start_enabled": review.can_start(),
        "draft_chip": LABELS["draft_chip"],
        "overview": LABELS["overview_section"],
    }
    return texts


def placeholder_texts() -> dict:
    """The honest screen for work not yet bound to widgets."""
    return {"title": LABELS["placeholder_title"], "body": LABELS["placeholder_body"]}


def build_screen_texts(bp, state) -> dict:
    """The build screen (S7): piece rows and progress from replayed events."""
    pieces = bp.pieces_in_order()
    rows = [
        {
            "label": piece.label(),
            "title": piece.title,
            "status_word": screens.PIECE_STATUS_WORDS.get(
                state.piece_status.get(piece.id, "waiting"), "Waiting"
            ),
        }
        for piece in pieces
    ]
    needs_you = [
        LABELS["needs_you_line"].format(
            piece=item.get("piece", "?"),
            message=item.get("message", "The build needs you."),
        )
        for item in state.unanswered()
    ]
    # the activity lines come from the replayed attempts, never invented
    activity = []
    current = None
    for attempt in state.attempts:
        current = attempt
    if current is not None and current.outcome == "":
        if current.role == "builder":
            activity.append(LABELS["activity_writing"])
        elif current.role == "tester":
            activity.append(LABELS["activity_checking"])
        elif current.role == "assembler":
            activity.append(LABELS["activity_assembling"])
        if current.failures:
            k = len(state.attempts)
            activity.append(LABELS["activity_fixing"].format(
                n=len(current.failures), m=current.attempt_no, k=max(k, 4)))
    restore_note = ""
    if state.restore_points:
        last = state.restore_points[-1]
        message = last.get("message", last) if isinstance(last, dict) else last
        restore_note = LABELS["restore_saved"].format(message=message)
    state_line = ""
    if state.project_state == "stopped":
        state_line = LABELS["state_stopped"]
    return {
        "title": LABELS["build_title"],
        "progress": LABELS["build_progress"].format(
            progress=state.progress(len(pieces))
        ),
        "rows": rows,
        "needs_you": needs_you,
        "activity": activity,
        "paused_after": LABELS["paused_after"],
        "restore_note": restore_note,
        "state_line": state_line,
        "pause": LABELS["pause"],
        "stop": LABELS["stop"],
        "building": state.project_state == "building",
    }


def results_screen_texts(report) -> dict:
    """The results screen (S10): the chip, the criteria, how to run it.

    'What was not checked' carries a reason each, for example 'How it
    looks on a phone' or 'Speed with a lot of data'.
    """
    criteria = [
        LABELS["criterion_line"].format(text=c.text, status=c.status)
        + (LABELS["criterion_reason"].format(reason=c.reason) if c.reason else "")
        for c in report.criteria
    ]
    return {
        "title": LABELS["results_title"],
        "headline": report.headline,
        "chip": LABELS["chip_line"].format(chip=report.chip),
        "criteria": criteria,
        "not_checked": list(report.not_checked),
        "problems": list(report.known_problems),
        "run": report.run_instructions,
        "open_folder": LABELS["open_folder"],
        "mistakes_note": LABELS["mistakes_note"],
    }


def request_screen_texts(job_type: str, prefill: str = "") -> dict:
    """The request screen (S2): the job choice carried in, the text box."""
    return {
        "title": screens.SCREENS["S2"]["title"],
        "job": job_type,
        "hint": LABELS["job_hint"],
        "label": LABELS["request_label"],
        "continue": LABELS["continue"],
        "engine_start_line": LABELS["engine_start_line"].format(n=10),
        "prefill": prefill,
    }


def questions_screen_texts(flow) -> dict:
    """The quick questions screen (S3): what still needs an answer."""
    rows = [
        {
            "id": q["id"],
            "text": q["text"],
            "kind": q["kind"],
            "options": list(q.get("options", ())),
        }
        for q in flow.questions
    ]
    missing = sum(1 for q in flow.questions if q["kind"] != "text"
                  and q["id"] not in flow.answers)
    return {
        "title": screens.SCREENS["S3"]["title"],
        "rows": rows,
        "missing": missing,
        "missing_line": LABELS["answers_missing"].format(count=missing)
        if missing else "",
        "ready": flow.ready_to_plan(),
        "save": LABELS["save_answers"],
        "plan_button": LABELS["make_blueprint"],
    }


def projects_screen_texts(rows, total_bytes: int = 0, query: str = "",
                          filter_name: str = "All") -> dict:
    """The projects screen (S15): rows through the filter and the search."""
    if filter_name not in screens.PROJECT_FILTERS:
        filter_name = "All"
    attention = ("paused", "blocked", "failed")
    visible = []
    for row in rows:
        if filter_name == "Needs attention" and row["status"] not in attention:
            continue
        if filter_name == "Built" and row["status"] != "done":
            continue
        if query and query.lower() not in row["name"].lower():
            continue
        status_word = screens.PROJECT_STATUS_WORDS.get(row["status"], row["status"])
        visible.append({
            "name": row["name"],
            "status_word": status_word,
            "updated": row["updated"],
            "line": LABELS["projects_row"].format(
                name=row["name"], status_word=status_word, updated=row["updated"]),
        })
    return {
        "title": screens.SCREENS["S15"]["title"],
        "filters": list(screens.PROJECT_FILTERS),
        "filter": filter_name,
        "rows": visible,
        "up_next": [r for r in visible if r["status_word"] == "Up next"],
        "empty": LABELS["projects_empty"] if not rows else "",
        "nothing_here": "" if visible else LABELS["projects_empty"],
        "footer": LABELS["projects_footer"].format(
            size=LABELS["size_gb"].format(gb=round(total_bytes / 1024**3, 1))),
        "open_folder": LABELS["open_project_folder"],
        "search": LABELS["search_label"],
        "row_menu": [LABELS["rename"], LABELS["use_request_again"],
                     LABELS["archive"], LABELS["open_folder"]],
        "delete_confirm": LABELS["delete_confirm"],
    }


HISTORY_KIND_WORDS = {
    "project.created": "The project was created",
    "project.started": "The build started",
    "project.paused": "The build paused",
    "project.resumed": "The build resumed",
    "project.stopped": "The build stopped",
    "project.done": "The project finished",
    "project.failed": "The build did not finish",
    "project.blocked": "The build was blocked",
    "piece.ready": "A piece came up",
    "piece.accepted": "A piece was accepted",
    "piece.split": "A piece was split",
    "piece.out_of_date": "A piece went out of date",
    "piece.changed_by_you": "You changed a piece",
    "checks.result": "The checks ran",
    "attempt.ended": "An attempt ended",
    "helper.started": "A helper started",
    "needs_you.raised": "A question needs you",
    "needs_you.answered": "You answered a question",
    "restore_point.made": "A restore point was made",
    "assembly.result": "An assembly ran",
}


def history_screen_texts(events) -> dict:
    """The history screen (S13): the project's events in plain words."""
    rows = [
        LABELS["history_line"].format(
            time=event.time,
            kind_word=HISTORY_KIND_WORDS.get(event.kind, event.kind),
        )
        for event in events
    ]
    return {
        "title": screens.SCREENS["S13"]["title"],
        "rows": rows,
        "empty": LABELS["history_empty"] if not rows else "",
        "go_back_confirm": LABELS["go_back_confirm"],
    }


def _needs_you_message(item) -> str:
    """A needs-you entry's message in plain words: dict or already a string."""
    msg = item.get("message", "The build needs you.")
    if isinstance(msg, dict):
        from ..words import format_message

        return format_message(msg)
    return str(msg)


def piece_detail_texts(bp, piece_id: str, state=None) -> dict:
    """The piece detail screen (S5): one piece, everything about it."""
    piece = None
    for candidate in bp.pieces_in_order():
        if candidate.id == piece_id:
            piece = candidate
            break
    if piece is None:
        return {"title": screens.SCREENS["S5"]["title"],
                "empty": LABELS["no_piece"], "rows": []}
    status_word = "Waiting"
    if state is not None:
        status_word = screens.PIECE_STATUS_WORDS.get(
            state.piece_status.get(piece.id, "waiting"), "Waiting")
    return {
        "title": screens.SCREENS["S5"]["title"],
        "empty": "",
        "name": f"{piece.id} - {piece.title}",
        "part": piece.part,
        "status_word": status_word,
        "purpose": piece.purpose,
        "files": list(piece.files),
        "checks": list(piece.checks),
        "depends_on": list(piece.depends_on),
        "implements": list(piece.implements),
        "uses": list(piece.uses),
        "labels": [LABELS["purpose_label"], LABELS["files_label"],
                   LABELS["checks_label"], LABELS["depends_label"],
                   LABELS["implements_label"], LABELS["uses_label"]],
        "preview_heading": LABELS["preview_heading"],
        "preview": "The task: " + piece.purpose + "\n"
                   + "Files it will change: " + (", ".join(piece.files)
                                                 or "none named") + "\n"
                   + "Checks it must pass: " + (", ".join(piece.checks)
                                                or "none written yet"),
    }


def needs_you_screen_texts(state) -> dict:
    """The needs-you screen (S8): the questions waiting for an answer."""
    rows = [
        {
            "piece": item.get("piece", "?"),
            "form": item.get("form", "question"),
            "message": _needs_you_message(item),
        }
        for item in state.unanswered()
    ]
    return {
        "title": screens.SCREENS["S8"]["title"],
        "rows": rows,
        "empty": LABELS["needs_you_empty"] if not rows else "",
        "answer_label": LABELS["answer_label"],
        "answer": LABELS["answer"],
        "note": LABELS["needs_you_note"],
    }


def run_screen_texts(report) -> dict:
    """The run screen (S12): how to run what was built."""
    return {
        "title": screens.SCREENS["S12"]["title"],
        "chip": report.chip,
        "instructions": report.run_instructions,
        "note": LABELS["run_note"],
        "run_here": LABELS["run_here"],
        "run_window_note": LABELS["run_window_note"],
        "allow_internet": LABELS["allow_internet"],
        "allow_internet_note": LABELS["allow_internet_note"],
        "allow_internet_trust": LABELS["allow_internet_trust"],
        "browser_line": LABELS["browser_line"],
    }


def settings_screen_texts(projects_root, models_root, data_root,
                          memory_free: bool = True,
                          battery_warn: bool = False) -> dict:
    """The settings screen (S19): real facts, two store-backed switches."""
    return {
        "title": screens.SCREENS["S19"]["title"],
        "engine_page": LABELS["engine_page"],
        "engine_line": LABELS["engine_line"],
        "folders_page": LABELS["folders_page"],
        "folders": [
            LABELS["projects_folder"].format(path=projects_root),
            LABELS["models_folder"].format(path=models_root),
            LABELS["data_folder"].format(path=data_root),
        ],
        "building_page": LABELS["building_page"],
        "free_memory": LABELS["free_memory"],
        "warn_battery": LABELS["warn_battery"],
        "memory_free": bool(memory_free),
        "battery_warn": bool(battery_warn),
        "privacy_page": LABELS["privacy_page"],
        "never_sends": LABELS["never_sends"],
        "open_privacy": LABELS["open_privacy"],
        "delete_all": LABELS["delete_all"],
        "delete_disabled": LABELS["delete_disabled"],
        "appearance_line": LABELS["appearance_line"],
        "language_line": LABELS["language_line"],
        "show_advanced": LABELS["show_advanced"],
        "look_for_models": LABELS["look_for_models"],
    }


def privacy_screen_texts(connections) -> dict:
    """The privacy activity screen (S20): every connection the app made.

    The library words are the registry activity the app records, for
    example 'Checking the library chartly on the package registry' or
    'Downloading the library flask for Bakery orders'.
    """
    rows = [
        LABELS["privacy_row"].format(name=c.name, address=c.base_url)
        for c in connections
    ]
    return {
        "title": screens.SCREENS["S20"]["title"],
        "rows": rows,
        "empty": LABELS["privacy_empty"] if not rows else "",
        "never_sends": LABELS["never_sends"],
        "clear_list": LABELS["clear_list"],
        "clear_note": LABELS["clear_note"],
        "library_check_line": LABELS["library_check_line"],
        "library_download_line": LABELS["library_download_line"],
    }


def open_folder_report_texts(report) -> dict:
    """The open-a-project-folder report (S26), in plain words."""
    commands = ", ".join(
        f"{key}: {value}" for key, value in report.get("commands", {}).items()
    )
    baseline = report.get("baseline", {})
    return {
        "title": screens.SCREENS["S26"]["title"],
        "language": report.get("language") or "",
        "language_line": LABELS["language_word"].format(
            language=report.get("language") or "unknown"),
        "baseline_line": LABELS["baseline_line"].format(
            passed=len(baseline.get("passed", [])),
            failed=len(baseline.get("failed", [])),
            not_run=len(baseline.get("not_run", [])),
        ),
        "branch": report.get("branch") or "",
        "branch_line": (LABELS["branch_line"].format(
            copy_name=report["branch"])
            if report.get("branch") else LABELS["branch_pending"]),
        "commands_line": (LABELS["commands_line"].format(commands=commands)
                          if commands else LABELS["no_commands"]),
        "files_line": LABELS["files_line"].format(
            n=report.get("files_read", 0)),
        "checks_found_line": LABELS["checks_found_line"].format(
            n=len(baseline.get("passed", []))
            + len(baseline.get("failed", []))
            + len(baseline.get("not_run", []))),
        "how_to_run_line": (LABELS["how_to_run_line"].format(
            command=" ".join(report.get("commands", {}).get("checks", [])))
            if report.get("commands", {}).get("checks") else ""),
        "version_history_line": (LABELS["version_history_found"]
                                 if report.get("version_history") == "found"
                                 else LABELS["version_history_none"]),
        "create_history": LABELS["create_history"],
        "skip_history": LABELS["skip_history"],
        "problems": list(report.get("problems", [])),
    }


def starters_screen_texts() -> dict:
    """The starters screen (S16): ready-made cards, my starters honest."""
    from .. import starters

    cards = [
        {
            "id": starter.id,
            "title": starter.title,
            "line": starter.line,
            "parts": LABELS["starter_parts"].format(
                parts=starter.typical_parts),
        }
        for starter in starters.ready_made()
    ]
    return {
        "title": screens.SCREENS["S16"]["title"],
        "ready_made": LABELS["ready_made"],
        "cards": cards,
        "my_starters": LABELS["my_starters"],
        "my_starters_empty": LABELS["my_starters_empty"],
        "use_starter": LABELS["use_starter"],
    }


def problem_screen_texts(msg: dict) -> dict:
    """The problem screen (S9): the three parts, the code under Details."""
    from ..words import format_message

    return {
        "title": screens.SCREENS["S9"]["title"],
        "message": format_message(msg),
        "what_happened": msg.get("title", ""),
        "why": msg.get("why", ""),
        "what_to_do": msg.get("action", ""),
        "code": msg.get("details", {}).get("code", ""),
        "try_again": LABELS["try_again"],
        "choose_model": LABELS["choose_model"],
        "open_settings": LABELS["open_settings"],
        "stop_building": LABELS["stop_building"],
        "details_label": LABELS["details_label"],
        "note": LABELS["try_no_seam"],
    }


def help_screen_texts(query: str = "", topic_id: str = None) -> dict:
    """The help screen (S21): the topic list, the search, one topic."""
    from .. import help as help_data

    topics = help_data.search(query) if query.strip() else help_data.all_topics()
    chosen = None
    if topic_id is not None:
        chosen = help_data.find_topic(topic_id)
    if chosen is None and topics:
        chosen = topics[0]
    return {
        "title": screens.SCREENS["S21"]["title"],
        "rows": [t.title for t in topics],
        "ids": [t.id for t in topics],
        "chosen_title": chosen.title if chosen else "",
        "chosen_body": list(chosen.body) if chosen else [],
        "chosen_codes": list(chosen.codes) if chosen else [],
        "query": query,
        "search_hint": LABELS["help_search_hint"],
        "search": LABELS["help_search"],
        "body_heading": LABELS["help_body_heading"],
    }


def code_screen_texts(folder, bp, state=None, selected_file: str = "") -> dict:
    """The code screen (S11): the project's files and one file's content."""
    from pathlib import Path

    files = []
    seen = set()
    about = {}
    for piece in bp.pieces_in_order():
        for relpath in piece.files:
            if relpath not in seen:
                seen.add(relpath)
                files.append(relpath)
            about[relpath] = {
                "part": piece.part,
                "piece": f"{piece.id} - {piece.title}",
                "checks": list(piece.checks),
                "implements": list(piece.implements),
            }
    changed = list(state.changed_by_you) if state is not None else []
    content = ""
    note = LABELS["code_no_file"]
    if selected_file and selected_file in seen:
        note = LABELS["code_missing_file"]
        if folder is not None:
            path = Path(folder) / selected_file
            if path.exists():
                note = ""
                lines = path.read_text(
                    encoding="utf-8", errors="replace").splitlines()
                content = "\n".join(f"{n:4}  {line}"
                                    for n, line in enumerate(lines[:60], 1))
                if len(lines) > 60:
                    content += f"\n... ({len(lines) - 60} more lines)"
    return {
        "title": screens.SCREENS["S11"]["title"],
        "files": files,
        "changed": changed,
        "selected": selected_file,
        "content": content,
        "note": note,
        "about": about.get(selected_file, {}),
        "changed_note": LABELS["file_changed_badge"] if selected_file in changed else "",
        "empty": "" if files else LABELS["code_no_folder"],
        "headings": [LABELS["file_tree_heading"], LABELS["file_about_heading"]],
    }


def welcome_back_texts(projects) -> dict:
    """The welcome-back screen (S22): the projects that were interrupted."""
    rows = [
        {
            "id": project["id"],
            "name": project["name"],
            "line": LABELS["welcome_line"].format(name=project["name"]),
        }
        for project in projects
        if project.get("status") in ("paused", "stopped", "failed")
    ]
    return {
        "title": screens.SCREENS["S22"]["title"],
        "rows": rows,
        "empty": LABELS["welcome_empty"] if not rows else "",
        "continue_label": LABELS["continue_label"],
        "look_first": LABELS["look_first"],
        "not_now": LABELS["not_now"],
    }


def save_share_texts(size_gb: float = 0.0) -> dict:
    """The save-and-share screen (S23): what to save, and where."""
    return {
        "title": screens.SCREENS["S23"]["title"],
        "what_save": LABELS["what_save"],
        "save_archive": LABELS["save_archive"],
        "save_report": LABELS["save_report"],
        "report_format": LABELS["report_format"],
        "formats": ["Markdown", "HTML", "PDF"],
        "keep_note": LABELS["keep_note"],
        "save_button": LABELS["save_button"],
        "size": LABELS["size_gb"].format(gb=f"{size_gb:.1f}") if size_gb else "",
        "note": LABELS["save_no_seam"],
    }


def problem_report_texts(included: list) -> dict:
    """The report-a-problem screen (S24): what goes in the file."""
    return {
        "title": screens.SCREENS["S24"]["title"],
        "explain": LABELS["report_explain"],
        "included": included,
        "included_heading": LABELS["included"],
        "not_included": LABELS["not_included"],
        "not_included_items": LABELS["not_included_items"],
        "include_helpers": LABELS["include_helpers"],
        "helpers_warn": LABELS["helpers_warn"],
        "save_the_file": LABELS["save_the_file"],
        "note": LABELS["report_no_seam"],
    }


def about_texts(version: str, licences: list) -> dict:
    """The about screen (S25): the name, the note, the licences."""
    return {
        "title": screens.SCREENS["S25"]["title"],
        "name": "Local Agent Studio",
        "version": version,
        "ai_note": LABELS["ai_note"],
        # COM-3: the intended-use statement - no models are shipped and
        # generated software is a draft that needs review before use in
        # safety-critical or regulated settings. Plain words on purpose.
        "intended_use": (
            "What this app is for: it plans and builds small software on "
            "your computer, using the AI models you choose and connect. "
            "The app ships no AI models of its own, and nothing you type "
            "or build leaves this computer. The software it writes is a "
            "draft: read it and run its checks before you rely on it, and "
            "do not use it as it comes where mistakes could hurt people "
            "or property, or break a law or regulation."
        ),
        "licences_heading": LABELS["licences"],
        "licences": licences,
        "support": LABELS["support"],
    }


def first_run_texts(summary, step: int = 1, tiny_outcome: str = "",
                    download_state: str = "") -> dict:
    """The first-run guide (S1): six steps, every number measured."""
    rows = []
    if summary is not None:
        rows = [
            (LABELS["first_run_memory"],
             f"{summary.memory_total_gb} GB total, "
             f"{summary.memory_available_gb} GB free"),
            (LABELS["first_run_graphics"],
             f"{summary.graphics_name}"
             + (f", {summary.graphics_memory_gb} GB" if summary.graphics_memory_gb else "")),
            (LABELS["first_run_free_space"], f"{summary.disk_free_gb} GB free"),
            (LABELS["first_run_tools_found"],
             ", ".join(summary.tools_found) or "none found"),
            (LABELS["first_run_protection"], summary.protection_line()),
        ]
    step = max(1, min(step, 6))
    texts = {
        "title": LABELS["first_run_welcome"],
        "step": step,
        "step_line": LABELS["first_run_step_line"].format(n=step),
        "intro": LABELS["first_run_intro"],
        "get_started": LABELS["first_run_get_started"],
        "continue_setup": LABELS["first_run_continue"],
        "checking": LABELS["first_run_checking"],
        "verdict": summary.verdict() if summary is not None else "",
        "rows": rows,
        "path_title": LABELS["first_run_path_title"],
        "path_setup": LABELS["first_run_path_setup"],
        "path_existing": LABELS["first_run_path_existing"],
        "path_file": LABELS["first_run_path_file"],
        "path_note": LABELS["first_run_path_note"],
        "quality_title": LABELS["first_run_quality_title"],
        "download_title": LABELS["first_run_download_title"],
        "download_note": LABELS["first_run_download_waiting"],
        "download_paused": LABELS["first_run_download_paused"]
        if download_state == "paused" else "",
        "download_no_internet": LABELS["first_run_download_no_internet"]
        if download_state == "no_internet" else "",
        "tiny_title": LABELS["first_run_tiny_title"],
        "tiny_waiting": LABELS["first_run_tiny_waiting"],
        "tiny_outcome": tiny_outcome,
        "ready": LABELS["first_run_ready"],
        "can": LABELS["first_run_can"],
        "cannot": LABELS["first_run_cannot"],
        "start": LABELS["first_run_start"],
    }
    return texts


def contract_screen_texts(bp, contract_id: str) -> dict:
    """The contract screen (S6): one promise between the parts, in full."""
    contract = None
    for c in bp.contracts:
        if c.id == contract_id:
            contract = c
            break
    if contract is None:
        return {
            "title": screens.SCREENS["S6"]["title"],
            "unknown": LABELS["contract_no_seam"].format(name=contract_id),
        }
    offered_by = ""
    for part in bp.parts:
        if part.id == contract.part:
            offered_by = part.name
            break
    used_by = []
    for piece in bp.pieces_in_order():
        if contract.id in piece.implements or contract.id in piece.uses:
            used_by.append(piece.label())
    signature = contract.signature or {}
    params = ", ".join(
        f"{p.get('name')}: {p.get('type')}"
        for p in signature.get("parameters", [])
    ) or "nothing"
    errors = ", ".join(signature.get("errors", [])) or "nothing named"
    examples = contract.examples or []
    return {
        "title": screens.SCREENS["S6"]["title"],
        "name": contract.name,
        "plain": contract.plain_text,
        "inputs": LABELS["contract_inputs_line"].format(inputs=params),
        "outputs": LABELS["contract_outputs_line"].format(
            outputs=signature.get("returns", "None")),
        "errors": LABELS["contract_errors_line"].format(errors=errors),
        "example": LABELS["contract_example_line"].format(
            example=examples[0] if examples else "none yet"),
        "offered_by": LABELS["contract_offer_line"].format(part=offered_by),
        "used_by": LABELS["contract_used_by_line"].format(
            pieces=", ".join(used_by) or "no piece yet"),
        "as_code_heading": LABELS["contract_as_code"],
        "as_code": contract.stub_text(),
        "edit_note": LABELS["contract_edit_note"],
    }


# Provider setup notes (S18), shown under Details on the connect dialog.
# spec 3.2 puts these words under Advanced and Details only, which is
# where the connect dialog shows them.
PROVIDER_NOTES = {
    "unsloth": (
        "Unsloth Studio: create a key under Settings, then API.",
        "Unsloth Studio can run its own tools. This app switches them off "
        "for every request.",
        "This app has tools turned on. Turn them off in Unsloth Studio for "
        "extra safety.",
    ),
}


def connect_screen_texts(saved) -> dict:
    """The connect screen (S18): form labels, known apps, saved rows."""
    from ..connections import KNOWN_APPS

    rows = [
        {
            "line": LABELS["saved_line"].format(name=c.name, url=c.base_url)
            + (LABELS["saved_verified"] if c.verified else ""),
        }
        for c in saved
    ]
    return {
        "title": LABELS["connect_title"],
        "hint": LABELS["connect_hint"],
        "provider_notes": PROVIDER_NOTES.get("unsloth", ()),
        "known": [name for name, _url, _key in KNOWN_APPS],
        "saved": rows,
        "name": LABELS["name_label"],
        "address": LABELS["address_label"],
        "key": LABELS["key_label"],
        "test": LABELS["test_connection"],
        "save": LABELS["save_connection"],
        "key_password_manager": LABELS["key_password_manager"],
        "no_password_manager": LABELS["no_password_manager"],
        "no_password_manager_button": LABELS["no_password_manager_button"],
    }


def connect_result_texts(connection) -> dict:
    """The line shown after a test: honest about what was found."""
    if connection.verified:
        count = len(connection.models)
        found = LABELS["one_model"] if count == 1 else LABELS["models_found"].format(count=count)
        line = f"{LABELS['verified_line'].format(name=connection.name)} {found}"
    else:
        line = LABELS["not_verified"]
    return {"line": line, "models": list(connection.models)}


def connect_error_texts(message: dict) -> dict:
    """A refused or failed connection, through the message formula."""
    from ..words import format_message

    return {"line": format_message(message)}


def no_keyring_dialog_texts() -> dict:
    """The no-keyring dialog (S18): the bound message as its own dialog."""
    return {
        "heading": LABELS["no_keyring_heading"],
        "body": LABELS["no_password_manager"],
        "close": LABELS["close"],
    }


def look_for_models_result_texts(found: list) -> list:
    """The lines under the Look-for-new-models button (S19): each file in
    the models folder no catalog entry claims, with its size."""
    if not found:
        return [LABELS["look_result_none"]]
    return [
        f"{row['name']} - {row['size_bytes'] / (1024 ** 3):.1f} GB"
        for row in found
    ]


def change_screen_texts(plan) -> dict:
    """The S14 card: the change plan in plain words, before and after."""
    from ..change import CHANGE_KINDS

    rows = [
        f"{piece['title']} ({', '.join(piece.get('files', []))})"
        for piece in plan.new_pieces
    ]
    return {
        "title": LABELS["change_title"],
        "kind": LABELS["change_kind"].format(
            kind=CHANGE_KINDS.get(plan.kind, plan.kind)
        ),
        "request": LABELS["change_request"].format(request=plan.request),
        "card": LABELS["change_card"].format(summary=plan.summary_line()),
        "estimate_line": LABELS["change_estimate_line"],
        "changed": list(plan.pieces_to_change),
        "rebuild": list(plan.rebuild),
        "new_pieces": rows,
        "checks": list(plan.checks_to_add),
        "problems": list(plan.problems),
        "build_button": LABELS["build_change"],
        "can_build": plan.clean(),
        "separate_copy": LABELS["separate_copy"],
        "paste_placeholder": LABELS["paste_placeholder"],
        "plan_summary": LABELS["plan_summary"].format(
            pieces=len(plan.pieces_to_change) + len(plan.new_pieces),
            checks=len(plan.checks_to_add)),
    }


def home_screen_texts() -> dict:
    """The home screen: the four kinds of work as buttons."""
    return {
        "title": LABELS["home_title"],
        "hint": LABELS["job_hint"],
        "jobs": list(screens.JOB_TYPES),
    }


def not_on_disk_message() -> dict:
    """Pressing Start with the model file missing (6.3)."""
    return plain_message(
        "The model file isn't on this computer yet.",
        "The catalog entry is here, the file is not.",
        "Press Download, or choose a model that is already here.",
        "MODEL-NOT-ON-DISK",
    )


# -- widget assembly (CI display smoke) -----------------------------------------


def _collect(widget, texts: list) -> None:
    widget.texts = texts  # the smoke asserts against exactly what was rendered


def build_home_screen(on_pick=None):
    """The home screen: heading, hint, one button per kind of work."""
    _require()
    texts = home_screen_texts()
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin_top=24,
                   margin_bottom=24, margin_start=24, margin_end=24)
    title = Gtk.Label(label=texts["title"], xalign=0)
    title.add_css_class("title-2")
    page.append(title)
    hint = Gtk.Label(label=texts["hint"], xalign=0)
    hint.add_css_class("dim-label")
    page.append(hint)
    buttons = []
    for job in texts["jobs"]:
        button = Gtk.Button(label=job)
        buttons.append(button)
        if on_pick is not None:
            button.connect("clicked", lambda _b, j=job: on_pick(j))
        page.append(button)
    _collect(page, texts)
    page.job_buttons = buttons
    return page


def build_models_screen(rows: list, note: str = "", on_download=None):
    """The models screen: one honest row per catalog entry."""
    _require()
    texts = models_screen_texts(rows, note)
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin_top=24,
                   margin_bottom=24, margin_start=24, margin_end=24)
    title = Gtk.Label(label=texts["title"], xalign=0)
    title.add_css_class("title-2")
    page.append(title)
    rendered = []
    buttons = []
    if texts["empty"]:
        empty = Gtk.Label(label=texts["empty"], xalign=0)
        page.append(empty)
    if texts["note"]:
        note_label = Gtk.Label(label=texts["note"], xalign=0, wrap=True)
        note_label.add_css_class("dim-label")
        page.append(note_label)
    for row_texts in texts["rows"]:
        row_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        row_box.append(Gtk.Label(label=row_texts["title"], xalign=0))
        row_box.append(Gtk.Label(label=row_texts["purpose"], xalign=0))
        row_box.append(Gtk.Label(label=row_texts["size"], xalign=0))
        if row_texts["licence"]:
            row_box.append(Gtk.Label(label=row_texts["licence"], xalign=0))
        fit = Gtk.Label(label=row_texts["fit"], xalign=0)
        fit.add_css_class("dim-label")
        row_box.append(fit)
        button = Gtk.Button(label=row_texts["button"])
        if row_texts["downloaded"]:
            button.set_sensitive(False)
        elif on_download is not None:
            button.connect("clicked", lambda _b, r=row_texts: on_download(r))
        buttons.append(button)
        row_box.append(button)
        page.append(row_box)
        rendered.append(row_texts)
    note_label = Gtk.Label(label=texts["remove_confirm"], xalign=0, wrap=True)
    note_label.add_css_class("dim-label")
    page.append(note_label)
    _collect(page, {"title": texts["title"], "note": texts["note"],
                    "empty": texts["empty"], "rows": rendered,
                    "remove_confirm": texts["remove_confirm"]})
    page.download_buttons = buttons
    return page


def build_review_screen(review, on_start=None, on_pick_contract=None):
    """The review screen: the plan in plain words, Start gated on checks."""
    _require()
    texts = review_screen_texts(review)
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin_top=24,
                   margin_bottom=24, margin_start=24, margin_end=24)
    title = Gtk.Label(label=texts["title"], xalign=0)
    title.add_css_class("title-2")
    page.append(title)
    page.append(Gtk.Label(label=texts["goal"], xalign=0, wrap=True))
    if texts["strategy"]:
        page.append(Gtk.Label(label=texts["strategy"], xalign=0, wrap=True))
    if texts["estimate"]:
        page.append(Gtk.Label(label=texts["estimate"], xalign=0, wrap=True))
    for header, items, key in (
        (LABELS["features_header"], texts["features"], "features"),
        (LABELS["non_goals_header"], texts["non_goals"], "non_goals"),
        (LABELS["parts_header"], texts["parts"], "parts"),
        (LABELS["pieces_header"], [p["line"] for p in texts["pieces"]], "pieces"),
        (LABELS["criteria_header"], texts["criteria"], "criteria"),
        (LABELS["assumptions_header"], texts["assumptions"], "assumptions"),
    ):
        if not items:
            continue
        heading = Gtk.Label(label=header, xalign=0)
        heading.add_css_class("heading")
        page.append(heading)
        for item in items:
            page.append(Gtk.Label(label=str(item), xalign=0, wrap=True))
    if texts.get("size_note"):
        page.append(Gtk.Label(label=texts["size_note"], xalign=0, wrap=True))
        page.append(Gtk.Label(label=texts["may_add_libraries"], xalign=0,
                              wrap=True))
    if texts.get("plan_failed"):
        page.append(Gtk.Label(label=texts["plan_failed"], xalign=0, wrap=True))
    contract_buttons = []
    if texts["contracts"]:
        heading = Gtk.Label(label=LABELS["contracts_heading"], xalign=0)
        heading.add_css_class("heading")
        page.append(heading)
        for row in texts["contracts"]:
            button = Gtk.Button(label=f"{row['name']} - {row['plain']}")
            button.add_css_class("flat")
            if on_pick_contract is not None:
                button.connect(
                    "clicked", lambda _b, cid=row["id"]: on_pick_contract(cid))
            page.append(button)
            contract_buttons.append(button)
        page.append(Gtk.Label(label=texts["checks_note"], xalign=0, wrap=True))
    if texts["problems"]:
        heading = Gtk.Label(label=LABELS["problems_header"], xalign=0)
        heading.add_css_class("heading")
        page.append(heading)
        for problem in texts["problems"]:
            page.append(Gtk.Label(label=problem, xalign=0, wrap=True))
    start = Gtk.Button(label=texts["start_button"])
    start.set_sensitive(texts["start_enabled"])
    if on_start is not None and texts["start_enabled"]:
        start.connect("clicked", lambda _b: on_start())
    page.append(start)
    if not texts["start_enabled"]:
        page.append(Gtk.Label(label=LABELS["cannot_start"], xalign=0, wrap=True))
    _collect(page, texts)
    page.start_button = start
    page.contract_buttons = contract_buttons
    return page


def build_build_screen(bp, state, on_pause=None, on_stop=None):
    """The build screen (S7): piece rows, progress, needs-you questions."""
    _require()
    texts = build_screen_texts(bp, state)
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin_top=24,
                   margin_bottom=24, margin_start=24, margin_end=24)
    title = Gtk.Label(label=texts["title"], xalign=0)
    title.add_css_class("title-2")
    page.append(title)
    page.append(Gtk.Label(label=texts["progress"], xalign=0))
    for row in texts["rows"]:
        line = f"{row['label']}: {row['title']} - {row['status_word']}"
        page.append(Gtk.Label(label=line, xalign=0, wrap=True))
    if texts.get("activity"):
        heading = Gtk.Label(label=texts["activity_heading"], xalign=0)
        heading.add_css_class("heading")
        page.append(heading)
        for item in texts["activity"]:
            page.append(Gtk.Label(label=item, xalign=0, wrap=True))
    if texts.get("state_line"):
        page.append(Gtk.Label(label=texts["state_line"], xalign=0, wrap=True))
    if texts.get("restore_note"):
        page.append(Gtk.Label(label=texts["restore_note"], xalign=0, wrap=True))
    page.append(Gtk.Label(label=texts["paused_after"], xalign=0, wrap=True))
    if texts["needs_you"]:
        heading = Gtk.Label(label=LABELS["needs_you_header"], xalign=0)
        heading.add_css_class("heading")
        page.append(heading)
        for item in texts["needs_you"]:
            page.append(Gtk.Label(label=item, xalign=0, wrap=True))
    buttons = []
    for key, handler in (("pause", on_pause), ("stop", on_stop)):
        button = Gtk.Button(label=texts[key])
        button.set_sensitive(texts["building"])
        if handler is not None:
            button.connect("clicked", lambda _b, h=handler: h())
        buttons.append(button)
        page.append(button)
    _collect(page, texts)
    page.build_buttons = buttons
    return page


def build_activity_texts(facts) -> dict:
    """The build screen's activity words (S7), from the replayed facts.

    facts: mins_so_far, hours_left, mins_left, assembly (first, second),
    paused_after, asleep, hours_total, on_battery, disk_low. The assembly
    line's spec example: 'Joining the data part to the logic part'.
    """
    return {
        "time_left_line": (LABELS["time_left_line"].format(
            mins=facts.get("mins_so_far", 0),
            hours=facts.get("hours_left", 1),
            rest=facts.get("mins_left", 0))
            if facts.get("mins_so_far") else ""),
        "assembly_line": (LABELS["assembly_line"].format(
            first=facts["assembly"][0], second=facts["assembly"][1])
            if facts.get("assembly") else ""),
        "paused_line": (LABELS["paused_line"].format(
            n=facts["paused_after"]) if facts.get("paused_after") else ""),
        "sleep_line": LABELS["sleep_line"] if facts.get("asleep") else "",
        "battery_line": (LABELS["battery_line"].format(
            hours=facts["hours_total"]) if facts.get("on_battery") else ""),
        "wait_plugged": LABELS["wait_plugged"] if facts.get("on_battery") else "",
        "disk_note_line": (LABELS["disk_note_line"]
                           if facts.get("disk_low") else ""),
        "dismiss": LABELS["dismiss"],
    }


def build_results_screen(report, on_open_folder=None):
    """The results screen (S10): chip, criteria, not-checked, how to run it."""
    _require()
    texts = results_screen_texts(report)
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin_top=24,
                   margin_bottom=24, margin_start=24, margin_end=24)
    title = Gtk.Label(label=texts["title"], xalign=0)
    title.add_css_class("title-2")
    page.append(title)
    page.append(Gtk.Label(label=texts["headline"], xalign=0, wrap=True))
    chip = Gtk.Label(label=texts["chip"], xalign=0)
    chip.add_css_class("heading")
    page.append(chip)
    if texts["criteria"]:
        heading = Gtk.Label(label=LABELS["criteria_header"], xalign=0)
        heading.add_css_class("heading")
        page.append(heading)
        for item in texts["criteria"]:
            page.append(Gtk.Label(label=item, xalign=0, wrap=True))
    if texts["not_checked"]:
        heading = Gtk.Label(label=LABELS["not_checked_header"], xalign=0)
        heading.add_css_class("heading")
        page.append(heading)
        for item in texts["not_checked"]:
            page.append(Gtk.Label(label=item, xalign=0, wrap=True))
    if texts["problems"]:
        heading = Gtk.Label(label=LABELS["problems_header"], xalign=0)
        heading.add_css_class("heading")
        page.append(heading)
        for item in texts["problems"]:
            page.append(Gtk.Label(label=item, xalign=0, wrap=True))
    if texts["run"]:
        heading = Gtk.Label(label=LABELS["run_header"], xalign=0)
        heading.add_css_class("heading")
        page.append(heading)
        page.append(Gtk.Label(label=texts["run"], xalign=0, wrap=True))
    page.append(Gtk.Label(label=texts["mistakes_note"], xalign=0, wrap=True))
    open_button = Gtk.Button(label=texts["open_folder"])
    if on_open_folder is not None:
        open_button.connect("clicked", lambda _b: on_open_folder())
    page.append(open_button)
    _collect(page, texts)
    page.open_button = open_button
    return page


def build_no_keyring_dialog(parent=None):
    """The no-keyring message as its own dialog (S18). The caller presents
    it; the same dialog builder serves the app and the smoke test."""
    _require()
    texts = no_keyring_dialog_texts()
    dialog = Gtk.Dialog(transient_for=parent, modal=True,
                        title=texts["heading"])
    box = dialog.get_content_area()
    box.append(Gtk.Label(label=texts["body"], wrap=True, margin_top=12,
                         margin_bottom=12, margin_start=12, margin_end=12))
    dialog.add_button(texts["close"], Gtk.ResponseType.CLOSE)
    dialog.connect("response", lambda d, _r: d.destroy())
    _collect(dialog, texts)
    return dialog


def build_folder_chooser(parent=None, on_pick=None):
    """The native folder chooser (S26): the platform's own dialog, built
    on demand. The chosen folder path goes to on_pick; nothing is stored."""
    _require()
    chooser = Gtk.FileChooserNative.new(
        screens.SCREENS["S26"]["title"], parent,
        Gtk.FileChooserAction.SELECT_FOLDER, LABELS["use_project"],
        LABELS["cancel"],
    )
    if on_pick is not None:
        def _on_response(dialog, response):
            if response == Gtk.ResponseType.ACCEPT:
                chosen = dialog.get_file()
                if chosen is not None:
                    on_pick(chosen.get_path())
        chooser.connect("response", _on_response)
    chooser.texts = {"title": screens.SCREENS["S26"]["title"],
                     "accept": LABELS["use_project"],
                     "cancel": LABELS["cancel"]}
    return chooser


def build_connect_screen(saved=None, on_test=None, on_save=None,
                         on_no_keyring=None):
    """The connect screen (S18): the form, Test and Save, the saved rows.

    The Test button runs the caller's callback with the form values (the
    real connections layer); Save is enabled only after a verified test.
    """
    _require()
    texts = connect_screen_texts(saved or [])
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=24,
                   margin_bottom=24, margin_start=24, margin_end=24)
    title = Gtk.Label(label=texts["title"], xalign=0)
    title.add_css_class("title-2")
    page.append(title)
    hint = Gtk.Label(label=texts["hint"], xalign=0, wrap=True)
    hint.add_css_class("dim-label")
    page.append(hint)
    entries = {}
    for key, label_text in (("name", texts["name"]), ("address", texts["address"]),
                            ("key", texts["key"])):
        label = Gtk.Label(label=label_text, xalign=0)
        label.add_css_class("heading")
        page.append(label)
        entry = Gtk.Entry()
        if key == "address":
            entry.set_placeholder_text("http://localhost:1234")
        if key == "name" and texts["known"]:
            entry.set_placeholder_text(texts["known"][0])
        page.append(entry)
        entries[key] = entry
    test_button = Gtk.Button(label=texts["test"])
    if on_test is not None:
        test_button.connect("clicked", lambda _b: on_test(
            entries["name"].get_text(), entries["address"].get_text(),
            entries["key"].get_text(),
        ))
    page.append(test_button)
    save_button = Gtk.Button(label=texts["save"])
    save_button.set_sensitive(False)  # enabled after a verified test
    if on_save is not None:
        save_button.connect("clicked", lambda _b: on_save())
    page.append(save_button)
    result = Gtk.Label(label="", xalign=0, wrap=True)
    page.append(result)
    if texts["saved"]:
        heading = Gtk.Label(label=LABELS["saved_header"], xalign=0)
        heading.add_css_class("heading")
        page.append(heading)
        for row in texts["saved"]:
            page.append(Gtk.Label(label=row["line"], xalign=0, wrap=True))
    if texts["known"]:
        heading = Gtk.Label(label=LABELS["known_header"], xalign=0)
        heading.add_css_class("heading")
        page.append(heading)
        page.append(Gtk.Label(label=", ".join(texts["known"]), xalign=0, wrap=True))
    key_note = Gtk.Label(label=texts["key_password_manager"], xalign=0,
                         wrap=True)
    key_note.add_css_class("dim-label")
    page.append(key_note)
    page.append(Gtk.Label(label=texts["no_password_manager"], xalign=0,
                          wrap=True))
    no_keyring_button = Gtk.Button(label=texts["no_password_manager_button"])
    if on_no_keyring is not None:
        no_keyring_button.connect("clicked", lambda _b: on_no_keyring())
    page.append(no_keyring_button)
    _collect(page, texts)
    page.entries = entries
    page.test_button = test_button
    page.save_button = save_button
    page.result_label = result
    page.no_keyring_button = no_keyring_button
    return page


def build_change_screen(plan, on_build=None):
    """The change screen (S14): the plan card; Build only when it is clean."""
    _require()
    texts = change_screen_texts(plan)
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=24,
                   margin_bottom=24, margin_start=24, margin_end=24)
    title = Gtk.Label(label=texts["title"], xalign=0)
    title.add_css_class("title-2")
    page.append(title)
    page.append(Gtk.Label(label=texts["kind"], xalign=0))
    page.append(Gtk.Label(label=texts["request"], xalign=0, wrap=True))
    card = Gtk.Label(label=texts["card"], xalign=0, wrap=True)
    card.add_css_class("heading")
    page.append(card)
    for header, items, key in (
        (LABELS["pieces_header"], texts["changed"], "changed"),
        (LABELS["rebuild_header"], texts["rebuild"], "rebuild"),
        (LABELS["new_pieces_header"], texts["new_pieces"], "new_pieces"),
        (LABELS["checks_affected_header"], texts["checks"], "checks"),
    ):
        if not items:
            continue
        heading = Gtk.Label(label=header, xalign=0)
        heading.add_css_class("heading")
        page.append(heading)
        for item in items:
            page.append(Gtk.Label(label=str(item), xalign=0, wrap=True))
    if texts["problems"]:
        heading = Gtk.Label(label=LABELS["problems_header"], xalign=0)
        heading.add_css_class("heading")
        page.append(heading)
        for problem in texts["problems"]:
            page.append(Gtk.Label(label=problem, xalign=0, wrap=True))
    page.append(Gtk.Label(label=texts["separate_copy"], xalign=0, wrap=True))
    build_button = Gtk.Button(label=texts["build_button"])
    build_button.set_sensitive(texts["can_build"])
    if on_build is not None and texts["can_build"]:
        build_button.connect("clicked", lambda _b: on_build())
    page.append(build_button)
    _collect(page, texts)
    page.build_button = build_button
    return page


def build_request_screen(job_type, on_continue=None):
    """The request screen (S2): the text box that starts a request flow."""
    _require()
    texts = request_screen_texts(job_type)
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=24,
                   margin_bottom=24, margin_start=24, margin_end=24)
    title = Gtk.Label(label=texts["title"], xalign=0)
    title.add_css_class("title-2")
    page.append(title)
    hint = Gtk.Label(label=texts["hint"], xalign=0, wrap=True)
    hint.add_css_class("dim-label")
    page.append(hint)
    job = Gtk.Label(label=texts["job"], xalign=0)
    job.add_css_class("heading")
    page.append(job)
    label = Gtk.Label(label=texts["label"], xalign=0)
    page.append(label)
    entry = Gtk.Entry()
    entry.set_placeholder_text("Track orders for my bakery, with a weekly summary.")
    if texts.get("prefill"):
        entry.set_text(texts["prefill"])
    page.append(entry)
    button = Gtk.Button(label=texts["continue"])
    if on_continue is not None:
        button.connect("clicked", lambda _b: on_continue(entry.get_text()))
    page.append(button)
    _collect(page, texts)
    page.request_entry = entry
    page.continue_button = button
    return page


def build_questions_screen(flow, on_save=None, on_plan=None, engine_ready=True):
    """The quick questions screen (S3): answers, then Make a blueprint.

    Make a blueprint is enabled only when the flow is ready; without a
    model connection the button stays disabled and the screen says so.
    """
    _require()
    texts = questions_screen_texts(flow)
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=24,
                   margin_bottom=24, margin_start=24, margin_end=24)
    title = Gtk.Label(label=texts["title"], xalign=0)
    title.add_css_class("title-2")
    page.append(title)
    entries = {}
    for row in texts["rows"]:
        label = Gtk.Label(label=row["text"], xalign=0)
        label.add_css_class("heading")
        page.append(label)
        entry = Gtk.Entry()
        if row["kind"] == "choice" and row["options"]:
            entry.set_placeholder_text(LABELS["options_hint"].format(
                options=" / ".join(row["options"])))
        else:
            entry.set_placeholder_text(row["text"])
        page.append(entry)
        entries[row["id"]] = entry
    save_button = Gtk.Button(label=texts["save"])
    if on_save is not None:
        save_button.connect("clicked", lambda _b: on_save(
            {qid: e.get_text() for qid, e in entries.items()}))
    page.append(save_button)
    plan_button = Gtk.Button(label=texts["plan_button"])
    plan_button.set_sensitive(texts["ready"] and engine_ready)
    if on_plan is not None:
        plan_button.connect("clicked", lambda _b: on_plan(
            {qid: e.get_text() for qid, e in entries.items()}))
    page.append(plan_button)
    note = Gtk.Label(label="", xalign=0, wrap=True)
    if not engine_ready:
        note.set_text(LABELS["no_engine"])
    elif texts["missing_line"]:
        note.set_text(texts["missing_line"])
    page.append(note)
    _collect(page, texts)
    page.question_entries = entries
    page.save_button = save_button
    page.plan_button = plan_button
    page.note_label = note
    return page


def build_projects_screen(texts, on_filter=None, on_open_folder=None):
    """The projects screen (S15): search, filters, rows, footer."""
    _require()
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=24,
                   margin_bottom=24, margin_start=24, margin_end=24)
    title = Gtk.Label(label=texts["title"], xalign=0)
    title.add_css_class("title-2")
    page.append(title)
    filter_buttons = []
    for name in texts["filters"]:
        button = Gtk.Button(label=name)
        button.set_sensitive(name != texts["filter"])
        if on_filter is not None and name != texts["filter"]:
            button.connect("clicked", lambda _b, f=name: on_filter(f))
        page.append(button)
        filter_buttons.append(button)
    if texts["rows"]:
        if texts["up_next"]:
            heading = Gtk.Label(label=LABELS["up_next_header"], xalign=0)
            heading.add_css_class("heading")
            page.append(heading)
        for row in texts["rows"]:
            page.append(Gtk.Label(label=row["line"], xalign=0, wrap=True))
    else:
        page.append(Gtk.Label(label=texts["nothing_here"] or texts["empty"],
                              xalign=0, wrap=True))
    footer = Gtk.Label(label=texts["footer"], xalign=0)
    footer.add_css_class("dim-label")
    page.append(footer)
    open_button = Gtk.Button(label=texts["open_folder"])
    if on_open_folder is not None:
        open_button.connect("clicked", lambda _b: on_open_folder())
    page.append(open_button)
    _collect(page, texts)
    page.filter_buttons = filter_buttons
    page.open_button = open_button
    return page


def build_history_screen(texts):
    """The history screen (S13): the project's events in plain words."""
    _require()
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=24,
                   margin_bottom=24, margin_start=24, margin_end=24)
    title = Gtk.Label(label=texts["title"], xalign=0)
    title.add_css_class("title-2")
    page.append(title)
    if texts["rows"]:
        for row in texts["rows"]:
            page.append(Gtk.Label(label=row, xalign=0, wrap=True))
    else:
        page.append(Gtk.Label(label=texts["empty"], xalign=0, wrap=True))
    page.append(Gtk.Label(label=texts["go_back_confirm"], xalign=0, wrap=True))
    _collect(page, texts)
    return page


def build_piece_detail_screen(texts):
    """The piece detail screen (S5): one piece, everything about it."""
    _require()
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=24,
                   margin_bottom=24, margin_start=24, margin_end=24)
    title = Gtk.Label(label=texts["title"], xalign=0)
    title.add_css_class("title-2")
    page.append(title)
    if texts["empty"]:
        page.append(Gtk.Label(label=texts["empty"], xalign=0, wrap=True))
        _collect(page, texts)
        return page
    name = Gtk.Label(label=texts["name"], xalign=0, wrap=True)
    name.add_css_class("title-4")
    page.append(name)
    status = Gtk.Label(label=texts["status_word"], xalign=0)
    status.add_css_class("dim-label")
    page.append(status)
    purpose = Gtk.Label(label=f"{LABELS['purpose_label']}: {texts['purpose']}",
                        xalign=0, wrap=True)
    page.append(purpose)
    for label, key in ((LABELS["files_label"], "files"),
                       (LABELS["checks_label"], "checks"),
                       (LABELS["depends_label"], "depends_on"),
                       (LABELS["implements_label"], "implements"),
                       (LABELS["uses_label"], "uses")):
        if texts[key]:
            line = f"{label}: {', '.join(texts[key])}"
            page.append(Gtk.Label(label=line, xalign=0, wrap=True))
    heading = Gtk.Label(label=texts["preview_heading"], xalign=0)
    heading.add_css_class("heading")
    page.append(heading)
    page.append(Gtk.Label(label=texts["preview"], xalign=0, wrap=True))
    _collect(page, texts)
    return page


def build_needs_you_screen(texts, on_answer=None, can_answer=True):
    """The needs-you screen (S8): one entry per question, answers recorded."""
    _require()
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=24,
                   margin_bottom=24, margin_start=24, margin_end=24)
    title = Gtk.Label(label=texts["title"], xalign=0)
    title.add_css_class("title-2")
    page.append(title)
    entries = {}
    answer_buttons = []
    for row in texts["rows"]:
        label = Gtk.Label(label=f"Piece {row['piece']}: {row['message']}",
                          xalign=0, wrap=True)
        page.append(label)
        entry = Gtk.Entry()
        entry.set_placeholder_text(texts["answer_label"])
        page.append(entry)
        button = Gtk.Button(label=texts["answer"])
        button.set_sensitive(can_answer)
        if on_answer is not None and can_answer:
            button.connect("clicked", lambda _b, f=row["form"], e=entry:
                           on_answer(f, e.get_text()))
        page.append(button)
        entries[row["form"]] = entry
        answer_buttons.append(button)
    if not texts["rows"]:
        page.append(Gtk.Label(label=texts["empty"], xalign=0, wrap=True))
    note_text = texts["note"]
    if not can_answer and texts["rows"]:
        note_text = LABELS["needs_you_no_writer"]
    note = Gtk.Label(label=note_text, xalign=0, wrap=True)
    note.add_css_class("dim-label")
    page.append(note)
    _collect(page, texts)
    page.answer_entries = entries
    page.answer_buttons = answer_buttons
    return page


def build_run_screen(texts, on_run=None, can_run=False):
    """The run screen (S12): how to run what was built."""
    _require()
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=24,
                   margin_bottom=24, margin_start=24, margin_end=24)
    title = Gtk.Label(label=texts["title"], xalign=0)
    title.add_css_class("title-2")
    page.append(title)
    chip = Gtk.Label(label=LABELS["chip_line"].format(chip=texts["chip"]), xalign=0)
    chip.add_css_class("dim-label")
    page.append(chip)
    if texts["instructions"]:
        instructions = Gtk.Label(label=texts["instructions"], xalign=0, wrap=True)
        page.append(instructions)
    note = Gtk.Label(label=texts["note"], xalign=0, wrap=True)
    note.add_css_class("dim-label")
    page.append(note)
    button = Gtk.Button(label=texts["run_here"])
    button.set_sensitive(can_run)
    if on_run is not None and can_run:
        button.connect("clicked", lambda _b: on_run())
    page.append(Gtk.Label(label=texts["run_window_note"], xalign=0, wrap=True))
    page.append(Gtk.Label(label=texts["allow_internet"], xalign=0, wrap=True))
    page.append(Gtk.Label(label=texts["allow_internet_note"], xalign=0,
                          wrap=True))
    page.append(Gtk.Label(label=texts["allow_internet_trust"], xalign=0,
                          wrap=True))
    if not can_run:
        page.append(Gtk.Label(label=LABELS["run_no_runner"], xalign=0, wrap=True))
    page.append(button)
    _collect(page, texts)
    page.run_button = button
    return page


def build_settings_screen(texts, on_memory=None, on_battery=None,
                          on_open_privacy=None, on_look_for_models=None):
    """The settings screen (S19): pages as groups, two real switches."""
    _require()
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=24,
                   margin_bottom=24, margin_start=24, margin_end=24)
    title = Gtk.Label(label=texts["title"], xalign=0)
    title.add_css_class("title-2")
    page.append(title)

    def heading(text):
        label = Gtk.Label(label=text, xalign=0)
        label.add_css_class("heading")
        page.append(label)

    heading(texts["engine_page"])
    page.append(Gtk.Label(label=texts["engine_line"], xalign=0, wrap=True))
    heading(texts["folders_page"])
    for line in texts["folders"]:
        page.append(Gtk.Label(label=line, xalign=0, wrap=True))
    heading(texts["building_page"])
    switches = []
    for text, active, callback in (
            (texts["free_memory"], texts["memory_free"], on_memory),
            (texts["warn_battery"], texts["battery_warn"], on_battery)):
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        row.append(Gtk.Label(label=text, xalign=0, wrap=True,
                             hexpand=True))
        switch = Gtk.Switch(active=active)
        if callback is not None:
            switch.connect("notify::active",
                           lambda sw, _p, cb=callback: cb(sw.get_active()))
        row.append(switch)
        page.append(row)
        switches.append(switch)
    heading(texts["privacy_page"])
    privacy_button = Gtk.Button(label=texts["open_privacy"])
    if on_open_privacy is not None:
        privacy_button.connect("clicked", lambda _b: on_open_privacy())
    page.append(privacy_button)
    page.append(Gtk.Label(label=texts["never_sends"], xalign=0, wrap=True))
    delete = Gtk.Button(label=texts["delete_all"])
    delete.set_sensitive(False)
    page.append(delete)
    page.append(Gtk.Label(label=texts["delete_disabled"], xalign=0, wrap=True))
    page.append(Gtk.Label(label=texts["appearance_line"], xalign=0, wrap=True))
    page.append(Gtk.Label(label=texts["language_line"], xalign=0, wrap=True))
    look_button = Gtk.Button(label=texts["look_for_models"])
    if on_look_for_models is not None:
        look_button.connect("clicked", lambda _b: on_look_for_models())
    page.append(look_button)
    look_result = Gtk.Label(label="", xalign=0, wrap=True)
    page.append(look_result)
    _collect(page, texts)
    page.switches = switches
    page.privacy_button = privacy_button
    page.delete_button = delete
    page.look_button = look_button
    page.look_result = look_result
    return page


def build_privacy_screen(texts):
    """The privacy activity screen (S20): every connection the app made."""
    _require()
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=24,
                   margin_bottom=24, margin_start=24, margin_end=24)
    title = Gtk.Label(label=texts["title"], xalign=0)
    title.add_css_class("title-2")
    page.append(title)
    if texts["rows"]:
        for row in texts["rows"]:
            page.append(Gtk.Label(label=row, xalign=0, wrap=True))
    else:
        page.append(Gtk.Label(label=texts["empty"], xalign=0, wrap=True))
    page.append(Gtk.Label(label=texts["never_sends"], xalign=0, wrap=True))
    clear = Gtk.Button(label=texts["clear_list"])
    clear.set_sensitive(False)  # there is no connection history to clear
    page.append(clear)
    note = Gtk.Label(label=texts["clear_note"], xalign=0, wrap=True)
    note.add_css_class("dim-label")
    page.append(note)
    _collect(page, texts)
    page.clear_button = clear
    return page


def build_open_folder_screen(report_texts=None, on_open=None, on_browse=None):
    """The open-a-project-folder screen (S26): a folder, then its report."""
    _require()
    texts = {"title": screens.SCREENS["S26"]["title"],
             "folder_label": LABELS["folder_label"],
             "use_project": LABELS["use_project"],
             "browse": LABELS["browse"]}
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=24,
                   margin_bottom=24, margin_start=24, margin_end=24)
    title = Gtk.Label(label=texts["title"], xalign=0)
    title.add_css_class("title-2")
    page.append(title)
    label = Gtk.Label(label=texts["folder_label"], xalign=0)
    page.append(label)
    entry = Gtk.Entry()
    entry.set_placeholder_text("/home/you/Projects/my-app")
    page.append(entry)
    browse = Gtk.Button(label=texts["browse"])
    if on_browse is not None:
        browse.connect("clicked", lambda _b: on_browse())
    page.append(browse)
    button = Gtk.Button(label=texts["use_project"])
    if on_open is not None:
        button.connect("clicked", lambda _b: on_open(entry.get_text()))
    page.append(button)
    if report_texts is not None:
        texts = {**texts, **report_texts}
        if report_texts["problems"]:
            for problem in report_texts["problems"]:
                page.append(Gtk.Label(label=problem, xalign=0, wrap=True))
        else:
            for line in (report_texts["language_line"],
                         report_texts["baseline_line"],
                         report_texts["branch_line"],
                         report_texts["commands_line"]):
                page.append(Gtk.Label(label=line, xalign=0, wrap=True))
    _collect(page, texts)
    page.folder_entry = entry
    page.browse_button = browse
    page.use_button = button
    return page


def build_starters_screen(texts, on_use=None):
    """The starters screen (S16): cards under two sections."""
    _require()
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=24,
                   margin_bottom=24, margin_start=24, margin_end=24)
    title = Gtk.Label(label=texts["title"], xalign=0)
    title.add_css_class("title-2")
    page.append(title)
    section = Gtk.Label(label=texts["ready_made"], xalign=0)
    section.add_css_class("heading")
    page.append(section)
    use_buttons = []
    for card in texts["cards"]:
        name = Gtk.Label(label=card["title"], xalign=0, wrap=True)
        name.add_css_class("title-4")
        page.append(name)
        page.append(Gtk.Label(label=card["line"], xalign=0, wrap=True))
        page.append(Gtk.Label(label=card["parts"], xalign=0, wrap=True))
        button = Gtk.Button(label=texts["use_starter"])
        if on_use is not None:
            button.connect("clicked", lambda _b, s=card["id"]: on_use(s))
        page.append(button)
        use_buttons.append(button)
    section = Gtk.Label(label=texts["my_starters"], xalign=0)
    section.add_css_class("heading")
    page.append(section)
    page.append(Gtk.Label(label=texts["my_starters_empty"], xalign=0, wrap=True))
    _collect(page, texts)
    page.use_buttons = use_buttons
    return page


def build_problem_screen(texts, on_try_again=None, on_stop=None,
                         on_choose_model=None, on_open_settings=None):
    """The problem screen (S9): three parts, Details, four actions."""
    _require()
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=24,
                   margin_bottom=24, margin_start=24, margin_end=24)
    title = Gtk.Label(label=texts["title"], xalign=0)
    title.add_css_class("title-2")
    page.append(title)
    what = Gtk.Label(label=texts["what_happened"], xalign=0, wrap=True)
    what.add_css_class("title-4")
    page.append(what)
    page.append(Gtk.Label(label=texts["why"], xalign=0, wrap=True))
    page.append(Gtk.Label(label=texts["what_to_do"], xalign=0, wrap=True))
    if texts["code"]:
        details = Gtk.Label(label=f"{texts['details_label']}: {texts['code']}",
                            xalign=0, wrap=True)
        details.add_css_class("dim-label")
        page.append(details)
    if on_try_again is None:
        page.append(Gtk.Label(label=texts["note"], xalign=0, wrap=True))
    actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    try_button = Gtk.Button(label=texts["try_again"])
    try_button.set_sensitive(on_try_again is not None)
    if on_try_again is not None:
        try_button.connect("clicked", lambda _b: on_try_again())
    actions.append(try_button)
    model_button = Gtk.Button(label=texts["choose_model"])
    if on_choose_model is not None:
        model_button.connect("clicked", lambda _b: on_choose_model())
    actions.append(model_button)
    settings_button = Gtk.Button(label=texts["open_settings"])
    if on_open_settings is not None:
        settings_button.connect("clicked", lambda _b: on_open_settings())
    actions.append(settings_button)
    stop_button = Gtk.Button(label=texts["stop_building"])
    stop_button.set_sensitive(on_stop is not None)
    if on_stop is not None:
        stop_button.connect("clicked", lambda _b: on_stop())
    actions.append(stop_button)
    page.append(actions)
    _collect(page, texts)
    page.try_button = try_button
    page.stop_button = stop_button
    page.model_button = model_button
    page.settings_button = settings_button
    return page


def build_help_screen(texts, on_pick=None, on_search=None):
    """The help screen (S21): topic list and search on the left, body right."""
    _require()
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=24,
                   margin_bottom=24, margin_start=24, margin_end=24)
    title = Gtk.Label(label=texts["title"], xalign=0)
    title.add_css_class("title-2")
    page.append(title)
    search_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    search_entry = Gtk.Entry()
    search_entry.set_placeholder_text(texts["search_hint"])
    if texts["query"]:
        search_entry.set_text(texts["query"])
    search_row.append(search_entry)
    search_button = Gtk.Button(label=texts["search"])
    if on_search is not None:
        search_button.connect(
            "clicked", lambda _b: on_search(search_entry.get_text()))
    search_row.append(search_button)
    page.append(search_row)
    body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    if texts["chosen_title"]:
        name = Gtk.Label(label=texts["chosen_title"], xalign=0, wrap=True)
        name.add_css_class("title-4")
        body.append(name)
        for paragraph in texts["chosen_body"]:
            body.append(Gtk.Label(label=paragraph, xalign=0, wrap=True))
        if texts["chosen_codes"]:
            codes = Gtk.Label(
                label=f"{texts['body_heading']} codes: "
                      f"{', '.join(texts['chosen_codes'])}",
                xalign=0, wrap=True)
            codes.add_css_class("dim-label")
            body.append(codes)
    page.append(body)
    topic_buttons = []
    for row, topic_id in zip(texts["rows"], texts["ids"]):
        button = Gtk.Button(label=row)
        button.add_css_class("flat")
        if on_pick is not None:
            button.connect("clicked", lambda _b, t=topic_id: on_pick(t))
        page.append(button)
        topic_buttons.append(button)
    _collect(page, texts)
    page.search_entry = search_entry
    page.search_button = search_button
    page.topic_buttons = topic_buttons
    return page


def build_code_screen(texts, on_pick_file=None):
    """The code screen (S11): the file list and one file with line numbers."""
    _require()
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=24,
                   margin_bottom=24, margin_start=24, margin_end=24)
    title = Gtk.Label(label=texts["title"], xalign=0)
    title.add_css_class("title-2")
    page.append(title)
    if texts["empty"]:
        page.append(Gtk.Label(label=texts["empty"], xalign=0, wrap=True))
        _collect(page, texts)
        return page
    page.append(Gtk.Label(label=texts["headings"][0], xalign=0))
    file_buttons = []
    for relpath in texts["files"]:
        badge = " *You changed this*" if relpath in texts["changed"] else ""
        button = Gtk.Button(label=f"{relpath}{badge}")
        button.add_css_class("flat")
        if on_pick_file is not None:
            button.connect(
                "clicked", lambda _b, f=relpath: on_pick_file(f))
        page.append(button)
        file_buttons.append(button)
    if texts["selected"]:
        page.append(Gtk.Label(label=texts["headings"][1], xalign=0))
        about = texts["about"]
        if about:
            page.append(Gtk.Label(label=LABELS["file_piece_line"].format(
                piece=about["piece"]), xalign=0, wrap=True))
            page.append(Gtk.Label(label=LABELS["file_part_line"].format(
                part=about["part"]), xalign=0, wrap=True))
            if about["checks"]:
                page.append(Gtk.Label(label=LABELS["file_checks_line"].format(
                    checks=", ".join(about["checks"])), xalign=0, wrap=True))
            if about["implements"]:
                page.append(Gtk.Label(label=LABELS["file_contracts_line"].format(
                    contracts=", ".join(about["implements"])), xalign=0, wrap=True))
        if texts["content"]:
            content = Gtk.Label(label=texts["content"], xalign=0)
            page.append(content)
        if texts["note"]:
            page.append(Gtk.Label(label=texts["note"], xalign=0, wrap=True))
        if texts["changed_note"]:
            changed = Gtk.Label(label=texts["changed_note"], xalign=0, wrap=True)
            changed.add_css_class("dim-label")
            page.append(changed)
    _collect(page, texts)
    page.file_buttons = file_buttons
    return page


def build_welcome_back_screen(texts, on_continue=None, on_look=None,
                              on_not_now=None):
    """The welcome-back screen (S22): what was interrupted, what to do."""
    _require()
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=24,
                   margin_bottom=24, margin_start=24, margin_end=24)
    title = Gtk.Label(label=texts["title"], xalign=0)
    title.add_css_class("title-2")
    page.append(title)
    continue_buttons = []
    if texts["rows"]:
        for row in texts["rows"]:
            name = Gtk.Label(label=row["name"], xalign=0, wrap=True)
            name.add_css_class("title-4")
            page.append(name)
            page.append(Gtk.Label(label=row["line"], xalign=0, wrap=True))
            actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            for label, callback in (
                    (texts["continue_label"], on_continue),
                    (texts["look_first"], on_look),
                    (texts["not_now"], on_not_now)):
                button = Gtk.Button(label=label)
                button.set_sensitive(callback is not None)
                if callback is not None:
                    button.connect(
                        "clicked", lambda _b, cb=callback, pid=row["id"]:
                        cb(pid))
                actions.append(button)
                if label == texts["continue_label"]:
                    continue_buttons.append(button)
            page.append(actions)
        if on_continue is None:
            note = Gtk.Label(label=LABELS["continue_no_seam"], xalign=0,
                             wrap=True)
            note.add_css_class("dim-label")
            page.append(note)
    else:
        page.append(Gtk.Label(label=texts["empty"], xalign=0, wrap=True))
    _collect(page, texts)
    page.continue_buttons = continue_buttons
    return page


def build_save_share_screen(texts, on_save=None):
    """The save-and-share screen (S23): the choices and the Save action."""
    _require()
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=24,
                   margin_bottom=24, margin_start=24, margin_end=24)
    title = Gtk.Label(label=texts["title"], xalign=0)
    title.add_css_class("title-2")
    page.append(title)
    heading = Gtk.Label(label=texts["what_save"], xalign=0)
    heading.add_css_class("heading")
    page.append(heading)
    switches = []
    for label in (texts["save_archive"], texts["save_report"],
                  texts["keep_note"]):
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        row.append(Gtk.Label(label=label, xalign=0, wrap=True, hexpand=True))
        switch = Gtk.Switch(active=True)
        row.append(switch)
        page.append(row)
        switches.append(switch)
    heading = Gtk.Label(label=texts["report_format"], xalign=0)
    heading.add_css_class("heading")
    page.append(heading)
    for fmt in texts["formats"]:
        page.append(Gtk.Label(label=fmt, xalign=0))
    if texts["size"]:
        size = Gtk.Label(label=texts["size"], xalign=0)
        size.add_css_class("dim-label")
        page.append(size)
    save_button = Gtk.Button(label=texts["save_button"])
    save_button.set_sensitive(on_save is not None)
    if on_save is not None:
        save_button.connect(
            "clicked", lambda _b: on_save(
                archive=switches[0].get_active(),
                report=switches[1].get_active(),
                keep_note=switches[2].get_active()))
    page.append(save_button)
    note = Gtk.Label(label=texts["note"], xalign=0, wrap=True)
    note.add_css_class("dim-label")
    page.append(note)
    _collect(page, texts)
    page.switches = switches
    page.save_button = save_button
    return page


def build_problem_report_screen(texts, on_save=None):
    """The report-a-problem screen (S24): included, not included, saved
    on this computer only."""
    _require()
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=24,
                   margin_bottom=24, margin_start=24, margin_end=24)
    title = Gtk.Label(label=texts["title"], xalign=0)
    title.add_css_class("title-2")
    page.append(title)
    page.append(Gtk.Label(label=texts["explain"], xalign=0, wrap=True))
    heading = Gtk.Label(label=texts["included_heading"], xalign=0)
    heading.add_css_class("heading")
    page.append(heading)
    for item in texts["included"]:
        page.append(Gtk.Label(label=item, xalign=0, wrap=True))
    heading = Gtk.Label(label=texts["not_included"], xalign=0)
    heading.add_css_class("heading")
    page.append(heading)
    page.append(Gtk.Label(label=texts["not_included_items"], xalign=0,
                          wrap=True))
    row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    row.append(Gtk.Label(label=texts["include_helpers"], xalign=0, wrap=True,
                         hexpand=True))
    helpers_switch = Gtk.Switch(active=False)
    row.append(helpers_switch)
    page.append(row)
    warn = Gtk.Label(label=texts["helpers_warn"], xalign=0, wrap=True)
    warn.add_css_class("dim-label")
    page.append(warn)
    save_button = Gtk.Button(label=texts["save_the_file"])
    save_button.set_sensitive(on_save is not None)
    if on_save is not None:
        save_button.connect(
            "clicked", lambda _b: on_save(
                helpers=helpers_switch.get_active()))
    page.append(save_button)
    note = Gtk.Label(label=texts["note"], xalign=0, wrap=True)
    note.add_css_class("dim-label")
    page.append(note)
    _collect(page, texts)
    page.helpers_switch = helpers_switch
    page.save_button = save_button
    return page


def build_about_screen(texts):
    """The about screen (S25): the name, the note, the licences."""
    _require()
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=24,
                   margin_bottom=24, margin_start=24, margin_end=24)
    title = Gtk.Label(label=texts["title"], xalign=0)
    title.add_css_class("title-2")
    page.append(title)
    name = Gtk.Label(label=texts["name"], xalign=0, wrap=True)
    name.add_css_class("title-4")
    page.append(name)
    version = Gtk.Label(label=texts["version"], xalign=0)
    version.add_css_class("dim-label")
    page.append(version)
    page.append(Gtk.Label(label=texts["ai_note"], xalign=0, wrap=True))
    intended = Gtk.Label(label=texts["intended_use"], xalign=0, wrap=True)
    intended.add_css_class("dim-label")
    page.append(intended)
    heading = Gtk.Label(label=texts["licences_heading"], xalign=0)
    heading.add_css_class("heading")
    page.append(heading)
    for line in texts["licences"]:
        page.append(Gtk.Label(label=line, xalign=0, wrap=True))
    support = Gtk.Label(label=texts["support"], xalign=0, wrap=True)
    support.add_css_class("dim-label")
    page.append(support)
    _collect(page, texts)
    return page


def build_first_run_screen(texts, on_continue=None, on_start=None):
    """The first-run guide (S1): welcome, check, choices, ready."""
    _require()
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=24,
                   margin_bottom=24, margin_start=24, margin_end=24)
    step = Gtk.Label(label=texts["step_line"], xalign=0)
    step.add_css_class("dim-label")
    page.append(step)
    title = Gtk.Label(label=texts["title"], xalign=0, wrap=True)
    title.add_css_class("title-2")
    page.append(title)
    page.append(Gtk.Label(label=texts["intro"], xalign=0, wrap=True))
    buttons = []
    if texts["rows"] and texts["step"] >= 2:
        heading = Gtk.Label(label=texts["checking"], xalign=0)
        heading.add_css_class("heading")
        page.append(heading)
        for name, value in texts["rows"]:
            page.append(Gtk.Label(label=f"{name}: {value}", xalign=0, wrap=True))
        page.append(Gtk.Label(label=texts["verdict"], xalign=0, wrap=True))
        if texts["step"] == 2:
            page.append(Gtk.Button(label=texts["continue_setup"]))
            buttons.append(page.get_last_child())
    if texts["step"] == 1:
        page.append(Gtk.Button(label=texts["get_started"]))
        buttons.append(page.get_last_child())
    elif texts["step"] == 3:
        for label_text in (texts["path_title"], texts["path_setup"],
                           texts["path_existing"], texts["path_file"],
                           texts["path_note"]):
            page.append(Gtk.Label(label=label_text, xalign=0, wrap=True))
        page.append(Gtk.Button(label=texts["continue_setup"]))
        buttons.append(page.get_last_child())
    elif texts["step"] == 4:
        page.append(Gtk.Label(label=texts["quality_title"], xalign=0, wrap=True))
        page.append(Gtk.Button(label=texts["continue_setup"]))
        buttons.append(page.get_last_child())
    elif texts["step"] == 5:
        page.append(Gtk.Label(label=texts["download_title"], xalign=0, wrap=True))
        page.append(Gtk.Label(label=texts["download_note"], xalign=0, wrap=True))
        page.append(Gtk.Button(label=texts["continue_setup"]))
        buttons.append(page.get_last_child())
    elif texts["step"] == 6:
        heading = Gtk.Label(label=texts["tiny_title"], xalign=0)
        heading.add_css_class("heading")
        page.append(heading)
        page.append(Gtk.Label(label=texts["tiny_waiting"], xalign=0, wrap=True))
        if texts["tiny_outcome"]:
            page.append(Gtk.Label(label=texts["tiny_outcome"], xalign=0, wrap=True))
        ready = Gtk.Label(label=texts["ready"], xalign=0, wrap=True)
        ready.add_css_class("heading")
        page.append(ready)
        page.append(Gtk.Label(label=texts["can"], xalign=0, wrap=True))
        page.append(Gtk.Label(label=texts["cannot"], xalign=0, wrap=True))
        page.append(Gtk.Button(label=texts["start"]))
        start_button = page.get_last_child()
        if on_start is not None:
            start_button.connect("clicked", lambda _b: on_start())
        buttons.append(start_button)
    for button in buttons:
        if on_continue is not None and button.get_label() != texts["start"]:
            button.connect("clicked", lambda _b: on_continue())
    _collect(page, texts)
    page.buttons = buttons
    return page


def build_contract_screen(texts):
    """The contract screen (S6): the promise, its shape, its stub."""
    _require()
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=24,
                   margin_bottom=24, margin_start=24, margin_end=24)
    title = Gtk.Label(label=texts["title"], xalign=0)
    title.add_css_class("title-2")
    page.append(title)
    if texts.get("unknown"):
        page.append(Gtk.Label(label=texts["unknown"], xalign=0, wrap=True))
        _collect(page, texts)
        return page
    name = Gtk.Label(label=texts["name"], xalign=0, wrap=True)
    name.add_css_class("title-4")
    page.append(name)
    page.append(Gtk.Label(label=texts["plain"], xalign=0, wrap=True))
    for key in ("inputs", "outputs", "errors", "example", "offered_by",
                "used_by"):
        page.append(Gtk.Label(label=texts[key], xalign=0, wrap=True))
    heading = Gtk.Label(label=texts["as_code_heading"], xalign=0)
    heading.add_css_class("heading")
    page.append(heading)
    code = Gtk.Label(label=texts["as_code"], xalign=0)
    page.append(code)
    note = Gtk.Label(label=texts["edit_note"], xalign=0, wrap=True)
    note.add_css_class("dim-label")
    page.append(note)
    _collect(page, texts)
    page.code_label = code
    return page


def build_placeholder_screen():
    """The honest placeholder for screens whose widgets aren't built yet."""
    _require()
    texts = placeholder_texts()
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=24,
                   margin_bottom=24, margin_start=24, margin_end=24)
    title = Gtk.Label(label=texts["title"], xalign=0)
    title.add_css_class("title-2")
    page.append(title)
    page.append(Gtk.Label(label=texts["body"], xalign=0, wrap=True))
    _collect(page, texts)
    return page
