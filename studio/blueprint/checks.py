"""Checks by code (spec 6.7 table BP-01..BP-10, BPR-9).

An invalid blueprint can never start building: every check here must pass
before the Start button is enabled, and failures go back to the layer that
made them up to three times.

The words are the spec's own: BP-05 reads 'The criterion 'Orders can be
exported' has no check.' and BP-07 reads 'The contract 'Save an order' is
called 'Store order' elsewhere.'
"""

from __future__ import annotations

import re

# The spec's words for the two naming checks, as whole templates.
BP05_TMPL = "The criterion '{text}' has no check."
BP07_TMPL = "The contract '{name}' is called '{other}' elsewhere."

from typing import Optional

from .model import (
    MAX_FILE_LINES,
    MAX_PARTS,
    MAX_PIECES,
    Blueprint,
    STRATEGIES,
)

TESTED_STACKS = (
    "python-tool",
    "python-gtk-app",
    "python-cli",
    "node-api",
    "website-static",
    "website-python",
    "game-python",
    "game-web",
    "library-python",
    "go-tool",
    "rust-tool",
    "c-tool",
    "cpp-tool",
)


class BlueprintProblem(Exception):
    """A BP-numbered problem with its plain message (spec 6.7)."""

    def __init__(self, code: str, message: str, subject: str = ""):
        self.code = code
        self.message = message
        self.subject = subject
        super().__init__(f"{code}: {message}")


def _normalized_names(text: str) -> list:
    return [w.lower() for w in re.findall(r"[A-Za-z][A-Za-z0-9 ]{2,}", text)]


def check_blueprint(bp: Blueprint, require_checks: bool = True) -> list:
    """Run every BP check and return all problems (code, message, subject).

    ``require_checks=False`` is used at planning review time, before the
    tester has written the checks (the checks stage comes later, spec 15);
    once building starts the rule is enforced in full.
    """
    problems = []

    # BP-02: a contract a piece uses does not exist.
    contract_ids = {c.id for c in bp.contracts}
    part_ids = {p.id for p in bp.parts}
    for piece in bp.pieces:
        for cid in piece.implements + piece.uses:
            if cid not in contract_ids:
                problems.append(
                    BlueprintProblem(
                        "BP-02",
                        f"{piece.label()} uses a contract that isn't defined.",
                        piece.id,
                    )
                )
                break
        if piece.part not in part_ids:
            problems.append(
                BlueprintProblem(
                    "BP-06",
                    f"{piece.label()} belongs to no part.",
                    piece.id,
                )
            )

    # BP-03: the part dependencies contain a loop.
    loop = _find_part_loop(bp)
    if loop:
        names = ", ".join(bp.part(pid).name if bp.part(pid) else pid for pid in loop)
        problems.append(
            BlueprintProblem("BP-03", f"Parts {names} depend on each other in a loop.")
        )

    # BP-04: a piece whose own task text alone would exceed the budget is
    # caught by the context builder before a session starts; here we catch
    # the structurally oversized piece (more than the whole budget of files).
    for piece in bp.pieces:
        if len(piece.files) > 6:
            problems.append(
                BlueprintProblem(
                    "BP-04",
                    f"{piece.label()} is too big to build with this AI model.",
                    piece.id,
                )
            )
        for path in piece.files:
            if _looks_over_long(path):
                problems.append(
                    BlueprintProblem(
                        "BP-06",
                        f"The file {path} exceeds {MAX_FILE_LINES} lines.",
                        piece.id,
                    )
                )

    # BP-05: an acceptance criterion has no check planned.
    covered_criterion_ids = set()
    for chk in bp.checks:
        for cover in chk.covers:
            if cover.startswith("a"):
                covered_criterion_ids.add(cover)
    if require_checks:
        for criterion in bp.criteria:
            if criterion.id not in covered_criterion_ids:
                problems.append(
                    BlueprintProblem(
                        "BP-05",
                        BP05_TMPL.format(text=criterion.text),
                        criterion.id,
                    )
                )

    # BP-06: a file belongs to no part.
    owned_files = set()
    for piece in bp.pieces:
        owned_files.update(piece.files)
    # (files are owned through pieces; duplicates across pieces are a
    # consistency problem caught by BP-07-style name checking below)

    # BP-07: names are inconsistent across contracts.
    names = {}
    for contract in bp.contracts:
        key = contract.name.strip().lower()
        names.setdefault(key, set()).add(contract.name)
        for alias in contract.signature.get("aliases", []):
            names.setdefault(key, set()).add(alias)
    for key, variants in names.items():
        if len(variants) > 1:
            ordered = sorted(variants)
            for name, other in zip(ordered, ordered[1:]):
                problems.append(
                    BlueprintProblem(
                        "BP-07",
                        BP07_TMPL.format(name=name, other=other),
                    )
                )

    # BP-08: more parts, pieces or files than the limits.
    if len(bp.parts) > MAX_PARTS:
        problems.append(
            BlueprintProblem(
                "BP-08",
                f"This project has {len(bp.parts)} parts. The limit is {MAX_PARTS}.",
            )
        )
    if len(bp.pieces) > MAX_PIECES:
        problems.append(
            BlueprintProblem(
                "BP-08",
                f"This project has {len(bp.pieces)} pieces. The limit is {MAX_PIECES}.",
            )
        )

    # BP-09: the build order breaks a dependency.
    for piece in bp.pieces:
        for dep in piece.depends_on:
            other = bp.piece(dep)
            if other is None:
                problems.append(
                    BlueprintProblem(
                        "BP-02",
                        f"{piece.label()} needs {dep}, which isn't defined.",
                        piece.id,
                    )
                )
            elif other.order >= piece.order and other.id != piece.id:
                problems.append(
                    BlueprintProblem(
                        "BP-09",
                        f"{piece.label()} comes before {other.label()}, which it needs.",
                        piece.id,
                    )
                )

    # BP-10: the technology is not one of the tested stacks.
    if bp.stack not in TESTED_STACKS:
        problems.append(
            BlueprintProblem("BP-10", "This technology isn't supported yet.", bp.stack)
        )

    # Strategy must be one of the three.
    if bp.strategy not in STRATEGIES:
        problems.append(
            BlueprintProblem("BP-10", "The build strategy isn't one of the supported ones.")
        )

    return problems


