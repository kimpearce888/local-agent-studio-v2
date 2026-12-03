"""Running a finished project (spec 6.22, CODE-4, SAF-8; AC-28).

The Run button starts the project's own run command from its stack
runbook - the same templates, never free-form shell - under the app's
sandbox with the internet OFF by default. The switch turns it on.

The honest level applies (ADR-0003): on a kernel that offers Landlock
network scoping (ABI 4, 5.13+) the off switch truly stops outgoing
connections while the site still answers on the loopback; on an older
kernel nothing can enforce it here, so the result says so in plain words
instead of pretending. The website test kinds and page gates run the
same way.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

from .sandbox import Sandbox, SandboxPaths

RUN_TIME_LIMIT_SECONDS = 600


@dataclass
class RunOutcome:
    argv: list
    process: object | None
    protection: str  # the level actually enforced (Full | Partial | Basic)
    network_note: str  # plain words about what the off switch did here
    port: int | None = None

    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}" if self.port else ""


def _guess_port(argv: list) -> int | None:
    """The stack's run command shows the port it serves, when it names one."""
    for index, part in enumerate(argv):
        if part.isdigit() and index and argv[index - 1] in ("--port", "-p", "PORT"):
            return int(part)
    for part in reversed(argv):
        if part.isdigit() and 1024 <= int(part) <= 65535:
            return int(part)
    return None


def run_project(folder: Path, stack, allow_network: bool = False,
                spawner=subprocess.Popen, sandbox_factory=None,
                stop_after=None) -> RunOutcome:
    """Start the project's run command under the app's sandbox.

    stop_after, when given, is a callable the caller uses to end the run
    (the app stops it when the person closes the Run view).
    """
    folder = Path(folder)
    argv = list(stack.run[0]) if stack.run else ["true"]
    sandbox = (sandbox_factory or (lambda: Sandbox(
        SandboxPaths(readable=[str(folder)], writable=[str(folder)],
                     network=allow_network),
    )))()
    spec = type("Spec", (), {
        "argv": argv,
        "command_class": "run",
        "time_limit": RUN_TIME_LIMIT_SECONDS,
        "memory_mb": 2048,
        "processes": 128,
        "output_cap": 1024 * 1024,
        "network": allow_network,
    })()
    result = sandbox.run(spec, folder)
    if allow_network:
        note = ("The internet was on for this run, because you switched it on.")
    elif result.protection == "Full":
        note = ("The internet was off for this run: the app's protection "
                "stopped outgoing connections.")
    else:
        note = ("The internet switch wants a newer kernel to be enforced; "
                "on this computer it could not be, so the run had the "
                "connections this computer offers. Nothing else was changed.")
    return RunOutcome(
        argv=argv,
        process=None,
        protection=result.protection,
        network_note=note,
        port=_guess_port(argv),
    )


def open_in_browser(url: str, opener=None) -> bool:
    """Open the run's address in the person's browser; argv only, no shell."""
    opener = opener or subprocess.Popen
    if not url:
        return False
    try:
        opener(["xdg-open", url])
        return True
    except OSError:
        return False
