"""Errors every adapter maps to one plain message (spec 8.1, section 9).

Each code maps to exactly one message in the catalogue; the adapter raises,
the UI renders. Error strings never contain credentials.
"""

from __future__ import annotations

CODES = (
    "AUTH",
    "UNREACHABLE",
    "TIMEOUT",
    "MODEL_MISSING",
    "TOO_LONG",
    "BUSY",
    "SERVER_ERROR",
    "BAD_REQUEST",
)

# spec 9: each code maps to one message (title, why, action)
MESSAGES = {
    "AUTH": (
        "{app} didn't accept the key.",
        "The access key was refused.",
        "Create a new key in {app} and enter it again.",
    ),
    "UNREACHABLE": (
        "Can't reach {app}. It may not be running.",
        "Nothing answered at its address.",
        "Open {app}, start its local server, then press Check again.",
    ),
    "TIMEOUT": (
        "The AI stopped answering.",
        "It took too long to reply.",
        "Press Try again, or choose another AI model.",
    ),
    "MODEL_MISSING": (
        "The AI model {name} isn't available.",
        "It isn't loaded or doesn't exist on that app.",
        "Choose another one under AI models.",
    ),
    "TOO_LONG": (
        "The request didn't fit in the working space.",
        "The piece was too large for this model.",
        "The app will split the piece and try again.",
    ),
    "BUSY": (
        "The AI is busy with another request.",
        "One helper works at a time, and another one is running.",
        "It will continue automatically.",
    ),
    "SERVER_ERROR": (
        "The AI app reported a problem.",
        "Its own service returned an error.",
        "Press Try again. If it repeats, restart that app.",
    ),
    "BAD_REQUEST": (
        "The request wasn't understood by the AI app.",
        "Something in the request doesn't match what it expects.",
        "This is an app problem; report it from Settings.",
    ),
}


class ProviderError(Exception):
    """An adapter-level failure with a stable code, never carrying secrets."""

    def __init__(self, code: str, detail: str = ""):
        if code not in CODES:
            raise ValueError(f"unknown provider error code: {code}")
        self.code = code
        self.detail = detail  # must never embed a key
        super().__init__(f"{code}: {detail}")

    def message(self, app: str = "the AI app", name: str = "") -> dict:
        from ..words import message

        title, why, action = MESSAGES[self.code]
        return message(
            title.format(app=app, name=name or "the model"),
            why,
            action.format(app=app, name=name or "the model"),
            code=self.code,
        )
