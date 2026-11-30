"""The ready-made starters (BPR-13, spec 6.4, S16).

A starter is a shortcut for a common request: a title, one line, the
questions its short form asks, and the typical parts of its blueprint.
Every form ends with the never-do question, whose answer goes into
``What it won't do`` on the request screen (S2).
"""

from __future__ import annotations

from dataclasses import dataclass, field

# spec 6.4 - every form ends with this question
NEVER_DO_QUESTION = "Anything it must never do?"


@dataclass
class Starter:
    id: str
    title: str
    line: str  # one line under the title on the card
    job: str  # the job type it starts (screens.JOB_TYPES)
    questions: list = field(default_factory=list)
    typical_parts: str = ""

    def request_text(self) -> str:
        """The request screen pre-fill: the one line and the parts."""
        text = self.line
        if self.typical_parts:
            text += f" Typical parts: {self.typical_parts}."
        return text


READY_MADE: list = [
    Starter(
        "personal-website", "Personal website",
        "A small site about you or your work.",
        "Build something new",
        ["Your name", "What to show on it", "The style"],
        "Pages, styles, contact form",
    ),
    Starter(
        "todo-tracker", "To-do or habit tracker",
        "Keep a list of things to do or habits to keep.",
        "Build something new",
        ["What to track", "Daily or weekly"],
        "Data, logic, screens",
    ),
    Starter(
        "budget-tracker", "Budget tracker",
        "Watch where money goes each month.",
        "Build something new",
        ["Categories", "The currency", "The monthly view"],
        "Data, calculations, screens, import from a spreadsheet file",
    ),
    Starter(
        "notes-app", "Notes app",
        "Write, find and organise notes.",
        "Build something new",
        ["Folders or tags", "How search should work"],
        "Storage, search, editor screen",
    ),
    Starter(
        "small-game", "Small game",
        "A little game to play in a window.",
        "Build something new",
        ["Which game", "How hard it should be"],
        "Game loop, rules, drawing, scores",
    ),
    Starter(
        "calculator", "Calculator or converter",
        "Turn one kind of number or unit into another.",
        "Build something new",
        ["Which calculations or units"],
        "Logic, screen",
    ),
    Starter(
        "file-organiser", "File-organising script",
        "Tidy a folder by rules you set.",
        "Build a script",
        ["Which folder", "Which rules to follow"],
        "Scanner, rules, mover with a practice mode",
    ),
    Starter(
        "data-dashboard", "Data dashboard from a spreadsheet file",
        "Charts and numbers from your own spreadsheet.",
        "Analyse my data",
        ["Which file", "Which charts"],
        "Reader, calculations, charts, page",
    ),
    Starter(
        "inventory", "Inventory manager",
        "Track items and warn before stock runs out.",
        "Build something new",
        ["The items", "Low-stock alerts"],
        "Data, logic, screens, report",
    ),
    Starter(
        "invoice-maker", "Invoice maker",
        "Printable invoices from items and rates.",
        "Build something new",
        ["Business details", "Items and prices", "Tax"],
        "Data, calculations, printable output",
    ),
]


def ready_made() -> list:
    """The ten ready-made starters, in the spec's order."""
    return list(READY_MADE)


def find(starter_id: str) -> Starter | None:
    for starter in READY_MADE:
        if starter.id == starter_id:
            return starter
    return None


def form_questions(starter: Starter) -> list:
    """The short form: the starter's questions, then the never-do one."""
    return list(starter.questions) + [NEVER_DO_QUESTION]