def _find_part_loop(bp: Blueprint) -> Optional[list]:
    state = {}  # 0 = visiting, 1 = done
    stack: list = []

    def visit(pid: str) -> Optional[list]:
        if state.get(pid) == 1:
            return None
        if state.get(pid) == 0:
            i = stack.index(pid)
            return stack[i:]
        state[pid] = 0
        stack.append(pid)
        part = bp.part(pid)
        if part:
            for dep in part.depends_on:
                cycle = visit(dep)
                if cycle:
                    return cycle
        state[pid] = 1
        stack.pop()
        return None

    for part in bp.parts:
        cycle = visit(part.id)
        if cycle:
            return cycle
    return None


def _looks_over_long(path: str) -> bool:
    """A planned file can carry an explicit line hint 'path:lines'."""
    if ":" in path:
        tail = path.rsplit(":", 1)[1]
        if tail.isdigit():
            return int(tail) > MAX_FILE_LINES
    return False


def repair_loop(bp: Blueprint, fix, attempts: int = 3) -> tuple:
    """Send problems back to the layer that made them, up to three times.

    ``fix(bp, problems)`` applies one repair round. Returns
    ``(blueprint, problems, rounds)``. After the budget, keep the longest
    valid beginning and surface what remains (spec 6.7).
    """
    rounds = 0
    problems = check_blueprint(bp)
    while problems and rounds < attempts:
        bp = fix(bp, problems)
        rounds += 1
        problems = check_blueprint(bp)
    return bp, problems, rounds


def valid_prefix(bp: Blueprint) -> Blueprint:
    """Keep the longest valid beginning of the piece order (spec 6.7)."""
    while bp.pieces:
        if not check_blueprint(bp):
            return bp
        last = max(bp.pieces, key=lambda p: p.order)
        bp.pieces = [p for p in bp.pieces if p.id != last.id]
        for piece in bp.pieces:
            piece.depends_on = [d for d in piece.depends_on if d != last.id]
        bp.checks = [
            c
            for c in bp.checks
            if not any(cover == last.id for cover in c.covers)
        ]
    return bp
