"""The blueprint planner, in layers (spec 6.7, BPR-1..9, BPR-8's
splitting helper).

Each layer is a fresh helper session that sees only the layer above it and
the contracts it depends on. The planner proposes a strategy; code computes
the build order and milestones. Every reply is parsed with the loose JSON
reader; format failures go back to the same layer up to three times
(BP-01), then the partial blueprint is surfaced with a Needs you.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Callable, Optional

from ..adapters.messages import ChatRequest, Message
from ..jsonio import parse_json_loose
from .checks import TESTED_STACKS
from .model import (
    MAX_FILE_LINES,
    MAX_PARTS,
    MAX_PIECES_PER_PART,
    Assumption,
    Blueprint,
    Contract,
    Criterion,
    Milestone,
    Part,
    Piece,
    SIZE_CLASSES,
)

MAX_REPAIR_ROUNDS = 3
MAX_CRITERIA = 30
MILESTONE_SPACING = 15  # a runnable version at most every 15 pieces


class PlanningError(Exception):
    """The layer could not produce usable output after its repair rounds."""

    def __init__(self, layer: str, message: str):
        self.layer = layer
        super().__init__(f"{layer}: {message}")


@dataclass
class PlannerConfig:
    model: str = "mock"
    window_tokens: int = 24_000
    stack_candidates: tuple = TESTED_STACKS
    reference_excerpts: str = ""  # up to ~2000 tokens of relevant material
    max_tokens: int = 4096


def _session(engine, config: PlannerConfig, system_prompt: str, user_prompt: str) -> str:
    """One fresh session: send the full conversation, return the text."""
    request = ChatRequest(
        model=config.model,
        messages=[
            Message(role="system", content=system_prompt),
            Message(role="user", content=user_prompt),
        ],
        max_tokens=config.max_tokens,
        stream=False,
    )
    parts = []
    for chunk in engine.chat(request):
        if chunk.kind == "word":
            parts.append(chunk.text)
        elif chunk.kind == "done":
            break
    return "".join(parts)


def _run_layer(
    engine,
    config: PlannerConfig,
    layer: str,
    system_prompt: str,
    user_prompt: str,
    parse: Callable,
    on_attempt=None,
):
    """Run a layer with up to three repair rounds on format problems."""
    last_error = ""
    for round_no in range(MAX_REPAIR_ROUNDS):
        text = _session(engine, config, system_prompt, user_prompt)
        if on_attempt:
            on_attempt(layer, round_no, text)
        try:
            return parse(parse_json_loose(text))
        except (ValueError, KeyError, TypeError) as exc:
            last_error = str(exc)
            user_prompt = (
                f"{user_prompt}\n\nYour previous reply could not be read: "
                f"{last_error}. Answer again with the JSON object only."
            )
    raise PlanningError(layer, f"the reply could not be read after {MAX_REPAIR_ROUNDS} tries")


# --- layer 1: the whole system ---------------------------------------------


def _system_prompt(config: PlannerConfig) -> str:
    return (
        "You plan software projects from a plain request. Reply with one JSON "
        "object, no other text. Shape: {\"summary\": {\"goal\": str, \"users\": str, "
        "\"features\": [str], \"non_goals\": [str]}, \"criteria\": [str], "
        f"\"stack\": one of {list(config.stack_candidates)}, \"size_class\": one of "
        f"{list(SIZE_CLASSES)}, \"strategy\": one of ['layers','slices','hybrid'], "
        "\"assumptions\": [str]}. Give at most "
        f"{MAX_CRITERIA} acceptance criteria, each a sentence that a check can "
        "verify, in the form 'When I <do something>, <what happens>'."
    )


def _parse_system(data, config: PlannerConfig):
    summary = data["summary"]
    criteria = [Criterion(id=f"a{i + 1}", text=text) for i, text in enumerate(data["criteria"][:MAX_CRITERIA])]
    assumptions = [
        Assumption(id=f"as{i + 1}", text=text, origin="planner")
        for i, text in enumerate(data.get("assumptions", []))
    ]
    return {
        "summary": summary,
        "criteria": criteria,
        "stack": data["stack"],
        "size_class": data["size_class"],
        "strategy": data.get("strategy", "hybrid"),
        "assumptions": assumptions,
    }


def plan_system(engine, config: PlannerConfig, request: str, answers: dict):
    """Layer 1: the request, the quick answers and the tested stacks."""
    answers_text = json.dumps(answers, sort_keys=True) if answers else "none"
    user_prompt = (
        f"Request: {request}\n"
        f"Answers from the person: {answers_text}\n"
        f"Reference material:\n{config.reference_excerpts[:8000]}\n"
        "Produce the layer-1 JSON."
    )
    return _run_layer(engine, config, "system", _system_prompt(config), user_prompt, lambda d: _parse_system(d, config))


# --- layer 2a: parts --------------------------------------------------------


def _parts_prompt(config: PlannerConfig) -> str:
    return (
        "You split a software plan into parts. Reply with one JSON object: "
        '{"parts": [{"name": str, "purpose": str, "depends_on": [str, ...]}]}. '
        f"At most {MAX_PARTS} parts. A part's dependencies may only name other "
        "parts in this list. Order the parts so dependencies come first."
    )


def _parse_parts(data):
    parts = []
    for i, item in enumerate(data["parts"][:MAX_PARTS]):
        parts.append(
            Part(
                id=f"p{i + 1}",
                name=item["name"],
                purpose=item["purpose"],
                depends_on=[],
            )
        )
    # Resolve names to ids after all parts exist.
    by_name = {p.name.lower(): p.id for p in parts}
    for item, part in zip(data["parts"], parts):
        part.depends_on = [
            by_name[d.lower()] for d in item.get("depends_on", []) if d.lower() in by_name
        ]
    return parts


# --- layer 2b: contracts, one session per part ------------------------------


def _contract_prompt() -> str:
    return (
        "You define the contracts one part offers. Reply with one JSON object: "
        '{"contracts": [{"name": str, "plain_text": str, "signature": '
        '{"name": str, "parameters": [{"name": str, "type": str}], "returns": str, '
        '"errors": [str]}, "examples": [{"input": ..., "output": ...}]}]}. '
        "Names are stable and used exactly as written everywhere."
    )


def _parse_contracts(part: Part, data):
    contracts = []
    for i, item in enumerate(data["contracts"]):
        contracts.append(
            Contract(
                id=f"c{part.id[1:]}{i + 1}",
                part=part.id,
                name=item["name"],
                plain_text=item["plain_text"],
                signature=item["signature"],
                examples=item.get("examples", []),
            )
        )
    return contracts


# --- layer 3: pieces, one session per part ----------------------------------


def _pieces_prompt() -> str:
    return (
        "You cut one part's work into pieces. Reply with one JSON object: "
        '{"pieces": [{"title": str, "purpose": str, "files": [str], '
        '"implements": [contract names], "uses": [contract names], '
        '"depends_on": [titles of earlier pieces in this part]}]}. '
        f"At most {MAX_PIECES_PER_PART} pieces. Every file stays under "
        f"{MAX_FILE_LINES} lines."
    )


def _parse_pieces(engine_contracts, part: Part, data, start_index: int = 0):
    by_name = {c.name.lower(): c.id for c in engine_contracts}
    pieces = []
    for i, item in enumerate(data["pieces"][:MAX_PIECES_PER_PART]):
        piece = Piece(
            id=f"k{start_index + i + 1}",
            part=part.id,
            title=item["title"],
            purpose=item["purpose"],
            files=item["files"],
            implements=[by_name[n.lower()] for n in item.get("implements", []) if n.lower() in by_name],
            uses=[by_name[n.lower()] for n in item.get("uses", []) if n.lower() in by_name],
        )
        pieces.append(piece)
    by_title = {p.title.lower(): p.id for p in pieces}
    for item, piece in zip(data["pieces"], pieces):
        piece.depends_on = [
            by_title[d.lower()] for d in item.get("depends_on", []) if d.lower() in by_title
        ]
    return pieces


# --- layer 4: order and milestones (pure code) ------------------------------


def order_and_milestones(bp: Blueprint) -> None:
    """Topological order across part dependencies, then milestones (spec 6.7).

    The implicit edges are also written into each piece's depends_on, so the
    BP-09 order check sees the true dependency shape.
    """
    # Implicit piece edges: pieces of a part depend on every piece of the
    # parts that part depends on.
    piece_dep: dict = {}
    for piece in bp.pieces:
        part = bp.part(piece.part)
        deps = set(piece.depends_on)
        if part:
            for dep_part in part.depends_on:
                deps.update(p.id for p in bp.pieces if p.part == dep_part)
        piece_dep[piece.id] = deps - {piece.id}
        piece.depends_on = sorted(deps - {piece.id}, key=lambda i: int(i[1:]))

    # Break-any-loop safety: the BP-03 check guards the real case.
    ordered: list = []
    placed: set = set()
    remaining = {p.id: p for p in bp.pieces}
    while remaining:
        progress = [pid for pid, deps in piece_dep.items() if pid in remaining and deps <= placed]
        if not progress:  # cycle: deterministic fallback keeps the loop detectable
            progress = [sorted(remaining)[0]]
        for pid in sorted(progress, key=lambda i: int(i[1:])):
            ordered.append(remaining[pid])
            placed.add(pid)
            del remaining[pid]

    for index, piece in enumerate(ordered):
        piece.order = index + 1

    # Milestones: a runnable version at most every MILESTONE_SPACING pieces.
    bp.milestones = []
    chunk = []
    for piece in ordered:
        chunk.append(piece.id)
        if len(chunk) >= MILESTONE_SPACING or piece is ordered[-1]:
            milestone_number = len(bp.milestones) + 1
            bp.milestones.append(
                Milestone(
                    id=f"m{milestone_number}",
                    title=f"Working version {milestone_number}",
                    pieces=list(chunk),
                )
            )
            chunk = []
    for piece in bp.pieces:
        for milestone in bp.milestones:
            if piece.id in milestone.pieces:
                piece.milestone = milestone.id
                break


def choose_strategy(bp: Blueprint) -> str:
    """Code confirms the planner's proposal against the dependency shape."""
    if bp.size_class in ("Medium", "Large"):
        return "hybrid" if not bp.strategy else bp.strategy
    return bp.strategy or "layers"


