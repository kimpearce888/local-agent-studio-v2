"""The download manager (ENG-6, ENG-7): model files onto this computer.

One model file at a time, into the models folder, through a .part file so
a pause or a dropped connection never leaves a half model pretending to
be whole. The hash is checked while the bytes arrive; a mismatch deletes
the file and asks in plain words. Disk space is checked before anything
starts, against the size the catalog promised. Progress is reported in
bytes and percent, never jargon.
"""

from __future__ import annotations

import hashlib
import shutil
from dataclasses import dataclass
from pathlib import Path

from .adapters import download as http
from .adapters.errors import ProviderError
from .words import message as plain_message

SAFETY_MARGIN_GB = 1.0


@dataclass
class DownloadTask:
    entry_id: str
    url: str
    dest: Path
    expected_sha256: str
    expected_size: int | None = None

    def part_path(self) -> Path:
        return self.dest.with_suffix(self.dest.suffix + ".part")


class DownloadManager:
    """Starts, pauses, resumes and verifies one download at a time."""

    def __init__(self, models_dir: Path, streamer=http.stream_to_file,
                 head=http.content_length, disk_usage=shutil.disk_usage,
                 pause_when=None, clock=None):
        self.models_dir = Path(models_dir)
        self.streamer = streamer
        self.head = head
        self.disk_usage = disk_usage
        self.pause_when = pause_when  # callable(bytes_done, total) -> bool
        self.active: DownloadTask | None = None
        self._stop = False
        self.progress_last = (0, None)

    # -- bookkeeping -----------------------------------------------------------

    def pause(self) -> None:
        """Request a pause: it takes effect now (mid-stream) or at the
        start of the next download, whichever comes first."""
        self._stop = True
        self._pause_requested = True

    def clear_part(self, task: DownloadTask) -> None:
        task.part_path().unlink(missing_ok=True)

    def _check_space(self, task: DownloadTask, size: int) -> dict | None:
        needed = size + int(SAFETY_MARGIN_GB * 1024**3)
        free = self.disk_usage(self.models_dir).free
        if free < needed:
            have = round(free / 1024**3, 1)
            want = round(size / 1024**3, 1)
            return plain_message(
                "There isn't room on this computer for the model.",
                f"The model needs {want} GB, but only {have} GB is free.",
                "Free up space, or choose a smaller model.",
                "DL-NO-SPACE",
            )
        return None

    # -- the flow ----------------------------------------------------------------

    def download(self, task: DownloadTask, chunk_size: int = http.CHUNK_SIZE) -> dict:
        """Run the download to completion, or stop honestly along the way.

        A paused download returns {"ok": False, "paused": True} and keeps
        its part file; the next call resumes from there.
        """
        # A pause requested between runs takes effect at the start of this one.
        self._stop = getattr(self, "_pause_requested", False)
        self._pause_requested = False
        self.active = task
        self.models_dir.mkdir(parents=True, exist_ok=True)
        part = task.part_path()

        size = None
        promised = task.expected_size
        advertised = None
        try:
            advertised = self.head(task.url)
        except ProviderError:
            advertised = None  # the streamer reports the real trouble honestly
        if advertised is not None and promised is not None and advertised != promised:
            return {
                "ok": False,
                "message": plain_message(
                    "The model's size doesn't match the catalog.",
                    f"Expected {promised} bytes, the source says {advertised}.",
                    "Refresh the catalog, or pick the model again.",
                    "DL-SIZE-MISMATCH",
                ),
            }
        size = advertised or promised
        if size is None:
            return {
                "ok": False,
                "message": plain_message(
                    "The source did not say how big the model is.",
                    "The catalog entry has no size and the server offered none.",
                    "Check the model's catalog entry, or try again later.",
                    "DL-SIZE-UNKNOWN",
                ),
            }

        no_room = self._check_space(task, size)
        if no_room:
            return {"ok": False, "message": no_room}

        start_byte = part.stat().st_size if part.exists() else 0

        def record(done, total):
            self.progress_last = (done, total)
            if self.pause_when is not None and self.pause_when(done, total):
                self._stop = True

        try:
            result = self.streamer(
                task.url, part, start_byte=start_byte, chunk_size=chunk_size,
                progress=record, should_stop=lambda: self._stop,
            )
        except ProviderError as exc:
            return {"ok": False, "paused": False, "message": exc.message(name=task.entry_id)}

        if result.get("paused"):
            return {
                "ok": False,
                "paused": True,
                "bytes_done": result["bytes_done"],
                "total": result["total"],
                "message": plain_message(
                    "The download paused.",
                    f"{result['bytes_done']} of {result['total']} bytes arrived.",
                    "Press Download again to continue where it stopped.",
                    "DL-PAUSED",
                ),
            }

        # Whole-file verification (covers resumed downloads too, simply).
        sha = hashlib.sha256(part.read_bytes()).hexdigest()
        if sha != task.expected_sha256:
            part.unlink(missing_ok=True)
            return {
                "ok": False,
                "message": plain_message(
                    "The downloaded model doesn't match its fingerprint.",
                    "The file was deleted so nothing half-right is kept.",
                    "Press Download again; if it repeats, the source may be wrong - tell the catalog.",
                    "DL-CHECKSUM",
                ),
            }
        dest = task.dest
        part.replace(dest)
        return {"ok": True, "path": dest, "bytes": result["bytes_done"],
                "message": plain_message(
                    "The model is ready.",
                    f"{dest.name} is in the models folder.",
                    "Press Start to use it.",
                    "DL-DONE",
                )}
