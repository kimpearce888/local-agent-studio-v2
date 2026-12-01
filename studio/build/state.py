"""The build state machine, event-sourced (spec 7.4, PRD 15, BLD-18).

Every change is an event; resuming replays the log. Piece and project
states follow the spec's lists exactly, and an attempt that started but
did not end is marked aborted.
"""

from __future__ import annotations

from dataclasses import dataclass, field

PROJECT_STATES = (
    "up_next",
    "building",
    "paused",
    "done",
    "done_with_things_to_check",
    "failed",
    "stopped",
    "blocked",
)


@dataclass
class Attempt:
    piece: str
    attempt_no: int
    role: str
    outcome: str = ""  # succeeded | failed | aborted
    failures: list = field(default_factory=list)


@dataclass
class BuildState:
    """Derived from the event log by replay - the single source of truth."""

    project_state: str = "up_next"
    piece_status: dict = field(default_factory=dict)  # piece id -> status word
    attempts: list = field(default_factory=list)
    needs_you: list = field(default_factory=list)  # unanswered questions
    restore_points: list = field(default_factory=list)
    accepted: list = field(default_factory=list)
    split_pieces: dict = field(default_factory=dict)  # piece -> [children]
    out_of_date: list = field(default_factory=list)
    changed_by_you: list = field(default_factory=list)
    libraries: list = field(default_factory=list)  # gate verdicts (6.20)
    last_event_seq: int = 0

    # -- replay --------------------------------------------------------------

    def apply(self, kind: str, details: dict, seq: int = 0) -> None:
        self.last_event_seq = max(self.last_event_seq, seq)
        handler = getattr(self, f"_on_{kind.replace('.', '_')}", None)
        if handler:
            handler(details)

    @classmethod
    def replay(cls, events: list) -> "BuildState":
        state = cls()
        for event in events:
            state.apply(event.kind, event.details, event.seq)
        return state

    def _on_project_created(self, details):
        self.project_state = "building" if details.get("started") else self.project_state

    def _on_project_paused(self, details):
        self.project_state = "paused"

    def _on_project_resumed(self, details):
        self.project_state = "building"

    def _on_project_stopped(self, details):
        self.project_state = "stopped"
        for piece, status in list(self.piece_status.items()):
            if status not in ("accepted", "split"):
                self.piece_status[piece] = "stopped"

    def _on_project_done(self, details):
        self.project_state = details.get("chip", "done")

    def _on_project_failed(self, details):
        self.project_state = "failed"

    def _on_project_blocked(self, details):
        self.project_state = "blocked"

    def _on_piece_ready(self, details):
        piece = details.get("piece")
        if piece:
            self.piece_status.setdefault(piece, "waiting")

    def _on_helper_started(self, details):
        piece = details.get("piece")
        role = details.get("role", "builder")
        attempt = details.get("attempt", len(self.attempts) + 1)
        self.attempts.append(Attempt(piece, attempt, role))
        if piece:
            if role == "builder":
                self.piece_status[piece] = "building"
            elif role == "tester":
                self.piece_status[piece] = "checks_written"
            elif role == "assembler":
                self.piece_status.setdefault(piece, "building")

    def _on_attempt_ended(self, details):
        piece = details.get("piece")
        outcome = details.get("outcome", "aborted")
        if self.attempts:
            last = self.attempts[-1]
            last.outcome = outcome
            last.failures = details.get("failures", [])
        if piece and outcome == "failed":
            self.piece_status[piece] = "repairing"

    def _on_checks_result(self, details):
        pass  # outcomes are recorded on attempt.ended

    def _on_piece_accepted(self, details):
        piece = details.get("piece")
        if piece:
            self.piece_status[piece] = "accepted"
            self.accepted.append(piece)
        message = details.get("restore_point")
        if message:
            self.restore_points.append(message)

    def _on_piece_split(self, details):
        piece = details.get("piece")
        children = details.get("new_pieces", [])
        if piece:
            self.piece_status[piece] = "split"
            self.split_pieces[piece] = children

    def _on_piece_out_of_date(self, details):
        piece = details.get("piece")
        if piece:
            self.piece_status[piece] = "out_of_date"
            self.out_of_date.append(piece)

    def _on_library_added(self, details):
        self.libraries.append({"name": details.get("name", ""),
                               "status": "added",
                               "reason": details.get("reason", "")})

    def _on_library_blocked(self, details):
        self.libraries.append({"name": details.get("name", ""),
                               "status": "blocked",
                               "reason": details.get("reason", "")})

    def _on_piece_changed_by_you(self, details):
        piece = details.get("piece")
        if piece:
            self.piece_status[piece] = "changed_by_you"
            self.changed_by_you.append(piece)

    def _on_needs_you_raised(self, details):
        self.needs_you.append(details)
        piece = details.get("piece")
        if piece:
            self.piece_status[piece] = "needs_you"
        self.project_state = "building"  # questions pause, they do not fail

    def _on_needs_you_answered(self, details):
        form = details.get("form")
        for item in self.needs_you:
            if item.get("form") == form and not item.get("answered"):
                item["answered"] = details.get("answer")
                break

    def _on_restore_point_made(self, details):
        self.restore_points.append(details.get("message", ""))

    # -- queries --------------------------------------------------------------

    def unanswered(self) -> list:
        return [n for n in self.needs_you if not n.get("answered")]

    def progress(self, total_pieces: int) -> str:
        done = len(self.accepted)
        if total_pieces:
            return f"{done} of {total_pieces} pieces"
        return "no pieces yet"

    def abort_unfinished_attempts(self) -> int:
        """An attempt that started but did not end is marked aborted (6.22)."""
        marked = 0
        for attempt in self.attempts:
            if not attempt.outcome:
                attempt.outcome = "aborted"
                marked += 1
        return marked
