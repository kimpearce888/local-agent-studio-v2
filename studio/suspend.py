"""The system-sleep watcher (BLD-21, AC-34): when the computer sleeps
during a piece, the build pauses; when it wakes, the build continues from
the log without failing.

The watcher listens to logind's PrepareForSleep signal through ``gdbus
monitor`` (a system tool, spawned by argv - no daemon, no library). The
build loop calls ``poll_signal()`` between pieces and at each attempt
boundary; a sleep signal pauses exactly like the Pause button, and the
wake signal continues exactly like Continue. On systems without logind
(the build sandbox, containers) the watcher reports plainly that it sees
nothing - the build then never pauses for sleep, which is the truth of
that machine.
"""

from __future__ import annotations

import subprocess
import threading

GDBUS_ARGV = [
    "gdbus", "monitor",
    "--session",
    "--dest", "org.freedesktop.login1",
    "--object-path", "/org/freedesktop/login1",
]

SLEEP_MARK = "PrepareForSleep (true)"
WAKE_MARK = "PrepareForSleep (false)"


class SuspendMonitor:
    """Watches logind for sleep and wake; poll from the build loop."""

    def __init__(self, spawner=None, line_reader=None):
        self._spawner = spawner or subprocess.Popen
        self._line_reader = line_reader
        self._process = None
        self._stream = None
        self._thread = None
        self._signal = None  # "sleep" | "wake" | None
        self._stopped = False
        self.note = ""

    def start(self) -> bool:
        """Start watching. False when this system cannot watch (recorded)."""
        try:
            self._process = self._spawner(
                GDBUS_ARGV, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                text=True, bufsize=1,
            )
        except OSError as exc:
            self.note = f"sleep watching unavailable: {exc.__class__.__name__}"
            return False
        self._stream = self._process.stdout
        self._thread = threading.Thread(target=self._read_loop, daemon=True)
        self._thread.start()
        return True

    def _read_loop(self) -> None:
        for line in self._stream:
            if self._stopped:
                return
            line = line.strip()
            if SLEEP_MARK in line:
                self._signal = "sleep"
            elif WAKE_MARK in line:
                self._signal = "wake"

    def poll_signal(self):
        """Return and clear the newest signal: 'sleep', 'wake' or None."""
        signal, self._signal = self._signal, None
        return signal

    def stop(self) -> None:
        self._stopped = True
        if self._process is not None:
            self._process.terminate()
            try:
                self._process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self._process.kill()
            self._process = None
