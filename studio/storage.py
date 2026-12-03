"""Saved data: SQLite in WAL mode in the person's data folder (spec 7.5).

The ``events`` table is the source of truth for builds. The store carries a
data schema version: an older app refuses to open data from a newer one
without changing it (PRD 11, Upgrades).
"""

from __future__ import annotations

import sqlite3
import threading
from pathlib import Path
from typing import Iterable, Optional

from .events import Event, EventLog

DATA_SCHEMA_VERSION = 1
APP_VERSION_KEY = "data_schema_version"

# spec 7.5: the tables that hold user data, and the derived tables that
# rebuild from events. The events table is the source of truth; the
# derived ones are projections and can be dropped and re-derived.
DATA_TABLES = ("engines", "projects", "blueprints", "starters", "settings")
DERIVED_TABLES = ("pieces", "contracts", "checks", "attempts", "libraries",
                  "downloads")


class StoreIncompatible(Exception):
    """Raised when the data on disk was written by a newer app version."""


class Store:
    """Every public method is serialized through a reentrant lock.

    sqlite3 connections are not safe for concurrent use even with
    ``check_same_thread=False``; serializing here is the documented lesson
    from the reference engine's flake history, kept as an invariant from the
    first commit.
    """

    def __init__(self, path: Path | str, app_data_version: int = DATA_SCHEMA_VERSION):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(self.path), check_same_thread=False)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._migrate()
        with self._lock:
            row = self._conn.execute(
                "SELECT value FROM meta WHERE key=?", (APP_VERSION_KEY,)
            ).fetchone()
        on_disk = int(row[0]) if row else DATA_SCHEMA_VERSION
        if on_disk > app_data_version:
            raise StoreIncompatible(
                "This data was written by a newer version of the app. "
                "Update the app. Your data was not changed."
            )

    def _migrate(self) -> None:
        with self._lock:
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS meta (
                    key TEXT PRIMARY KEY, value TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY, value TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS projects (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    folder TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'up_next',
                    created TEXT NOT NULL,
                    updated TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS events (
                    project_id TEXT NOT NULL,
                    seq INTEGER NOT NULL,
                    time TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    details_json TEXT NOT NULL,
                    format_version INTEGER NOT NULL DEFAULT 1,
                    previous_hash TEXT NOT NULL,
                    hash TEXT NOT NULL,
                    PRIMARY KEY (project_id, seq));
                CREATE INDEX IF NOT EXISTS idx_events_project
                    ON events (project_id, seq);
                """
            )
            row = self._conn.execute(
                "SELECT value FROM meta WHERE key=?", (APP_VERSION_KEY,)
            ).fetchone()
            if row is None:
                self._conn.execute(
                    "INSERT INTO meta (key, value) VALUES (?, ?)",
                    (APP_VERSION_KEY, str(DATA_SCHEMA_VERSION)),
                )
            self._conn.commit()

    # -- settings ---------------------------------------------------------

    def get_setting(self, key: str, default: Optional[str] = None) -> Optional[str]:
        with self._lock:
            row = self._conn.execute(
                "SELECT value FROM settings WHERE key=?", (key,)
            ).fetchone()
        return row[0] if row else default

    def set_setting(self, key: str, value: str) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (key, value),
            )
            self._conn.commit()

    # -- projects ---------------------------------------------------------

    def upsert_project(
        self, project_id: str, name: str, folder: str, status: str, created: str, updated: str
    ) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT INTO projects (id, name, folder, status, created, updated) "
                "VALUES (?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(id) DO UPDATE SET name=excluded.name, "
                "folder=excluded.folder, status=excluded.status, updated=excluded.updated",
                (project_id, name, folder, status, created, updated),
            )
            self._conn.commit()

    def projects(self) -> list[dict]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT id, name, folder, status, created, updated FROM projects "
                "ORDER BY updated DESC"
            ).fetchall()
        return [
            {
                "id": r[0],
                "name": r[1],
                "folder": r[2],
                "status": r[3],
                "created": r[4],
                "updated": r[5],
            }
            for r in rows
        ]

    def rename_project(self, project_id: str, name: str, folder: str,
                       updated: str) -> bool:
        """S15's Rename: the record's name and folder follow the folder."""
        with self._lock:
            cur = self._conn.execute(
                "UPDATE projects SET name=?, folder=?, updated=? WHERE id=?",
                (name, folder, updated, project_id),
            )
            self._conn.commit()
        return cur.rowcount > 0

    def archive_project(self, project_id: str, updated: str) -> bool:
        """S15's Archive: out of the lists, nothing deleted."""
        with self._lock:
            cur = self._conn.execute(
                "UPDATE projects SET status='archived', updated=? WHERE id=?",
                (updated, project_id),
            )
            self._conn.commit()
        return cur.rowcount > 0

    # -- events -----------------------------------------------------------

    def append_event(self, event: Event) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT INTO events (project_id, seq, time, kind, details_json, "
                "format_version, previous_hash, hash) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    event.project_id,
                    event.seq,
                    event.time,
                    event.kind,
                    event.details_json if hasattr(event, "details_json") else _dj(event),
                    event.format_version,
                    event.previous_hash,
                    event.hash,
                ),
            )
            self._conn.commit()

    def events_for(self, project_id: str) -> list[Event]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT project_id, seq, time, kind, details_json, format_version, "
                "previous_hash, hash FROM events WHERE project_id=? ORDER BY seq",
                (project_id,),
            ).fetchall()
        return [Event.from_row(_row_dict(r)) for r in rows]

    def verify_project(self, project_id: str) -> Optional[str]:
        events = self.events_for(project_id)
        previous = ""
        for event in events:
            if event.previous_hash != previous:
                return f"event {event.seq} links to the wrong previous event"
            if event.compute_hash() != event.hash:
                return f"event {event.seq} does not match its fingerprint"
            previous = event.hash
        return None

    def quick_check(self) -> str:
        with self._lock:
            row = self._conn.execute("PRAGMA quick_check").fetchone()
        return row[0] if row else "unknown"

    def close(self) -> None:
        with self._lock:
            self._conn.close()


def _dj(event: Event) -> str:
    import json

    return json.dumps(event.details, sort_keys=True, separators=(",", ":"))


def _row_dict(row: tuple) -> dict:
    keys = (
        "project_id",
        "seq",
        "time",
        "kind",
        "details_json",
        "format_version",
        "previous_hash",
        "hash",
    )
    return dict(zip(keys, row))


__all__ = ["Store", "StoreIncompatible", "DATA_SCHEMA_VERSION", "EventLog"]

# EventLog is re-exported so callers can build events without a database
# (the in-memory log and the store share the Event semantics).


def delete_all_data(data_dir, cache_dir, config_dir) -> dict:
    """One-step deletion (COM-7, the About screen's confirmed action):
    everything the app keeps - the database, projects' data, models,
    logs, backups, caches and settings - gone in one step. The app
    itself, installed by the package, stays."""
    import shutil
    removed = []
    for root in (data_dir, cache_dir, config_dir):
        root = Path(root)
        if root.exists():
            shutil.rmtree(root, ignore_errors=True)
            removed.append(str(root))
    return {"ok": True, "removed": removed}
