"""The system problems a build can hit (ENG-11, spec section 9, S9).

Each function returns a message with the three-part formula (words.message):
what happened, why in one line, and what to do now. The code goes under
Details and is explained on the Help screen.
"""

from __future__ import annotations

from .words import message


def engine_stopped() -> dict:
    return message(
        "The AI engine stopped. The computer may have run out of memory.",
        "The engine ended without finishing its work.",
        "Choose a smaller AI model, or close other apps, then press "
        "Try again.",
        code="ENGINE-STOPPED",
    )


def model_too_big() -> dict:
    return message(
        "The AI model is too big for the memory available right now.",
        "The model needs more memory than this computer can free up.",
        "Close other apps, or choose a smaller AI model under AI models.",
        code="MODEL-TOO-BIG",
    )


def model_missing(name: str) -> dict:
    return message(
        f"The AI model {name} isn't available.",
        "The model file can't be found where the app keeps models.",
        "Choose another one under AI models.",
        code="MODEL-MISSING",
    )


def piece_too_big(n) -> dict:
    return message(
        f"Piece {n} is too big to build with this AI model.",
        "The piece needs more reading than the model can hold.",
        "Split it, or choose an AI model that can read more.",
        code="PIECE-TOO-BIG",
    )


def helper_stuck(minutes) -> dict:
    return message(
        f"The helper stopped answering for {minutes} minutes.",
        "A step inside the build didn't come back in time.",
        "Press Try again, or choose another AI model.",
        code="HELPER-STUCK",
    )


def piece_failing(n) -> dict:
    return message(
        f"Piece {n} isn't working yet. It failed its checks after several "
        "tries.",
        "The built code didn't pass the piece's checks.",
        "Choose a simpler version, look at it yourself, or skip it.",
        code="PIECE-FAILING",
    )


def tool_missing(tool: str) -> dict:
    return message(
        f"This project needs {tool}, which isn't installed.",
        "A program the checks rely on is missing on this computer.",
        "Press Install it for me, or continue without checking.",
        code="TOOL-MISSING",
    )


def disk_full() -> dict:
    return message(
        "Your disk is full.",
        "There isn't room to write what the build produced.",
        "Free some space, then press Continue.",
        code="DISK-FULL",
    )


def run_failed() -> dict:
    return message(
        "The software didn't start.",
        "Running what was built ended with an error.",
        "See the output below, or ask for a change to fix it.",
        code="RUN-FAILED",
    )


def time_limit(n, minutes) -> dict:
    return message(
        f"Piece {n} reached its time limit of {minutes} minutes.",
        "The piece took longer than the limit you set.",
        f"Give it more minutes, or stop the build.",
        code="TIME-LIMIT",
    )


def app_unreachable(app: str) -> dict:
    return message(
        f"Can't reach {app}. It may not be running.",
        "The app on this computer didn't answer.",
        f"Open {app} and start it, then press Check again.",
        code="APP-UNREACHABLE",
    )
