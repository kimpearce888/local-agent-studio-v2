"""The app's writing rules, enforced by code (PRD 16, spec 3, AC-33).

Words that never appear on default screens may appear only under Advanced
and Details. Every default user-facing string in ``studio.ui.SCREENS`` goes
through ``scan_for_banned_words``; the check runs in the test suite and in
CI so jargon cannot creep back.
"""

from __future__ import annotations

import re

# spec 3.2 - never on default screens
BANNED_WORDS = (
    "token",
    "context window",
    "prompt",
    "server",
    "api",
    "json",
    "endpoint",
    "quantization",
    "gguf",
    "vram",
    "inference",
    "temperature",
    "sandbox",
    "agent",
    "session",
    "repository",
    "commit",
    "branch",
    "lint",
    "merge",
)

# Words that are fine inside the banned ones (substring traps).
_ALLOWED_SUBSTRINGS = (
    # The product's own name and its data folder are not jargon; matches
    # inside them are removed before the scan, not skipped word-by-word.
    "local-agent-studio",
)


def _word_pattern(word: str) -> re.Pattern:
    escaped = re.escape(word)
    if " " in word:
        return re.compile(escaped, re.IGNORECASE)
    return re.compile(rf"\b{escaped}\b", re.IGNORECASE)


def scan_for_banned_words(text: str) -> list[str]:
    """Return the banned words that appear in ``text`` as standalone words."""
    found = []
    lowered = text.lower()
    for trap in _ALLOWED_SUBSTRINGS:
        lowered = lowered.replace(trap, " ")
    for word in BANNED_WORDS:
        if word in _ALLOWED_SUBSTRINGS:
            continue
        if _word_pattern(word).search(lowered):
            found.append(word)
    return found


def is_clean(text: str) -> bool:
    return not scan_for_banned_words(text)


def message(what_happened: str, why: str, what_to_do: str, code: str = "") -> dict:
    """Build a message with the three-part formula (spec 3.3).

    Every problem message answers: what happened, why in one line, and what
    to do now. Codes appear only under Details.
    """
    return {
        "title": what_happened,
        "why": why,
        "action": what_to_do,
        "details": {"code": code} if code else {},
    }


def format_message(msg: dict, show_details: bool = False) -> str:
    text = f"{msg['title']} {msg['why']} {msg['action']}"
    if show_details and msg.get("details", {}).get("code"):
        text += f" (code: {msg['details']['code']})"
    return text
