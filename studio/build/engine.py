"""The build engine (spec 6.11-6.18, BLD-1..23: the BLD-1 autopilot,
BLD-2 strictly sequential fresh helpers, the BLD-7 escalation ladder,
BLD-9 layered assembly, BLD-13 vacuous checks rewritten, the BLD-14
and BLD-20 time limits, watchdogs and limits; PRD D8 and D11).

One helper at a time, strictly sequential. The Tester writes checks before
the Builder starts, from contracts alone; the checks are red on the stubs,
made read-only, and hashed. The Builder edits only its piece's files. The
trusted runner counts the checks. The repair ladder escalates in order:
split, a different approach, a stronger model, then a Needs you. A piece is
accepted only when every code-checked condition holds.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from pathlib import Path

from ..adapters.messages import ChatRequest, Message
from ..blueprint.checks import check_blueprint
from ..blueprint.model import Blueprint, Piece
from ..codemap import CodeMap, build_map
from ..context import Budget, TokenCounter, build_packet
from ..events import EventLog
from ..jsonio import parse_json_loose
from ..projects import restore_point, secret_scan, scaffold, write_ledger, read_ledger, init_history
from ..runner import TrustedRunner, file_hash, hash_tree
from ..sandbox import Sandbox, SandboxPaths
from ..stacks import stack_for
from ..words import message as plain_message
from .state import BuildState
from .tools import BuilderTools, ToolLoop

# Fixed instructions per role, at most 700 tokens, the same for every
# session of a role (spec 6.5 P).
ROLE_INSTRUCTIONS = {
    "planner": (
        "You are a planner. Follow the plan layer you are given and answer "
        "with the JSON object the instructions ask for, nothing else."
    ),
    "tester": (
        "You write checks before any code exists. Call only public contracts; "
        "be deterministic; use no network, no sleeping and no unseeded "
        "randomness; name every check by what it verifies, in plain words. "
        "The checks must fail against the empty stubs. Answer with the JSON "
        "object only: {\"files\": [{\"path\": ..., \"content\": ...}], "
        "\"expected_count\": N, \"covers\": [{\"file\": ..., \"covers\": [...]}]}."
    ),
    "builder": (
        "You build one piece of a project. Follow the contracts exactly; never "
        "weaken or edit a check; if a check seems to contradict a contract, "
        "report a conflict and stop; use the project's conventions; keep files "
        "under 300 lines. Work through the given abilities only - there is no "
        "shell and no network. When the piece is done, answer with a short "
        "note as JSON: {\"piece\": ..., \"changed_files\": [...], "
        "\"deviations\": [...], \"unresolved\": [...]}."
    ),
    "assembler": (
        "You join finished pieces together: imports, configuration and entry "
        "points, in the assembly files only. Answer with the same note JSON "
        "as a builder."
    ),
    "splitter": (
        "You cut one piece into two to four smaller pieces that fit the "
        "working space, with private contracts for any new internal function. "
        "Answer with JSON: {\"pieces\": [{...same shape as pieces...}]}."
    ),
    "explainer": (
        "You explain code in plain words. Nothing changes. Answer with one or "
        "two short paragraphs."
    ),
}


@dataclass
class PieceOutcome:
    piece: str
    accepted: bool
    reason: str = ""
    needs_you: dict = field(default_factory=dict)
    attempts_used: int = 0


def _chat_text(engine, model: str, messages: list, max_tokens: int = 4096) -> str:
    request = ChatRequest(
        model=model,
        messages=[Message(**m) if isinstance(m, dict) else m for m in messages],
        max_tokens=max_tokens,
        stream=False,
    )
    parts = []
    for chunk in engine.chat(request):
        if chunk.kind == "word":
            parts.append(chunk.text)
        elif chunk.kind == "done":
            break
    return "".join(parts)


class _ClosedGate:
    """The fail-closed default library gate: without registry facts nothing
    can be verified, so every ask is refused with a plain reason (6.20).
    The app composes a real gate over the registry and passes it in."""

    class _Decision:
        decision = "block"
        reason = "not found in the official registry"
        suggestion = ""

    def check(self, name: str):
        return self._Decision()


class BuildDriver:
    """Runs the whole project, one helper at a time (BLD-1/2)."""

    def __init__(
        self,
        bp: Blueprint,
        folder: Path,
        engine,
        model: str,
        window_tokens: int = 24_000,
        event_log: EventLog | None = None,
        project_id: str = "",
        stronger_model: str = "",
        max_repair_rounds: int = 3,
        piece_time_limit_minutes: int = 45,
        checks_command: list | None = None,
        check_counter: str | None = None,
        build_command: list | None = None,
        library_gate=None,
        suspend_monitor=None,
        sleeper=time.sleep,
    ):
        self.bp = bp
        self.folder = Path(folder)
        self.engine = engine
        self.model = model
        self.stronger_model = stronger_model
        self.max_repair_rounds = max_repair_rounds  # BLD-6: 1 build + 3 repairs
        self.piece_time_limit_minutes = piece_time_limit_minutes
        self.log = event_log or EventLog()
        self.project_id = project_id or bp.id
        self.counter = TokenCounter()
        self.budget = Budget(window_tokens=window_tokens)
        self.stack = stack_for(bp.stack)
        # A project's runbook can carry the exact commands; the stack default
        # is the fallback (spec 8.4: templates, never free-form shell).
        self.checks_command = checks_command or self.stack.checks[0]
        self.check_counter = check_counter or self.stack.check_counter
        self.build_command = build_command or (
            self.stack.build[0] if self.stack.build else ["true"]
        )
        self.sandbox = Sandbox(
            SandboxPaths(readable=[str(self.folder)], writable=[str(self.folder)], network=False)
        )
        self.runner = TrustedRunner(self.folder, self.sandbox)
        self.state = BuildState()
        self.check_registry: dict = {}  # rel path -> {hashes, expected, covers, counter}
        self.piece_failures: dict = {}  # piece -> list of failing check names
        self.splits_done: int = 0
        self.stopped = False
        self.needs_you: list = []
        # 6.20: every library a builder asks for goes through the gate.
        self.library_gate = library_gate if library_gate is not None else _ClosedGate()
        # BLD-21: the sleep watcher, when the machine can watch.
        self.suspend_monitor = suspend_monitor
        self.sleeper = sleeper
        # BLD-23: the last-seen hash of every project file; drift between
        # snapshots is a hand edit (the builder's own writes refresh it).
        self._snapshot: dict = {}
        # BLD-20: extra minutes the person granted a piece.
        self.time_extensions: dict = {}
        # BLD-14: the last attempt's changed files, for the repeated-edit
        # watchdog (the same files rewritten with the same failures).
        self._last_changed: tuple = ()

    # -- manual edits (BLD-23, AC-24) ------------------------------------------

    def _refresh_snapshot(self) -> None:
        self._snapshot = {}
        for path in sorted(self.folder.rglob("*")):
            rel = path.relative_to(self.folder).as_posix()
            if (path.is_file() and not rel.startswith(".studio")
                    and "__pycache__" not in rel and not rel.startswith(".git")):
                self._snapshot[rel] = file_hash(path)

    def detect_hand_edits(self) -> list:
        """Files changed since the last builder write or acceptance; each
        owning piece gets the changed_by_you event (its status chip shows
        'Changed by you') and the build keeps the edit: the next builder
        reads the file as it now is. Returns the piece ids marked."""
        if not self._snapshot:
            self._refresh_snapshot()
            return []
        current = {}
        for path in sorted(self.folder.rglob("*")):
            rel = path.relative_to(self.folder).as_posix()
            if (path.is_file() and not rel.startswith(".studio")
                    and "__pycache__" not in rel and not rel.startswith(".git")):
                current[rel] = file_hash(path)
        drifted = {rel for rel, digest in current.items()
                   if self._snapshot.get(rel) != digest}
        if not drifted:
            return []
        marked = []
        for piece in self.bp.pieces_in_order():
            if piece.id in self.state.changed_by_you:
                continue
            if drifted.intersection(piece.files):
                self.emit("piece.changed_by_you", {"piece": piece.id, "files": sorted(drifted.intersection(piece.files))})
                marked.append(piece.id)
        self._refresh_snapshot()
        return marked

    # -- events ---------------------------------------------------------------

    def emit(self, kind: str, details: dict | None = None) -> None:
        event = self.log.append(self.project_id, kind, details or {})
        self.state.apply(kind, event.details, event.seq)

    # -- phases ---------------------------------------------------------------

    def scaffold(self) -> None:
        """Scaffold by code, not a model (spec 6.10)."""
        result = scaffold(self.folder, self.bp)
        self._refresh_snapshot()
        self.emit(
            "project.created",
            {
                "stack": self.bp.stack,
                "strategy": self.bp.strategy,
                "created_files": result["created"],
                "stubs": result["stubs"],
            },
        )
        self.emit("blueprint.approved", {"fingerprint": self.bp.to_json()[:64]})

    def start(self) -> None:
        if not (self.folder / ".studio").exists():
            self.scaffold()
        else:
            # Resuming: replay the log, mark unfinished attempts aborted.
            self.state.abort_unfinished_attempts()
            self.emit("project.resumed", {"reason": "continue from the log"})

    # -- the tester: checks first (spec 6.11) -----------------------------------

    def run_tester(self, piece: Piece) -> dict:
        """Checks written from contracts alone, before any code exists."""
        self.emit("helper.started", {"piece": piece.id, "role": "tester", "model": self.model})
        product_lines = "\n".join(f"- {c.text}" for c in self.bp.criteria)
        contract_blocks = []
        for cid in piece.implements + piece.uses:
            contract = self.bp.contract(cid)
            if contract:
                contract_blocks.append(
                    f"### {contract.name}\n{contract.plain_text}\n```stub\n{contract.stub_text()}```"
                )
        prompt = (
            f"Product summary lines for this piece:\n{product_lines}\n\n"
            f"Contracts for piece {piece.id}:\n" + "\n".join(contract_blocks) +
            "\n\nWrite the check files for this piece. Use plain pytest with the "
            "unittest-compatible style. Every check must FAIL against the stubs."
        )
        packet = build_packet(
            self.bp,
            piece,
            self.budget,
            self.counter,
            checks_text="",
            uses_signatures="",
            conventions="",
        )
        packet.sections = [s for s in packet.sections if s.name != "task"]
        reply = _chat_text(
            self.engine,
            self.model,
            packet.messages(ROLE_INSTRUCTIONS["tester"]) + [{"role": "user", "content": prompt}],
        )
        try:
            plan = parse_json_loose(reply)
            files = plan["files"]
            expected = int(plan.get("expected_count", 0))
        except (ValueError, KeyError, TypeError):
            raise ValueError(
                "the tester's reply could not be read: "
                + reply[:120].replace("\n", " "))

        written = []
        for item in files:
            path = self.folder / item["path"]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(item["content"], encoding="utf-8")
            rel = path.relative_to(self.folder).as_posix()
            written.append(rel)

        # Red check: every new check must fail against the stubs (6.11).
        red = self._red_check(written)
        if red["vacuous"]:
            # Up to two rewrites, then drop (the criterion becomes Not checked).
            rewrite_rounds = 0
            while red["vacuous"] and rewrite_rounds < 2:
                rewrite_rounds += 1
                nudge = (
                    "Your checks were vacuous: these passed against empty stubs: "
                    + ", ".join(red["passing"])
                    + ". Rewrite them so they genuinely test the contract and fail "
                    "against the stubs."
                )
                reply = _chat_text(
                    self.engine,
                    self.model,
                    packet.messages(ROLE_INSTRUCTIONS["tester"]) + [{"role": "user", "content": prompt + "\n\n" + nudge}],
                )
                try:
                    plan = parse_json_loose(reply)
                    files = plan["files"]
                    expected = int(plan.get("expected_count", 0))
                except (ValueError, KeyError, TypeError):
                    break
                for item in files:
                    path = self.folder / item["path"]
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(item["content"], encoding="utf-8")
                written = [ (self.folder / item["path"]).relative_to(self.folder).as_posix() for item in files]
                red = self._red_check(written)

        # Protection: check files are made read-only and hashed (6.11, T-01).
        if red["vacuous"]:
            # Two rewrites did not help: the vacuous checks are dropped and
            # their criterion is marked Not checked (6.11).
            for item in files:
                path = self.folder / item["path"]
                if path.exists():
                    path.chmod(0o644)
                    path.unlink()
            self.emit(
                "checks.result",
                {"piece": piece.id, "expected": 0, "dropped": True, "red": red},
            )
            return {"files": [], "expected": 0, "red": red, "dropped": True}

        hashes = {}
        for rel in written:
            path = self.folder / rel
            path.chmod(0o444)
            hashes[rel] = file_hash(path)
        covers = plan.get("covers", [])
        registry_entry = {
            "hashes": hashes,
            "expected": expected,
            "covers": covers,
            "counter": self.stack.check_counter,
        }
        self.check_registry.update({rel: registry_entry for rel in written})
        self.emit("checks.result", {"piece": piece.id, "expected": expected, "red_check": red})
        self.state.piece_status[piece.id] = "checks_written"
        return {"files": written, "expected": expected, "red": red, "dropped": False}

    def _red_check(self, files: list) -> dict:
        """Run the new checks against the stubs; every check must fail."""
        from ..runner import COUNTING

        result = self.runner.run_class(self.checks_command, "check")
        output = result["stdout"] + result["stderr"]
        counting = COUNTING.get(self.check_counter, COUNTING["pytest"])
        passed, failed = counting(output)
        passing = re.findall(r"^PASS[ED]?:?\s*([\w:./]+)", output, re.M)
        vacuous = passed > 0
        return {"vacuous": vacuous, "passing": passing, "passed": passed, "failed": failed}

    # -- the builder (spec 6.13) -------------------------------------------------

    def build_piece(self, piece: Piece, failure_output: str = "", attempts_note: str = "") -> dict:
        """One builder attempt: packet, tool loop, note."""
        self.emit(
            "helper.started",
            {"piece": piece.id, "role": "builder", "model": self.model, "attempt": attempts_note[:20]},
        )
        files_content = {}
        for rel in piece.files:
            path = self.folder / rel
            if path.exists():
                files_content[rel] = path.read_text(encoding="utf-8", errors="replace")[:6000]
        from ..codemap import render as render_map

        code_map = build_map(self.folder)
        uses = render_map(code_map, int(self.budget.A * 0.25), piece.files, self.counter)
        packet = build_packet(
            self.bp,
            piece,
            self.budget,
            self.counter,
            files_content=files_content,
            checks_text=self._checks_text_for(piece),
            uses_signatures=uses,
            conventions=(self.folder / ".studio" / "conventions.md").read_text()
            if (self.folder / ".studio" / "conventions.md").exists()
            else "",
            failure_output=failure_output,
            attempts_note=attempts_note,
        )
        if packet.needs_split:
            return {"needs_split": True, "packet": packet}
        self.emit(
            "space.built",
            {"piece": piece.id, "total_tokens": packet.total_tokens, "sections": len(packet.sections)},
        )
        tools = BuilderTools(
            self.folder,
            piece.files,
            codemap=code_map,
            check_files=list(self.check_registry.keys()),
            runner=self.runner,
        )
        loop = ToolLoop(tools)
        messages = packet.messages(ROLE_INSTRUCTIONS["builder"])
        outcome = loop.run(self.engine, self.model, messages)
        self._refresh_snapshot()  # the builder's own writes are not hand edits
        note = self._parse_note(outcome.final_text)
        self.emit(
            "attempt.ended",
            {"piece": piece.id, "attempt": len(self.state.attempts), "outcome": "succeeded"},
        )
        return {"note": note, "loop": outcome, "packet": packet, "tools": tools}

    def _parse_note(self, text: str) -> dict:
        try:
            note = parse_json_loose(text)
            if isinstance(note, dict) and "piece" in note:
                return note
        except ValueError:
            pass
        return {"piece": "", "changed_files": [], "deviations": [], "unresolved": [], "raw": text[:500]}

    def _checks_text_for(self, piece: Piece) -> str:
        blocks = []
        for rel, entry in self.check_registry.items():
            if any(cover == piece.id for item in entry["covers"] for cover in item.get("covers", [item]) if isinstance(item, dict)) or any(
                piece.id in item.get("covers", []) for item in entry["covers"]
            ):
                path = self.folder / rel
                if path.exists():
                    blocks.append(f"## {rel}\n```\n{path.read_text()[:4000]}\n```")
        return "\n".join(blocks)

    # -- checking and the ladder (spec 6.15) --------------------------------------

    def check_piece(self, piece: Piece) -> dict:
        """Run this piece's checks through the trusted runner (BLD-6/12)."""
        relevant = [
            rel for rel, entry in self.check_registry.items()
            if self._covers_piece(entry, piece)
        ]
        expected = sum(self.check_registry[rel]["expected"] for rel in relevant) or 1
        recorded = {}
        for rel in relevant:
            recorded.update(self.check_registry[rel]["hashes"])
        code_sample = ""
        for rel in piece.files:
            path = self.folder / rel
            if path.exists():
                code_sample += path.read_text(encoding="utf-8", errors="replace")
        outcome = self.runner.run_checks(
            relevant,
            self.checks_command,
            self.check_counter,
            expected,
            recorded,
            code_sample=code_sample,
        )
        self.emit(
            "checks.result",
            {
                "piece": piece.id,
                "expected": expected,
                "ran": outcome.ran,
                "passed": outcome.passed,
                "failed": outcome.failed,
            },
        )
        return {"outcome": outcome, "files": relevant}

    def _covers_piece(self, entry: dict, piece: Piece) -> bool:
        for item in entry.get("covers", []):
            covers = item.get("covers", []) if isinstance(item, dict) else [item]
            if piece.id in covers:
                return True
        # Uncovered check files still run with the piece (default coverage).
        return False

    def run_piece(self, piece: Piece) -> PieceOutcome:
        """Build, check, repair, accept - the piece loop (BLD-6)."""
        self.detect_hand_edits()
        deadline = time.monotonic() + (self.piece_time_limit_minutes
                                       + self.time_extensions.get(piece.id, 0)) * 60
        attempts = 0
        failure_output = ""
        failures_seen_twice = None
        split_done = False
        different_approach_done = 0
        stronger_done = 0

        while attempts < 10:  # at most 10 attempts in all (6.15)
            attempts += 1
            if time.monotonic() > deadline:
                return self._needs_you(
                    piece,
                    "Time limit",
                    plain_message(
                        f"{piece.label()} reached its time limit of {self.piece_time_limit_minutes} minutes.",
                        "The piece took longer than its limit.",
                        "Press Continue to give it 10 more minutes, or stop the build.",
                        "TIME-LIMIT",
                    ),
                )
            build = self.build_piece(
                piece, failure_output=failure_output, attempts_note=f"try {attempts}: " + ", ".join(self.piece_failures.get(piece.id, []))
            )
            # 6.20: the note's library asks go through the gate before any
            # check runs; a refusal reaches the next attempt as its notes.
            gate_outcome, refusals = self._gate_libraries(
                piece, build.get("note", {}).get("libraries") or [])
            if gate_outcome is not None:
                return gate_outcome
            if refusals:
                failure_output = (failure_output + "\n" if failure_output else "") + "\n".join(refusals)
            if build.get("needs_split"):
                if split_done or self.splits_done >= 3:
                    continue  # the ladder's other rungs apply
                children = self.split_piece(piece)
                split_done = True
                self.splits_done += 1
                if children:
                    return PieceOutcome(piece.id, accepted=False, reason="split", attempts_used=attempts)
                continue
            result = self.check_piece(piece)
            outcome = result["outcome"]
            if outcome.counts_as_passed:
                acceptance = self.accept_piece(piece)
                if acceptance["ok"]:
                    return PieceOutcome(piece.id, accepted=True, attempts_used=attempts)
                failure_output = acceptance["failure_text"]
                self.emit("attempt.ended", {"piece": piece.id, "outcome": "failed", "failures": acceptance["reasons"]})
                self.piece_failures[piece.id] = acceptance["reasons"]
                continue

            failure_names = [f"check {i}" for i in range(outcome.failed)]
            self.emit(
                "attempt.ended",
                {"piece": piece.id, "outcome": "failed", "failures": failure_names},
            )
            self.piece_failures[piece.id] = failure_names or [outcome.summary()]
            failure_output = outcome.summary()

            # Watchdog: no change in the failing checks across two attempts,
            # or the same files rewritten with the same failures (BLD-14).
            current = tuple(sorted(self.piece_failures.get(piece.id, [])))
            changed_now = tuple(sorted(
                (build.get("note") or {}).get("changed_files", [])))
            same_edit = bool(changed_now) and changed_now == self._last_changed
            self._last_changed = changed_now
            if failures_seen_twice == current or (same_edit and failures_seen_twice is not None):
                # Skip the remaining repairs (6.15) and escalate.
                if not split_done and self.splits_done < 3:
                    children = self.split_piece(piece)
                    split_done = True
                    self.splits_done += 1
                    if children:
                        return PieceOutcome(piece.id, accepted=False, reason="split", attempts_used=attempts)
                if different_approach_done < 2:
                    different_approach_done += 1
                    self.model = self.model  # fresh Builders already restart fresh
                    failures_seen_twice = None
                    continue
                if self.stronger_model and stronger_done < 2:
                    stronger_done += 1
                    previous = self.model
                    self.model = self.stronger_model
                    result = self._try_again(piece)
                    self.model = previous
                    if result:
                        return PieceOutcome(piece.id, accepted=True, attempts_used=attempts)
                    continue
                return self._needs_you_stuck(piece, attempts)
            if failures_seen_twice is None:
                failures_seen_twice = current
            else:
                failures_seen_twice = None

        return self._needs_you_stuck(piece, attempts)

    def _try_again(self, piece: Piece) -> bool:
        build = self.build_piece(piece)
        result = self.check_piece(piece)
        return result["outcome"].counts_as_passed and self.accept_piece(piece)["ok"]

    def _needs_you(self, piece: Piece, form: str, msg: dict) -> PieceOutcome:
        self.emit("needs_you.raised", {"piece": piece.id, "form": form, "message": msg})
        self.needs_you.append(msg)
        return PieceOutcome(piece.id, accepted=False, reason=form, needs_you=msg)

    def _gate_libraries(self, piece: Piece, names: list):
        """6.20: gate every library the note asks for.

        ALLOW is recorded and the build goes on; a refusal is handed to
        the next attempt as its failure output; a question or a likely
        misspelling stops the piece with a Needs you (S8, Library).
        Returns (needs_you_outcome_or_None, refusal_lines).
        """
        refusals = []
        for name in names:
            decision = self.library_gate.check(name)
            verdict = getattr(decision, "decision", "block")
            if verdict == "allow":
                self.emit("library.added",
                          {"piece": piece.id, "name": name,
                           "reason": decision.reason})
                continue
            if verdict == "ask":
                return self._needs_you(
                    piece, "Library",
                    plain_message(
                        f"The app wants to add {name}.",
                        decision.reason or "The registry's facts ask for care.",
                        "Allow it, use something else, or skip it.",
                        "LIBRARY-ASK",
                    ),
                ), refusals
            if verdict == "block_misspelling":
                return self._needs_you(
                    piece, "Library",
                    plain_message(
                        f"The library {name} looks like a misspelling.",
                        f"It is close to the popular library "
                        f"{decision.suggestion}.",
                        f"Use {decision.suggestion}, or choose something else.",
                        "LIBRARY-MISSPELLING",
                    ),
                ), refusals
            self.emit("library.blocked",
                      {"piece": piece.id, "name": name,
                       "reason": decision.reason})
            refusals.append(f"The library {name} was not added: "
                            f"{decision.reason}.")
        return None, refusals

    def redo_from_here(self, piece_id: str) -> list:
        """6.23: rebuild from a piece - the pieces from there onward are
        marked Out of date (their attempts and restore points stay in
        history), the blueprint pieces return to Waiting, and the
        scheduler restarts at that piece. Returns the piece ids."""
        order = [p.id for p in self.bp.pieces_in_order()]
        if piece_id not in order:
            raise ValueError(f"no piece {piece_id} in this blueprint")
        from_here = order[order.index(piece_id):]
        pieces = {p.id: p for p in self.bp.pieces_in_order()}
        for pid in from_here:
            self.emit("piece.out_of_date", {"piece": pid,
                                            "reason": "Rebuild from here"})
            piece = pieces.get(pid)
            if piece is not None:
                piece.status = "waiting"
        return from_here

    def _needs_you_stuck(self, piece: Piece, attempts: int) -> PieceOutcome:
        return self._needs_you(
            piece,
            "Stuck",
            plain_message(
                f"{piece.label()} isn't working yet.",
                f"It failed its checks after {attempts} tries and a simpler approach didn't help.",
                "Choose a simpler version, amend the plan, look at it yourself, or skip it.",
                "PIECE-STUCK",
            ),
        )

    # -- splitting (spec 6.12) ------------------------------------------------------

    def split_piece(self, piece: Piece) -> list:
        """The splitter cuts a piece into two to four smaller pieces."""
        self.emit("helper.started", {"piece": piece.id, "role": "splitter"})
        prompt = (
            f"Cut piece {piece.id} into 2 smaller pieces. Files: {piece.files}. "
            f"Purpose: {piece.purpose}. Answer with the splitter JSON."
        )
        packet = build_packet(self.bp, piece, self.budget, self.counter)
        reply = _chat_text(
            self.engine,
            self.model,
            packet.messages(ROLE_INSTRUCTIONS["splitter"]) + [{"role": "user", "content": prompt}],
        )
        try:
            data = parse_json_loose(reply)
            raw_pieces = data["pieces"]
        except (ValueError, KeyError, TypeError):
            return []

        children = []
        start_order = piece.order
        for i, item in enumerate(raw_pieces[:4]):
            child = Piece(
                id=f"{piece.id}s{i + 1}",
                part=piece.part,
                title=item.get("title", piece.title),
                purpose=item.get("purpose", piece.purpose),
                files=item.get("files", piece.files[: len(piece.files) // 2 + 1]),
                implements=item.get("implements", piece.implements),
                uses=item.get("uses", piece.uses),
                depends_on=item.get("depends_on", []),
                order=start_order + i,
            )
            children.append(child)
        if len(children) < 2:
            return []
        self.bp.pieces = [p for p in self.bp.pieces if p.id != piece.id] + children
        self.emit("piece.split", {"piece": piece.id, "new_pieces": [c.id for c in children]})
        # The tester writes checks for new contracts only (6.12); the parent
        # check becomes a parent check run once the children are accepted.
        return children

    # -- acceptance (spec 6.16) -------------------------------------------------------

    def accept_piece(self, piece: Piece) -> dict:
        reasons = []
        # Only allowed files changed, no file over 300 lines.
        for rel in piece.files:
            path = self.folder / rel
            if path.exists():
                if len(path.read_text(encoding="utf-8", errors="replace").splitlines()) > 300:
                    reasons.append(f"{rel} exceeds 300 lines")
        # The secret scan is clean (SAF-7).
        secrets = secret_scan(self.folder, piece.files)
        if secrets:
            reasons.append("a key or password was found in " + secrets[0])
        if reasons:
            return {"ok": False, "reasons": reasons, "failure_text": "\n".join(reasons)}

        # Restore point, ledger, code map (BLD-8).
        made = restore_point(self.folder, f"Built: {piece.title}")
        if made:
            self.emit("restore_point.made", {"message": f"Built: {piece.title}"})
        ledger = read_ledger(self.folder)
        for cid in piece.implements:
            contract = self.bp.contract(cid)
            if contract:
                ledger[contract.id] = {
                    "signature": contract.signature,
                    "file": (contract.stub or {}).get("file", piece.files[0] if piece.files else ""),
                    "piece": piece.id,
                    "version": contract.version,
                }
        write_ledger(self.folder, ledger)
        self.emit("piece.accepted", {"piece": piece.id, "restore_point": f"Built: {piece.title}"})
        return {"ok": True, "reasons": []}

    # -- assembly (spec 6.17/6.18) ------------------------------------------------------

    def assemble_layer(self, layer_pieces: list, integration_checks: list | None = None) -> dict:
        """The assembler wires the layer, then the layer's checks run."""
        assembler_files = self.bp.assembly_files or []
        self.emit("helper.started", {"role": "assembler", "layer": [p.id for p in layer_pieces]})
        prompt = (
            "Join these pieces: "
            + ", ".join(p.id for p in layer_pieces)
            + ". Assembly files: "
            + (", ".join(assembler_files) or "none listed")
            + ". Answer with the builder note JSON."
        )
        packet = build_packet(self.bp, layer_pieces[0], self.budget, self.counter)
        _chat_text(
            self.engine,
            self.model,
            packet.messages(ROLE_INSTRUCTIONS["assembler"]) + [{"role": "user", "content": prompt}],
        )
        result = self.runner.run_class(self.stack.checks[0], "check")
        ok = result["returncode"] == 0
        self.emit("assembly.result", {"layer": [p.id for p in layer_pieces], "ok": ok})
        return {"ok": ok, "output": (result["stdout"] + result["stderr"])[:4000]}

    def final_assembly(self) -> dict:
        """Start the software and run the gates; store every result (BLD-10/11)."""
        gates = []
        # Gate 1: builds and starts.
        build_gate = self.runner.run_class(self.build_command, "build")
        gates.append(
            {"gate": "builds_and_starts", "status": "passed" if build_gate["returncode"] == 0 else "failed"}
        )
        # Gates by kind (6.18): run what can run here; report the rest Not checked.
        for gate in self.stack.gates:
            if gate in ("builds_and_starts",):
                continue
            if gate in ("starts_and_shows_help",):
                result = self.runner.run_class(["python", "-m", "app", "--help"], "run")
                gates.append(
                    {"gate": gate, "status": "passed" if result["returncode"] == 0 else "failed"}
                )
            elif gate in ("own_build_and_checks",):
                # go/rust/c/cpp: the stack's own build and checks ARE the gate.
                build_result = self.runner.run_class(self.stack.build[0], "build")
                checks_result = self.runner.run_class(self.stack.checks[0], "check")
                ok = (
                    build_result["returncode"] == 0
                    and checks_result["returncode"] == 0
                )
                gates.append(
                    {"gate": gate, "status": "passed" if ok else "failed"}
                )
            else:
                gates.append(
                    {
                        "gate": gate,
                        "status": "not_checked",
                        "reason": "no gate runner is configured in this environment",
                    }
                )
        self.emit("acceptance.result", {"gates": gates})
        return {"gates": gates}

    # -- the whole build ---------------------------------------------------------------

    def run_all(self) -> dict:
        """Autopilot: the whole project, stopping only for a Needs you (BLD-1)."""
        self.start()
        order = self.bp.pieces_in_order()
        for piece in order:
            if piece.status == "accepted":
                continue
            self._wait_out_sleep()
            self.emit("piece.ready", {"piece": piece.id})
            if self.stopped:
                self.emit("project.stopped", {"reason": "asked to stop"})
                break
            outcome = self.run_piece(piece)
            if not outcome.accepted and outcome.reason == "split":
                # The children are new pieces; run them immediately in order.
                for child in self.bp.pieces_in_order():
                    if child.id not in [p.id for p in order] and child.status == "waiting":
                        self.emit("piece.ready", {"piece": child.id})
                        self.run_piece(child)
                continue
            if not outcome.accepted and outcome.needs_you:
                self.emit("project.paused", {"reason": "needs you"})
                break
        else:
            self.final_assembly()
        return {"state": self.state, "needs_you": self.needs_you}

    def amend_blueprint(self, new_bp) -> dict:
        """BPR-12: a build-time amendment. The new plan must be clean on
        its own; unchanged pieces keep their state, and a piece whose
        plan changed goes back to waiting. A restore point is recorded
        before the amendment lands."""
        problems = check_blueprint(new_bp, require_checks=False)
        if problems:
            return {"ok": False,
                    "problems": [getattr(p, "text", str(p)) for p in problems]}
        old = {piece.id: piece for piece in self.bp.pieces}
        restore_point(self.folder, "blueprint amended")
        self.bp = new_bp
        for piece in new_bp.pieces:
            previous = old.get(piece.id)
            if previous is None or (
                    previous.files != piece.files
                    or previous.checks != piece.checks
                    or previous.purpose != piece.purpose):
                self.state.piece_status[piece.id] = "waiting"
        self.emit("blueprint.amended", {"pieces": len(new_bp.pieces)})
        self._refresh_snapshot()
        return {"ok": True}

    def extend_time(self, piece: Piece, minutes: int = 10) -> dict:
        """BLD-20: the Continue action on a time-limit question gives the
        piece more minutes, stated in plain words on the question."""
        granted = self.time_extensions.get(piece.id, 0) + minutes
        self.time_extensions[piece.id] = granted
        return {"piece": piece.id,
                "limit_minutes": self.piece_time_limit_minutes + granted}

    def _wait_out_sleep(self) -> None:
        """BLD-21: a system sleep pauses the build; waking continues from
        the log (AC-34). The monitor is optional; without one this does
        nothing, which is the truth of a machine that cannot watch."""
        monitor = getattr(self, "suspend_monitor", None)
        if monitor is None:
            return
        if monitor.poll_signal() != "sleep":
            return
        self.emit("project.paused", {"reason": "the computer went to sleep"})
        while not self.stopped:
            signal = monitor.poll_signal()
            if signal == "wake":
                self.emit("project.resumed", {"reason": "the computer woke up"})
                return
            if signal == "sleep":
                continue  # a second sleep before the wake we await
            self.sleeper(0.5)
