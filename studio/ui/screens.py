"""Screen inventory and wording as data (spec 5, S1-S26).

Every default-screen string lives here so the writing rules (spec 3, PRD
16) can be enforced by the words scan - none of the banned words may
appear, buttons are verbs, and each problem message follows the three-part
formula. The GTK layer renders these definitions.
"""

from __future__ import annotations

# Approved labels (spec 3.1).
MAIN_BUTTONS = (
    "Make a blueprint",
    "Start building",
    "Pause",
    "Stop",
    "Continue",
    "Allow",
    "Change",
    "Skip this piece",
    "Try again",
    "Run",
    "Ask for a change",
    "Go back to this",
    "Rebuild from here",
    "Open the folder",
    "Save results",
)

NAVIGATION = {
    "home": {"title": "Home"},
    "projects": {"title": "Projects"},
    "starters": {"title": "Starters"},
    "models": {"title": "AI models"},
}

JOB_TYPES = (
    "Build something new",
    "Change a project",
    "Fix a problem",
    "Improve a project",
    "Understand code",
)

PIECE_STATUS_WORDS = {
    "waiting": "Waiting",
    "checks_written": "Checks written",
    "building": "Building",
    "checking": "Checking",
    "repairing": "Repairing",
    "accepted": "Accepted",
    "split": "Split",
    "needs_you": "Needs you",
    "out_of_date": "Out of date",
    "changed_by_you": "Changed by you",
    "stopped": "Stopped",
}

PROJECT_STATUS_WORDS = {
    "up_next": "Up next",
    "building": "Building",
    "paused": "Paused",
    "done": "Built",
    "done_with_things_to_check": "Built, with things to check",
    "failed": "Not finished",
    "stopped": "Stopped",
    "blocked": "Needs your help",
}

# The projects screen's filters (spec 4, S15).
PROJECT_FILTERS = ("All", "Needs attention", "Built")

# The screen inventory (spec 4 table): id -> title and the one main action.
SCREENS = {
    "S1": {
        "title": "Welcome",
        "steps": [
            "Checking your computer",
            "Choose how to power it",
            "Getting the AI model",
            "Try it",
            "Ready",
        ],
        "main_action": "Get started",
    },
    "S2": {
        "title": "What would you like to build?",
        "main_action": "Make a blueprint",
        "placeholder": (
            "For example: An app to track orders for my bakery, with a customer "
            "list and a weekly summary."
        ),
    },
    "S3": {"title": "A few quick questions", "main_action": "Continue"},
    "S4": {"title": "Blueprint", "main_action": "Start building"},
    "S5": {"title": "Part and piece details", "main_action": "Change"},
    "S6": {"title": "Contract", "main_action": "Change"},
    "S7": {"title": "Build", "main_action": "Pause"},
    "S8": {"title": "Needs you", "main_action": "Answer"},
    "S9": {"title": "Problem", "main_action": "Try again"},
    "S10": {"title": "Results", "main_action": "Run"},
    "S11": {"title": "Code", "main_action": "Run"},
    "S12": {"title": "Run", "main_action": "Run"},
    "S13": {"title": "History", "main_action": "Go back to this"},
    "S14": {"title": "What would you like to change?", "main_action": "Make a change plan"},
    "S15": {"title": "Projects", "main_action": "Open the folder"},
    "S16": {"title": "Starters", "main_action": "Use this starter"},
    "S17": {"title": "AI models", "main_action": "Change"},
    "S18": {"title": "Connect another app", "main_action": "Use this app"},
    "S19": {"title": "Settings", "main_action": "Change"},
    "S20": {"title": "Privacy activity", "main_action": "Clear this list"},
    "S21": {"title": "Help", "main_action": "Search"},
    "S22": {"title": "Welcome back", "main_action": "Continue"},
    "S23": {"title": "Save and share", "main_action": "Save results"},
    "S24": {"title": "Report a problem", "main_action": "Save the file"},
    "S25": {
        "title": "About",
        "notice": "Parts of this software were written with AI assistance.",
    },
    "S26": {"title": "Open a project folder", "main_action": "Use this project"},
}

# Needs you forms (spec S8): title and buttons.
NEEDS_YOU_FORMS = {
    "question": ("A quick question", ["Answer", "Decide for me"]),
    "library": ("Add a library?", ["Allow", "Use something else", "Skip"]),
    "stuck": ("This piece isn't working yet", ["Try a simpler version", "Let me look at it", "Skip this piece", "Stop building"]),
    "plan_change": ("The plan needs a change", ["Apply", "Keep the plan"]),
    "limited_protection": ("Limited protection", ["Continue", "Cancel"]),
    "review": ("This milestone is built", ["Continue", "Ask for a change", "Stop"]),
}

# Messages (spec 9) with the three-part formula, as data.
MESSAGES = {
    "engine_stopped": (
        "The AI engine stopped.",
        "The computer may have run out of memory.",
        "Choose a smaller AI model, or close other apps, then press Try again.",
    ),
    "checks_changed": (
        "A helper tried to change the checks.",
        "The change was refused, as it must be.",
        "No action is needed. The piece will be built again.",
    ),
    "fewer_checks": (
        "Not every check ran, so this piece isn't counted as passing.",
        "The results could not be trusted, so they are not used.",
        "The app will try again.",
    ),
    "download_stopped": (
        "The download stopped.",
        "The internet connection may have dropped.",
        "Check your connection, then press Continue. It continues where it left off.",
    ),
    "project_interrupted": (
        "Your project was interrupted.",
        "The app or the computer stopped during the build.",
        "Press Continue to carry on from there.",
    ),
}


def sidebar_status(project_name: str, piece_no: int, total: int) -> str:
    """The sidebar status row while a project builds (spec 4)."""
    return f"{project_name} · Piece {piece_no} of {total} · Show"


def progress_line(piece_no: int, total: int, title: str) -> str:
    return f"Piece {piece_no} of {total}: {title}"


def size_word(piece_tokens: int, budget_tokens: int) -> str:
    """The size meter in plain words (spec S5)."""
    if budget_tokens <= 0:
        return "Fits comfortably"
    share = piece_tokens / budget_tokens
    if share > 0.85:
        return "Too big. I'll split it into 2 smaller pieces when building."
    if share >= 0.60:
        return "Almost full"
    return "Fits comfortably"
