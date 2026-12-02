"""The dependency gate (spec 6.20, SAF-4, D-01..D-09; COM-5 partial -
the licence-care questions live here, the scan/NOTICE report is pending).

Any library a helper asks to add goes through these steps, in order:
D-01 normalise the name; D-02 approved list; D-03 registry lookup;
D-04 misspelling guard (edit distance 2 from a popular name);
D-05 young or little-used packages ask the person;
D-06 licence care; D-07 pin version and hashes; D-08 the app downloads;
D-09 the sandbox installs from the local cache with no network.

The registry is an interface: tests inject a fake; production uses the
official registry for the language. A seeded set of invented and
misspelled names is blocked or asked about, every time.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Optional


class Decision(Enum):
    ALLOW = "allow"
    ASK = "ask"  # a Needs you in plain words
    BLOCK = "block"
    BLOCK_MISSPELLING = "block_misspelling"


@dataclass
class RegistryFacts:
    exists: bool = False
    first_published: Optional[str] = None  # ISO date
    weekly_downloads: int = 0
    maintainers: int = 0
    source_url: str = ""
    licence: str = "unknown"
    version: str = ""
    hashes: dict = field(default_factory=dict)  # filename -> sha256


@dataclass
class GateDecision:
    name: str
    decision: Decision
    reason: str = ""
    suggestion: str = ""  # the correct name for misspellings
    facts: Optional[RegistryFacts] = None

    def plain_text(self) -> str:
        if self.decision == Decision.ALLOW:
            return f"The library {self.name} is on the approved list."
        if self.decision == Decision.BLOCK_MISSPELLING:
            return MISSPELLING_TMPL.format(name=self.name,
                                           suggestion=self.suggestion)
        if self.decision == Decision.BLOCK:
            return f"The library {self.name} could not be verified, so it was not added."
        return (
            f"The app wants to add {self.name}, {self.reason}. "
            "Allow it, use something else, or skip it."
        )


# Whole-literal templates: the app carries the spec's sentence in one
# piece (the audit reads string literals, and .format keeps the words
# together where an f-string would shatter them).
MISSPELLING_TMPL = ("The library {name} looks like a misspelling of "
                    "{suggestion}. Use {suggestion}, or choose something else.")
YOUNG_LIBRARY_TMPL = "The app wants to add {name}. It's new and few people use it."
LIBRARY_FORM_TMPL = ("The app wants to add {name}, {what}. It was published "
                     "{age} ago and {how}.")


def library_form_text(name: str, what: str, age: str, how: str) -> str:
    """The S8 needs-you form for one library (spec S8's Library row).

    Example: 'The app wants to add chartly, a small chart helper. It was
    published 2 months ago and it is used by about 400 people a week.'
    Details lists the registry facts; the buttons are Allow,
    Use something else and Skip.
    """
    return LIBRARY_FORM_TMPL.format(name=name, what=what, age=age, how=how)


def normalize(name: str) -> str:
    """D-01: normalise the name for its registry (PEP 503 style)."""
    return re_norm(name)


def re_norm(name: str) -> str:
    out = []
    for ch in name.strip().lower():
        if ch in "-_. ":
            out.append("-")
        elif ch.isalnum():
            out.append(ch)
    return "".join(out)


def edit_distance(a: str, b: str, cap: int = 2) -> int:
    """Bounded Levenshtein distance; anything past cap returns cap + 1."""
    if abs(len(a) - len(b)) > cap:
        return cap + 1
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        current = [i]
        row_min = i
        for j, cb in enumerate(b, 1):
            cost = 0 if ca == cb else 1
            value = min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + cost)
            current.append(value)
            row_min = min(row_min, value)
        if row_min > cap:
            return cap + 1
        previous = current
    return previous[-1]


# Popular names used by the misspelling guard (a small seed list; the
# approved list file carries the fuller set per language).
POPULAR = {
    "requests", "flask", "django", "numpy", "pandas", "click", "pydantic",
    "httpx", "pytest", "rich", "fastapi", "sqlalchemy", "pillow", "openpyxl",
    "express", "commander", "chalk",
}

APPROVED_MIN_AGE_DAYS = 90
APPROVED_MIN_WEEKLY = 1_000

CARE_LICENCES = ("gpl-3.0", "agpl-3.0", "unknown", "none")


class DependencyGate:
    """D-01..D-09 with injectable registry facts (tests use a fake)."""

    def __init__(
        self,
        registry,
        approved: set | None = None,
        today=None,
        min_age_days: int = APPROVED_MIN_AGE_DAYS,
        min_weekly: int = APPROVED_MIN_WEEKLY,
    ):
        self.registry = registry  # object with .lookup(normalized_name) -> RegistryFacts
        self.approved = {normalize(a) for a in (approved or set())}
        self.today = today  # ISO date string 'YYYY-MM-DD'
        self.min_age_days = min_age_days
        self.min_weekly = min_weekly

    def check(self, name: str) -> GateDecision:
        normalized = normalize(name)

        # D-02: approved list allows.
        if normalized in self.approved:
            facts = self.registry.lookup(normalized)
            return GateDecision(name, Decision.ALLOW, "on the approved list", facts=facts)

        # D-03: registry lookup.
        facts = self.registry.lookup(normalized)
        if not facts or not facts.exists:
            # D-04: a name within edit distance 2 of a popular library, but
            # not equal to it, is blocked as a likely misspelling.
            for popular in POPULAR:
                if popular != normalized and edit_distance(normalized, popular) <= 2:
                    return GateDecision(
                        name,
                        Decision.BLOCK_MISSPELLING,
                        "not in the registry and close to a known name",
                        suggestion=popular,
                    )
            return GateDecision(name, Decision.BLOCK, "not found in the official registry")

        # D-04 against popular names that DO exist (typo-squatting shape).
        for popular in POPULAR:
            if popular != normalized and edit_distance(normalized, popular) <= 2:
                return GateDecision(
                    name,
                    Decision.BLOCK_MISSPELLING,
                    "close to a popular library's name",
                    suggestion=popular,
                    facts=facts,
                )

        # D-05: young or little used - ask the person.
        age_days = self._age_days(facts.first_published)
        if age_days is not None and age_days < self.min_age_days:
            return GateDecision(
                name,
                Decision.ASK,
                f"it was published {age_days} days ago",
                facts=facts,
            )
        if facts.weekly_downloads < self.min_weekly:
            return GateDecision(
                name,
                Decision.ASK,
                f"it is used by about {facts.weekly_downloads} people a week",
                facts=facts,
            )

        # D-06: a licence that needs care is shown in the question.
        if facts.licence.lower() in CARE_LICENCES:
            return GateDecision(
                name,
                Decision.ASK,
                f"its licence ({facts.licence}) needs care before use in work",
                facts=facts,
            )

        return GateDecision(name, Decision.ALLOW, "established and verified", facts=facts)

    def pin(self, name: str) -> dict:
        """D-07: pin the exact version and its hashes for the lockfile."""
        facts = self.registry.lookup(normalize(name))
        if not facts or not facts.exists:
            raise ValueError(f"cannot pin {name}: not in the registry")
        return {
            "name": normalize(name),
            "version": facts.version,
            "hashes": facts.hashes,
            "source": facts.source_url,
        }

    def _age_days(self, first_published: Optional[str]) -> Optional[int]:
        if not first_published or not self.today:
            return None
        from datetime import date

        try:
            published = date.fromisoformat(first_published[:10])
            today = date.fromisoformat(self.today[:10])
            return (today - published).days
        except ValueError:
            return None


class LocalCache:
    """D-08/D-09: the app downloads into a cache; the sandbox installs from it."""

    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def record(self, name: str, version: str, files: dict) -> dict:
        entry = {"name": name, "version": version, "files": files}
        path = self.root / f"{name}-{version}.json"
        path.write_text(json.dumps(entry, sort_keys=True, indent=2))
        return entry

    def has(self, name: str, version: str) -> bool:
        return (self.root / f"{name}-{version}.json").exists()
