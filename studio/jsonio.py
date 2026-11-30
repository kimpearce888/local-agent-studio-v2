"""Robust JSON reading for helper replies.

Models wrap JSON in code fences or prose; the parser strips fences and
takes the first balanced object. Anything unreadable raises ValueError,
which callers treat as a format failure (BP-01).
"""

from __future__ import annotations

import json


def strip_code_fences(text: str) -> str:
    """Remove ``` / ```json fences (the measured failure mode of fenced models)."""
    stripped = text.strip()
    if not stripped.startswith("`"):
        return stripped
    # Remove a leading fence line and the trailing fence.
    lines = stripped.splitlines()
    if lines and lines[0].startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].strip().startswith("```"):
        lines = lines[:-1]
    return "\n".join(lines).strip()


def parse_json_loose(text: str):
    """Parse the first balanced JSON object/array found in ``text``."""
    cleaned = strip_code_fences(text)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass
    start = cleaned.find("{")
    while start != -1:
        candidate = _balanced(cleaned, start, "{", "}")
        if candidate is not None:
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                pass
        start = cleaned.find("{", start + 1)
    start = cleaned.find("[")
    while start != -1:
        candidate = _balanced(cleaned, start, "[", "]")
        if candidate is not None:
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                pass
        start = cleaned.find("[", start + 1)
    raise ValueError("the reply did not contain readable JSON")


def _balanced(text: str, start: int, open_ch: str, close_ch: str):
    depth = 0
    in_string = False
    escaped = False
    for i in range(start, len(text)):
        ch = text[i]
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
            if depth == 0:
                return text[start : i + 1]
    return None
