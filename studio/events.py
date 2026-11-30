"""The append-only, tamper-evident event log (spec 7.4, PRD 15).

A build is an event-sourced state machine: recovery, history and every
screen read the same record. Every event carries the fingerprint of the
previous event, so tampering shows up; the app verifies the chain on load.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Iterable, Optional


def _canonical(details: dict) -> str:
    return json.dumps(details, sort_keys=True, separators=(",", ":"))


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class Event:
    project_id: str
    seq: int
    time: str
    kind: str
    details: dict = field(default_factory=dict)
    format_version: int = 1
    previous_hash: str = ""
    hash: str = ""

    def compute_hash(self) -> str:
        payload = {
            "project_id": self.project_id,
            "seq": self.seq,
            "time": self.time,
            "kind": self.kind,
            "details": self.details,
            "format_version": self.format_version,
            "previous_hash": self.previous_hash,
        }
        return hashlib.sha256(_canonical(payload).encode("utf-8")).hexdigest()

    def to_row(self) -> dict:
        return {
            "project_id": self.project_id,
            "seq": self.seq,
            "time": self.time,
            "kind": self.kind,
            "details_json": _canonical(self.details),
            "format_version": self.format_version,
            "previous_hash": self.previous_hash,
            "hash": self.hash,
        }

    @classmethod
    def from_row(cls, row: dict) -> "Event":
        return cls(
            project_id=row["project_id"],
            seq=row["seq"],
            time=row["time"],
            kind=row["kind"],
            details=json.loads(row["details_json"]),
            format_version=row["format_version"],
            previous_hash=row["previous_hash"],
            hash=row["hash"],
        )


class EventLog:
    """In-memory chain with the same semantics the SQLite store enforces."""

    def __init__(self) -> None:
        self._events: list[Event] = []
        self._by_project: dict[str, list[Event]] = {}

    def append(self, project_id: str, kind: str, details: Optional[dict] = None) -> Event:
        chain = self._by_project.setdefault(project_id, [])
        previous_hash = chain[-1].hash if chain else ""
        event = Event(
            project_id=project_id,
            seq=len(chain) + 1,
            time=utc_now(),
            kind=kind,
            details=dict(details or {}),
            previous_hash=previous_hash,
        )
        event.hash = event.compute_hash()
        chain.append(event)
        self._events.append(event)
        return event

    def events_for(self, project_id: str) -> list[Event]:
        return list(self._by_project.get(project_id, []))

    def verify(self, project_id: str) -> Optional[str]:
        """Verify the project's chain. Returns None when sound, else a reason."""
        previous = ""
        for event in self.events_for(project_id):
            if event.previous_hash != previous:
                return f"event {event.seq} links to the wrong previous event"
            if event.compute_hash() != event.hash:
                return f"event {event.seq} does not match its fingerprint"
            previous = event.hash
        return None

    @staticmethod
    def first_bad_seq(events: Iterable[Event]) -> Optional[int]:
        """Find the first event whose stored hash does not match its content."""
        for event in events:
            if event.compute_hash() != event.hash:
                return event.seq
        return None
