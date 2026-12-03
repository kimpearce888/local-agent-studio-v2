"""The blueprint data model (spec 7.1, BPR-1..14; BPR-14: the version
field exists, restoring earlier versions is recorded as pending).

One JSON file at ``.studio/blueprint.json`` with ``format_version`` 1.
Pieces are shown as ``Piece 1`` and so on; statuses follow the spec's list.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Optional

FORMAT_VERSION = 1

PIECE_STATUSES = (
    "waiting",
    "checks_written",
    "building",
    "checking",
    "repairing",
    "accepted",
    "split",
    "needs_you",
    "out_of_date",
    "changed_by_you",
    "stopped",
)

STRATEGIES = ("layers", "slices", "hybrid")
WORKING_STYLES = ("fully_automatic", "check_milestones", "check_every_piece")
SIZE_CLASSES = ("Small", "Medium", "Large")

MAX_PARTS = 12
MAX_PIECES_PER_PART = 12
MAX_PIECES = 80
HARD_MAX_PIECES = 200
MAX_FILE_LINES = 300


@dataclass
class Contract:
    id: str  # c1, c2, ...
    part: str  # the part that offers it
    name: str  # 'Save an order'
    plain_text: str
    signature: dict  # name, parameters with types, return type, errors
    examples: list = field(default_factory=list)
    stub: dict = field(default_factory=dict)  # file + symbol of the typed stub
    used_by: list = field(default_factory=list)  # piece ids
    version: int = 1

    def stub_text(self) -> str:
        """The language-neutral stub text rendered for packets and scaffolds."""
        name = self.signature.get("name", self.name)
        params = self.signature.get("parameters", [])
        returns = self.signature.get("returns", "None")
        errors = self.signature.get("errors", [])
        lines = []
        for p in params:
            lines.append(f"    {p.get('name')}: {p.get('type')},")
        head = f"def {name}("
        body = "\n".join(lines)
        tail = f") -> {returns}:"
        doc = f'    """{self.plain_text}'
        if errors:
            doc += " Raises: " + ", ".join(errors)
        doc += ' """'
        raise_line = "    raise NotImplementedError"
        params_str = (("\n" + body + "\n") if body else "") + "    "
        return head + params_str.rstrip() + tail + "\n" + doc + "\n" + raise_line + "\n"


@dataclass
class Part:
    id: str  # p1, p2, ...
    name: str
    purpose: str
    depends_on: list = field(default_factory=list)
    contracts: list = field(default_factory=list)  # contract ids offered


@dataclass
class Piece:
    id: str  # k1, k2, ...
    part: str
    title: str
    purpose: str
    files: list = field(default_factory=list)
    implements: list = field(default_factory=list)  # contract ids
    uses: list = field(default_factory=list)  # contract ids
    depends_on: list = field(default_factory=list)  # earlier pieces
    checks: list = field(default_factory=list)  # check ids
    est_packet_tokens: int = 0  # computed by code
    order: int = 0
    time_limit_minutes: int = 45
    milestone: str = ""
    status: str = "waiting"

    def label(self) -> str:
        # k12 -> Piece 12 (spec: shown as 'Piece 1' and so on)
        return f"Piece {self.id[1:]}"


@dataclass
class Check:
    id: str  # x1, x2, ...
    kind: str  # piece | layer | acceptance
    covers: list  # piece ids and criterion ids
    file: str
    expected_count: int = 0
    sha256: str = ""
    held_out: bool = False  # layer/acceptance stay held out until their run


@dataclass
class Criterion:
    id: str  # a1, a2, ...
    text: str
    status: str = "not_checked"  # passed | failed | not_checked
    reason: str = ""


@dataclass
class Assumption:
    id: str
    text: str
    origin: str = "planner"  # planner | question
    affects: list = field(default_factory=list)


@dataclass
class Milestone:
    id: str  # m1, ...
    title: str
    pieces: list = field(default_factory=list)


