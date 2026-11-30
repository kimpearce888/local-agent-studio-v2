"""The screen views: data-driven text builders plus the GTK assembly.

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
    "placeholder_title": "This screen isn't built yet.",
    "placeholder_body": "The data behind it is tested; the widgets are on the way.",
    "home_title": "What do you want to do?",
    "job_hint": "Choose the kind of work, then describe it in your own words.",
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
    """The whole review screen as strings, in display order."""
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
        "problems": list(review.problems),
        "start_button": LABELS["start"],
        "start_enabled": review.can_start(),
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
    return {
        "title": LABELS["build_title"],
        "progress": LABELS["build_progress"].format(
            progress=state.progress(len(pieces))
        ),
        "rows": rows,
        "needs_you": needs_you,
        "pause": LABELS["pause"],
        "stop": LABELS["stop"],
        "building": state.project_state == "building",
    }


def results_screen_texts(report) -> dict:
    """The results screen (S10): the chip, the criteria, how to run it."""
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
    _collect(page, {"title": texts["title"], "note": texts["note"],
                    "empty": texts["empty"], "rows": rendered})
    page.download_buttons = buttons
    return page


def build_review_screen(review, on_start=None):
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
    open_button = Gtk.Button(label=texts["open_folder"])
    if on_open_folder is not None:
        open_button.connect("clicked", lambda _b: on_open_folder())
    page.append(open_button)
    _collect(page, texts)
    page.open_button = open_button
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
