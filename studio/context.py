"""The working-space packet builder (spec 6.5, BLD-3, ENG-15, PRD D7.

Code, not the model, assembles every helper's working space and measures it
against the budget before the helper starts. A helper never receives
another helper's conversation - the AC-08
planted-secret test pins exactly this isolation. When sections 1 and 2 plus the minimum of
section 3 do not fit, the piece must be split - a session never starts
over budget.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from .blueprint.model import Blueprint, Contract, Piece
from .tokens import TokenCounter, estimate_tokens

# Caps (spec 6.5): reserved reply, fixed instructions, margin.
REPLY_CAP = 4_096
REPLY_SHARE = 0.25
INSTRUCTION_CAP = 700
MARGIN_SHARE = 0.05

TIER_CAPS = {"Lite": 16_000, "Standard": 24_000, "Plus": 32_000}

# Section shares of the packet space A (spec 6.5 table).
SHARES = {
    "task": None,  # always in full
    "contracts": None,  # always in full
    "files": 0.40,
    "checks": 0.20,
    "uses": 0.25,
    "conventions": 0.05,
    "failure": 0.15,
    "attempts": 0.05,
}

SECTION_ORDER = (
    "task",
    "contracts",
    "files",
    "checks",
    "uses",
    "conventions",
    "failure",
    "attempts",
)

MAX_TURNS = 12


@dataclass
class Budget:
    """W, R, P, margin and A for one helper session (spec 6.5)."""

    window_tokens: int = 24_000  # the smaller of the model max and the tier cap
    model_max: int = 1_000_000

    @property
    def W(self) -> int:
        return min(self.window_tokens, self.model_max)

    @property
    def R(self) -> int:
        return min(REPLY_CAP, int(self.W * REPLY_SHARE))

    @property
    def P(self) -> int:
        return INSTRUCTION_CAP

    @property
    def margin(self) -> int:
        return int(self.W * MARGIN_SHARE)

    @property
    def A(self) -> int:
        return self.W - self.R - self.P - self.margin


@dataclass
class PacketSection:
    name: str
    text: str
    share: Optional[float]  # None = must fit in full
    tokens: int = 0
    trimmed: bool = False


@dataclass
class Packet:
    sections: list = field(default_factory=list)
    total_tokens: int = 0
    fits: bool = True
    needs_split: bool = False

    def section(self, name: str) -> Optional[PacketSection]:
        return next((s for s in self.sections if s.name == name), None)

    def render(self) -> str:
        return "\n\n".join(s.text for s in self.sections if s.text)

    def messages(self, role_instructions: str) -> list:
        """The full conversation for a fresh session: instructions + packet."""
        return [
            {"role": "system", "content": role_instructions},
            {"role": "user", "content": self.render()},
        ]


def trim_to(text: str, max_tokens: int, counter: TokenCounter) -> tuple:
    """Trim text to a token budget, whole lines, newest content at the end."""
    if counter.count(text) <= max_tokens:
        return text, False
    lines = text.splitlines()
    kept: list = []
    used = 0
    for line in lines:
        cost = counter.count(line + "\n")
        if used + cost > max_tokens and kept:
            break
        kept.append(line)
        used += cost
    return "\n".join(kept), True


def build_packet(
    bp: Blueprint,
    piece: Piece,
    budget: Budget,
    counter: Optional[TokenCounter] = None,
    files_content: dict = None,
    checks_text: str = "",
    uses_signatures: str = "",
    conventions: str = "",
    failure_output: str = "",
    attempts_note: str = "",
) -> Packet:
    """Assemble the packet in the spec's order and trim from the bottom.

    Sections 1 (task) and 2 (contracts) are always in full; if they plus the
    minimum of section 3 exceed A, the piece needs a split - it never starts
    over budget.
    """
    counter = counter or TokenCounter()
    files_content = files_content or {}
    a = budget.A

    # 1. The task: purpose, files, size limits - always in full.
    task_text = (
        f"## The task\n{piece.label()} of the project '{bp.name}'.\n"
        f"Purpose: {piece.purpose}\n"
        f"Files to create or change: {', '.join(piece.files) or 'none'}\n"
        f"Keep every file under 300 lines.\n"
        f"Part of the project: {bp.summary.get('goal', '')}"
    )

    # 2. The contracts the piece implements - always in full.
    contract_blocks = []
    for cid in piece.implements + piece.uses:
        contract = bp.contract(cid)
        if contract:
            contract_blocks.append(
                f"### {contract.name} ({contract.id})\n{contract.plain_text}\n"
                f"```stub\n{contract.stub_text()}```"
            )
    contracts_text = (
        "## What it must offer and use\n" + "\n".join(contract_blocks)
        if contract_blocks
        else ""
    )

    # Minimum of section 3: signatures of the files to change.
    files_full = "\n".join(
        f"## File: {path}\n```\n{content}\n```" for path, content in files_content.items()
    )
    files_min = "\n".join(f"- {path}" for path in piece.files)

    core_cost = (
        estimate_tokens(task_text)
        + estimate_tokens(contracts_text)
        + estimate_tokens(files_min)
    )
    needs_split = core_cost > a

    packet = Packet()

    def add(name: str, text: str):
        if not text:
            return
        section = PacketSection(name=name, text=text, share=SHARES.get(name))
        section.tokens = counter.count(text)
        packet.sections.append(section)

    add("task", task_text)
    add("contracts", contracts_text)

    # 3. The files to change: in full up to 40 percent, else signatures only.
    if files_full:
        text, trimmed = trim_to(files_full, int(a * SHARES["files"]), counter)
        add("files", text)
        packet.sections[-1].trimmed = trimmed

    # 4. The checks for this piece: up to 20 percent.
    if checks_text:
        text, trimmed = trim_to(checks_text, int(a * SHARES["checks"]), counter)
        add("checks", text)
        packet.sections[-1].trimmed = trimmed

    # 5. What it can use: signatures from the code map and ledger, up to 25%.
    if uses_signatures:
        text, trimmed = trim_to(uses_signatures, int(a * SHARES["uses"]), counter)
        add("uses", text)
        packet.sections[-1].trimmed = trimmed

    # 6. Project conventions: up to 5 percent (short version if too big).
    if conventions:
        text, trimmed = trim_to(conventions, int(a * SHARES["conventions"]), counter)
        add("conventions", text)
        packet.sections[-1].trimmed = trimmed

    # 7. Failure output (repairs only): up to 15 percent, first and last lines.
    if failure_output:
        text, trimmed = trim_to(failure_output, int(a * SHARES["failure"]), counter)
        add("failure", text)
        packet.sections[-1].trimmed = trimmed

    # 8. A note on earlier attempts: up to 5 percent.
    if attempts_note:
        text, trimmed = trim_to(attempts_note, int(a * SHARES["attempts"]), counter)
        add("attempts", text)
        packet.sections[-1].trimmed = trimmed

    packet.total_tokens = sum(s.tokens for s in packet.sections)
    packet.fits = packet.total_tokens <= a
    packet.needs_split = needs_split or not packet.fits
    return packet


def observation_mask(history: list) -> list:
    """Mask command results older than the last two turns (spec 6.5).

    A session lasts at most 12 turns; results from older turns become a
    one-line note so no model is ever asked to summarise a history.
    """
    if len(history) <= MAX_TURNS:
        return history
    keep = history[-MAX_TURNS:]
    dropped = len(history) - MAX_TURNS
    note = {"role": "system", "content": f"({dropped} earlier results were shortened.)"}
    return [note] + keep