@dataclass
class Blueprint:
    id: str
    name: str
    request: str
    created: str
    stack: str
    size_class: str = "Small"
    strategy: str = "layers"
    working_style: str = "fully_automatic"
    summary: dict = field(default_factory=dict)  # goal, users, features, non_goals
    criteria: list = field(default_factory=list)
    assumptions: list = field(default_factory=list)
    parts: list = field(default_factory=list)
    pieces: list = field(default_factory=list)
    milestones: list = field(default_factory=list)
    checks: list = field(default_factory=list)
    assembly_files: list = field(default_factory=list)
    version: int = 1

    # -- lookups -----------------------------------------------------------

    def part(self, part_id: str) -> Optional[Part]:
        return next((p for p in self.parts if p.id == part_id), None)

    def piece(self, piece_id: str) -> Optional[Piece]:
        return next((p for p in self.pieces if p.id == piece_id), None)

    def contract(self, contract_id: str) -> Optional[Contract]:
        return next((c for c in self.contracts if c.id == contract_id), None)

    def check(self, check_id: str) -> Optional[Check]:
        return next((c for c in self.checks if c.id == check_id), None)

    def criterion(self, criterion_id: str) -> Optional[Criterion]:
        return next((c for c in self.criteria if c.id == criterion_id), None)

    def pieces_in_order(self) -> list:
        return sorted(self.pieces, key=lambda p: p.order)

    def pieces_for_part(self, part_id: str) -> list:
        return [p for p in self.pieces if p.part == part_id]

    # -- serialization -------------------------------------------------------

    def to_dict(self) -> dict:
        return {
            "format_version": FORMAT_VERSION,
            "id": self.id,
            "name": self.name,
            "request": self.request,
            "created": self.created,
            "stack": self.stack,
            "size_class": self.size_class,
            "strategy": self.strategy,
            "working_style": self.working_style,
            "summary": self.summary,
            "contracts": [vars(c) for c in self.contracts],
            "criteria": [vars(c) for c in self.criteria],
            "assumptions": [vars(a) for a in self.assumptions],
            "parts": [vars(p) for p in self.parts],
            "pieces": [vars(p) for p in self.pieces],
            "milestones": [vars(m) for m in self.milestones],
            "checks": [vars(c) for c in self.checks],
            "assembly_files": self.assembly_files,
            "version": self.version,
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, sort_keys=True)

    @classmethod
    def from_dict(cls, data: dict) -> "Blueprint":
        version = data.get("format_version", 0)
        if version != FORMAT_VERSION:
            raise ValueError(
                f"blueprint format {version} is not supported (expected {FORMAT_VERSION})"
            )
        bp = cls(
            id=data["id"],
            name=data["name"],
            request=data["request"],
            created=data["created"],
            stack=data["stack"],
            size_class=data.get("size_class", "Small"),
            strategy=data.get("strategy", "layers"),
            working_style=data.get("working_style", "fully_automatic"),
            summary=data.get("summary", {}),
            assembly_files=data.get("assembly_files", []),
            version=data.get("version", 1),
        )
        bp.contracts = [Contract(**c) for c in data.get("contracts", [])]
        bp.criteria = [Criterion(**c) for c in data.get("criteria", [])]
        bp.assumptions = [Assumption(**a) for a in data.get("assumptions", [])]
        bp.parts = [Part(**p) for p in data.get("parts", [])]
        bp.pieces = [Piece(**p) for p in data.get("pieces", [])]
        bp.milestones = [Milestone(**m) for m in data.get("milestones", [])]
        bp.checks = [Check(**c) for c in data.get("checks", [])]
        return bp

    @classmethod
    def from_json(cls, text: str) -> "Blueprint":
        return cls.from_dict(json.loads(text))


# --- editing (BPR-10): the review screen's data layer -----------------------

EDITABLE_PART_FIELDS = ("name", "purpose")
EDITABLE_CONTRACT_FIELDS = ("name", "plain_text", "signature", "stub")


def edit_part(bp, part_id: str, **fields) -> "Part | None":
    """Change a part's plain fields; the blueprint is re-checked after."""
    for part in bp.parts:
        if part.id == part_id:
            for key, value in fields.items():
                if key in EDITABLE_PART_FIELDS:
                    setattr(part, key, value)
            return part
    return None


def edit_contract(bp, contract_id: str, **fields) -> "Contract | None":
    """Change a contract's plain fields; re-checked by the caller."""
    for contract in bp.contracts:
        if contract.id == contract_id:
            for key, value in fields.items():
                if key in EDITABLE_CONTRACT_FIELDS:
                    setattr(contract, key, value)
            return contract
    return None


def add_piece(bp, piece: "Piece") -> "Piece":
    """Append a piece; its order lands after every existing one."""
    piece.order = (max((p.order for p in bp.pieces), default=0)) + 1
    bp.pieces.append(piece)
    return piece


def remove_piece(bp, piece_id: str) -> bool:
    """Drop a piece and close the order gaps."""
    before = len(bp.pieces)
    bp.pieces = [p for p in bp.pieces if p.id != piece_id]
    if len(bp.pieces) == before:
        return False
    for index, piece in enumerate(sorted(bp.pieces, key=lambda p: p.order), 1):
        piece.order = index
    return True