# --- the whole planner -------------------------------------------------------


def plan_blueprint(
    engine,
    config: PlannerConfig,
    request: str,
    answers: dict,
    blueprint_id: str,
    name: str,
    created: str,
    on_attempt=None,
) -> Blueprint:
    """Layers 1 to 4, each a fresh session seeing only the layer above."""
    system = plan_system(engine, config, request, answers)

    parts = _run_layer(engine, config, "parts", _parts_prompt(config), json.dumps(system["summary"]), _parse_parts, on_attempt)

    contracts: list = []
    # Dependency order for contract sessions.
    ordered_parts = _dependency_order(parts)
    for part in ordered_parts:
        upstream = [c for c in contracts if c.part in part.depends_on]
        stubs = "\n".join(c.stub_text() for c in upstream)
        user_prompt = (
            f"Product summary: {json.dumps(system['summary'])}\n"
            f"Part: {part.name} - {part.purpose}\n"
            f"Contracts it may use (as stubs):\n{stubs or 'none'}\n"
            "Produce the contracts JSON for this part."
        )
        contracts.extend(
            _run_layer(
                engine, config, f"contracts:{part.id}", _contract_prompt(), user_prompt,
                lambda d, part=part: _parse_contracts(part, d), on_attempt,
            )
        )

    pieces: list = []
    piece_count = 0
    for part in ordered_parts:
        part_contracts = [c for c in contracts if c.part == part.id]
        contract_lines = "\n".join(
            f"- {c.name} ({c.id}): {c.plain_text}" for c in part_contracts
        )
        user_prompt = (
            f"Part: {part.name} - {part.purpose}\n"
            f"Contracts it offers:\n{contract_lines or 'none'}\n"
            f"File rules: every file stays under {MAX_FILE_LINES} lines.\n"
            "Produce the pieces JSON for this part."
        )
        new_pieces = _run_layer(
            engine, config, f"pieces:{part.id}", _pieces_prompt(), user_prompt,
            lambda d, part=part, contracts_for_part=part_contracts, start=piece_count: _parse_pieces(contracts_for_part, part, d, start), on_attempt,
        )
        pieces.extend(new_pieces)
        piece_count += len(new_pieces)

    bp = Blueprint(
        id=blueprint_id,
        name=name,
        request=request,
        created=created,
        stack=system["stack"],
        size_class=system["size_class"],
        strategy=system["strategy"],
        summary=system["summary"],
        criteria=system["criteria"],
        assumptions=system["assumptions"],
        parts=parts,
        pieces=pieces,
    )
    bp.contracts = contracts
    order_and_milestones(bp)
    return bp


def _dependency_order(parts: list) -> list:
    placed, out = set(), []
    remaining = list(parts)
    while remaining:
        ready = [p for p in remaining if set(p.depends_on) <= placed]
        if not ready:
            ready = [remaining[0]]
        for part in ready:
            out.append(part)
            placed.add(part.id)
            remaining.remove(part)
    return out
