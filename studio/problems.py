"""The problem catalogue: CHG-5's plain tool-missing report and
SAF-9's outside-the-plan refusals become the messages here.
The system problems a build can hit (ENG-11, spec section 9, S9).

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
        TOOL_MISSING_TMPL.format(tool=tool),
        "A program the checks rely on is missing on this computer.",
        "Press Install it for me, or continue without checking.",
        code="TOOL-MISSING",
    )


TOOL_MISSING_TMPL = "This project needs {tool}, which isn't installed."


def command_refused() -> dict:
    return message(
        "A helper asked to run something that isn't allowed, so it was "
        "stopped.",
        "The command isn't in the stack's allowed commands.",
        "No action is needed. Advanced settings can allow more commands.",
        code="COMMAND-REFUSED",
    )


def secret_found() -> dict:
    return message(
        "A key or password was found in the code and kept out of the "
        "restore point.",
        "The secret scan keeps such values out of the project's history.",
        "Check the file named in Details.",
        code="SECRET-FOUND",
    )


def address_in_use(address: str) -> dict:
    return message(
        ADDRESS_IN_USE_TMPL.format(address=address),
        "Another program on this computer already uses that address.",
        "Stop the other program, or press Run again to use a new address.",
        code="ADDRESS-IN-USE",
    )


ADDRESS_IN_USE_TMPL = "The address {address} is already in use."


def keyring_missing() -> dict:
    return message(
        "Your system has no password manager set up, so the key will be "
        "forgotten when you close the app.",
        "The system's password manager is where the app keeps keys.",
        "Set up a password manager, or enter the key again next time.",
        code="NO-KEYRING",
    )


def blueprint_unreadable() -> dict:
    return message(
        "I couldn't finish the blueprint.",
        "The request didn't lead to a blueprint this app can build from.",
        "Look at what I have so far and fix the items marked with a "
        "problem.",
        code="BLUEPRINT-UNREADABLE",
    )


def download_space_needed(size: str) -> dict:
    return message(
        DOWNLOAD_SPACE_NEEDED_TMPL.format(size=size),
        "The download needs room the disk doesn't have.",
        "Free some space, then start the download again.",
        code="DOWNLOAD-SPACE",
    )


DOWNLOAD_SPACE_NEEDED_TMPL = (
    "You need about {size} of free space. Free some space and try again."
)


def download_stalled() -> dict:
    return message(
        "The download stopped. Check your internet connection, then press "
        "Resume.",
        "The connection broke and the retries ran out.",
        "Press Resume when the connection is back.",
        code="DOWNLOAD-STALLED",
    )


def download_space_during(size: str) -> dict:
    return message(
        "There isn't enough free space for this download.",
        "The disk lost room while the download was running.",
        DOWNLOAD_SPACE_DURING_ACTION_TMPL.format(size=size),
        code="DOWNLOAD-SPACE-MID",
    )


DOWNLOAD_SPACE_DURING_ACTION_TMPL = (
    "Free about {size} and try again, or choose a smaller AI model."
)


def download_failed_check() -> dict:
    return message(
        "The downloaded file didn't pass its check, so it was deleted.",
        "The file's checksum didn't match the catalog's.",
        "Press Download again.",
        code="DOWNLOAD-CHECK",
    )


def no_internet() -> dict:
    return message(
        "There's no internet connection.",
        "The app couldn't reach the network.",
        "Connect and try again, or use a model file you already have.",
        code="NO-INTERNET",
    )


def import_unlisted() -> dict:
    return message(
        "This file isn't in the app's list, so it hasn't been tested. It "
        "may work poorly.",
        "Only files the catalog lists have passed this app's build tests.",
        "Use it anyway, or pick a listed model.",
        code="IMPORT-UNLISTED",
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
