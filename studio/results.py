"""Honest results (spec 6.25, RES-1, RES-2; the final gates are BLD-10).

Passed only when every covering check ran, the count matches, and all
passed, in a run whose protection level is recorded. Failed is listed
first. Not checked always carries a reason. There is no all-green banner
and no success without evidence.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class GateResult:
    gate: str
    status: str  # passed | failed | not_checked
    reason: str = ""


@dataclass
class CriterionResult:
    criterion_id: str
    text: str
    status: str  # passed | failed | not_checked
    reason: str = ""


# spec 7.x: an assumption says where it came from and what it touches.
ORIGIN_PLANNER = "planner"
ORIGIN_QUESTION = "question"


@dataclass
class Assumption:
    """An assumption (spec 7.x): id, text, origin ('planner' or
    'question') and what it affects."""
    assumption_id: str
    text: str
    origin: str = ORIGIN_PLANNER  # planner | question
    affects: str = ""


@dataclass
class BuildReport:
    chip: str  # Built | Built, with things to check | Not finished
    headline: str
    criteria: list = field(default_factory=list)
    checked_summary: str = ""
    not_checked: list = field(default_factory=list)
    known_problems: list = field(default_factory=list)
    assumptions: list = field(default_factory=list)
    run_instructions: str = ""
    gates: list = field(default_factory=list)
    pieces_built: list = field(default_factory=list)
    pieces_split: list = field(default_factory=list)
    pieces_retried: list = field(default_factory=list)
    models_used: list = field(default_factory=list)
    minutes_taken: float = 0.0

    def rollup(self) -> str:
        passed = sum(1 for c in self.criteria if c.status == "passed")
        failed = sum(1 for c in self.criteria if c.status == "failed")
        not_checked = sum(1 for c in self.criteria if c.status == "not_checked")
        return f"{passed} passed · {failed} failed · {not_checked} not checked"


def criterion_status(covers: list, check_results: list, expected_counts: dict) -> tuple:
    """Status for one criterion from the runs that cover it (spec 6.25)."""
    covering = [r for r in check_results if any(c.startswith("a") for c in r.get("covers", [])) and set(r.get("covers", [])) & set(covers)]
    if not covering:
        return "not_checked", "no check could be written for this criterion"
    for result in covering:
        if result.get("ran", 0) < expected_counts.get(result.get("file"), 0):
            return "not_checked", "the checks did not run completely"
        if result.get("failed", 0) > 0:
            return "failed", "a check that covers it failed"
    return "passed", ""


def chip_for(criteria: list, stopped: bool = False, known_problems: list = None) -> str:
    """The chip never shows success without evidence (spec 6.25)."""
    if stopped or any(c.status == "failed" for c in criteria):
        return "Not finished"
    not_checked = [c for c in criteria if c.status == "not_checked"]
    if not_checked or known_problems:
        return "Built, with things to check"
    if all(c.status == "passed" for c in criteria) and criteria:
        return "Built"
    return "Not finished"


def build_report(criteria: list, gates: list, assumptions: list, not_checked_items: list,
                 problems: list, run_instructions: str, stopped: bool = False) -> BuildReport:
    results = [
        CriterionResult(criterion.id, criterion.text, criterion.status, criterion.reason)
        for criterion in criteria
    ]
    not_checked = [
        f"{c.text}: {c.reason}" for c in results if c.status == "not_checked"
    ] + list(not_checked_items)
    known = list(problems)
    chip = chip_for(results, stopped, known)
    if chip == "Built":
        headline = "Your project is ready."
    elif chip == "Built, with things to check":
        headline = "Your project is built, but some things need attention."
    else:
        headline = "I couldn't finish this project."
    return BuildReport(
        chip=chip,
        headline=headline,
        criteria=results,
        checked_summary=_rollup(results),
        not_checked=not_checked,
        known_problems=known,
        assumptions=list(assumptions),
        run_instructions=run_instructions,
        gates=gates,
    )


def _rollup(results: list) -> str:
    passed = sum(1 for c in results if c.status == "passed")
    failed = sum(1 for c in results if c.status == "failed")
    not_checked = sum(1 for c in results if c.status == "not_checked")
    return f"{passed} passed · {failed} failed · {not_checked} not checked"
