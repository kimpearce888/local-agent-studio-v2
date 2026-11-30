#!/usr/bin/env python3
"""The spec audit: every quoted element in the spec's S-sections must have
a home in the UI layer (a label, a formatted line, or a smoke assertion).

The match is fuzzy on purpose: spec rows show examples with real values
('Medium . 11 pieces'), while the app renders those as formatted lines.
An element passes if its distinctive words appear in the UI corpus.
Misses are printed for judgement - some are data-schema names that belong
to the store, not a screen.
"""

import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "docs" / "spec-v3.0.md"
UI_FILES = sorted((ROOT / "studio").rglob("*.py")) + [
    ROOT / "scripts" / "window_smoke.py",
]

STOP = {"the", "a", "an", "of", "to", "and", "or", "in", "on", "it", "is",
        "for", "this", "that", "with", "your", "you", "i", "my", "we",
        "be", "are", "was", "can", "will", "may", "not", "so", "if",
        "at", "from", "by", "as", "then", "when", "its", "has", "have"}


def corpus_strings() -> list:
    """Every string literal in the UI layer and the smoke."""
    strings = []
    for path in UI_FILES:
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                strings.append(node.value)
    return strings


def norm(text: str) -> str:
    text = re.sub(r"[{}\[\]·…]", " ", text.lower())
    return set(re.findall(r"[a-z0-9%+]+", text))


def keywords(quoted: str) -> set:
    """The words that must appear; long enough to be distinctive."""
    words = {w for w in norm(quoted) if w not in STOP and len(w) > 2}
    return words


def matches(quoted: str, corpus: list) -> bool:
    need = keywords(quoted)
    if not need:
        return True
    corpus_sets = [norm(s) for s in corpus]
    # an element matches if one corpus string covers most of its keywords
    best = 0
    for cs in corpus_sets:
        best = max(best, len(need & cs))
    return best >= max(1, int(len(need) * 0.75))


def main() -> int:
    spec = SPEC.read_text()
    sections = re.split(r"^### (S\d+) ", spec, flags=re.M)
    corpus = corpus_strings()
    missing_total = 0
    for i in range(1, len(sections) - 1, 2):
        sid, body = sections[i], sections[i + 1]
        quoted = re.findall(r"`([^`]+)`", body)
        misses = [q for q in quoted if not matches(q, corpus)]
        if misses:
            missing_total += len(misses)
            print(f"{sid}: {len(misses)} of {len(quoted)} missing")
            for m in misses:
                print(f"   - {m}")
    print(f"\nmissing total: {missing_total}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
