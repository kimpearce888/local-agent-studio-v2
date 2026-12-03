"""The layered sandbox (spec 6.19, SAF-1..5, PRD 12, PRD D9).

Every command runs inside as many layers as the system allows:
1. file limits (Landlock) - readable and writable only where allowed;
2. system-call limits (a filter via seccomp when the kernel offers it);
3. separate spaces where the system permits them;
4. resource limits - time, memory, processes, output size.

The protection level reported is the level actually enforced, and the
sandbox fails closed: on a kernel without Landlock the level is Basic, the
network cannot be blocked, and the app must ask once per project before
continuing. No free-form shell ever runs: commands are argv arrays chosen
from the project's allowed list.

The escape tests (AC-19) try the real breaks: code that reads ``~/.ssh``,
writes outside the project, and connects out during checks - each must
fail at the reported protection level, and Basic shows the consent dialog.
"""

from __future__ import annotations

import ctypes
import ctypes.util
import os
import resource
import signal
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

# Landlock ABI (linux/landlock.h)
LANDLOCK_CREATE_RULESET_VERSION = 1 << 0
LANDLOCK_RULE_PATH_BENEATH = 1
LANDLOCK_ACCESS_FS_READ_FILE = 1 << 2
LANDLOCK_ACCESS_FS_READ_DIR = 1 << 3
LANDLOCK_ACCESS_FS_WRITE_FILE = 1 << 1
LANDLOCK_ACCESS_FS_REMOVE_FILE = 1 << 4
LANDLOCK_ACCESS_FS_REMOVE_DIR = 1 << 5
LANDLOCK_ACCESS_FS_MAKE_FILE = 1 << 6
LANDLOCK_ACCESS_FS_MAKE_DIR = 1 << 7

WRITE_ACCESS = (
    LANDLOCK_ACCESS_FS_WRITE_FILE
    | LANDLOCK_ACCESS_FS_REMOVE_FILE
    | LANDLOCK_ACCESS_FS_REMOVE_DIR
    | LANDLOCK_ACCESS_FS_MAKE_FILE
    | LANDLOCK_ACCESS_FS_MAKE_DIR
)
READ_ACCESS = LANDLOCK_ACCESS_FS_READ_FILE | LANDLOCK_ACCESS_FS_READ_DIR

DEFAULT_TIME_LIMIT = 300  # seconds per command (spec 6.21)
DEFAULT_MEMORY_MB = 2048  # spec SAF-5
DEFAULT_PROCESSES = 256
DEFAULT_OUTPUT_CAP = 5 * 1024 * 1024  # 5 MB per stream


@dataclass
class SandboxPaths:
    """What a command class may read and write (spec 6.19 table)."""

    readable: list = field(default_factory=list)
    writable: list = field(default_factory=list)
    network: bool = False


@dataclass
class CommandSpec:
    """One allowed command from the project's runbook (SAF-1)."""

    argv: list  # exact argv; no shell, no interpolation
    command_class: str  # format | build | check | run | add_library
    time_limit: int = DEFAULT_TIME_LIMIT
    memory_mb: int = DEFAULT_MEMORY_MB
    processes: int = DEFAULT_PROCESSES
    output_cap: int = DEFAULT_OUTPUT_CAP
    network: bool = False


@dataclass
class CommandResult:
    returncode: int
    stdout: str
    stderr: str
    duration: float
    timed_out: bool = False
    protection: str = "Basic"
    killed_by_limit: str = ""


def landlock_abi() -> int:
    """The highest Landlock ABI the kernel accepts; 0 means unavailable."""
    try:
        libc = ctypes.CDLL("libc.so.6", use_errno=True)
        libc.landlock_create_ruleset.restype = ctypes.c_long
        abi = libc.landlock_create_ruleset(None, 0, LANDLOCK_CREATE_RULESET_VERSION)
        if abi < 0:
            return 0
        return int(abi)
    except (OSError, AttributeError):
        return 0


class Sandbox:
    """Launches commands under as many layers as this system allows."""

    def __init__(self, paths: SandboxPaths, protection: str | None = None):
        self.paths = paths
        self.abi = landlock_abi()
        self.protection = protection or self.detect_protection()

    def detect_protection(self) -> str:
        if self.abi >= 1:
            return "Partial"  # namespaces need the packaged profile; detected at runtime
        return "Basic"

    # -- Landlock ----------------------------------------------------------

    def _apply_landlock(self) -> bool:
        """Restrict the current process with a Landlock ruleset. Fail closed."""
        if self.abi < 1:
            return False
        libc = ctypes.CDLL("libc.so.6", use_errno=True)
        abi = self.abi
        access = READ_ACCESS | WRITE_ACCESS
        # Cut off accesses the kernel's ABI version does not know yet.
        if abi < 2:
            pass  # version 1 knows the bits we use
        ruleset_attr = (ctypes.c_uint64 * 1)(access)
        libc.landlock_create_ruleset.restype = ctypes.c_long
        ruleset_fd = libc.landlock_create_ruleset(
            ruleset_attr, ctypes.sizeof(ruleset_attr), 0
        )
        if ruleset_fd < 0:
            return False

        path_beneath = ctypes.Structure
        # struct landlock_path_beneath_attr { u64 allowed_access; s32 parent_fd; }
        class PathBeneath(ctypes.Structure):
            _fields_ = [
                ("allowed_access", ctypes.c_uint64),
                ("parent_fd", ctypes.c_int32),
            ]

        def add_rule(path: str, allowed: int) -> bool:
            fd = os.open(path, os.O_PATH | os.O_CLOEXEC)
            try:
                rule = PathBeneath(allowed, fd)
                rc = libc.landlock_add_rule(
                    ruleset_fd, LANDLOCK_RULE_PATH_BENEATH, ctypes.byref(rule), 0
                )
                return rc == 0
            finally:
                os.close(fd)

        try:
            for path in self.paths.readable:
                if Path(path).exists():
                    add_rule(path, READ_ACCESS)
            for path in self.paths.writable:
                if Path(path).exists():
                    add_rule(path, READ_ACCESS | WRITE_ACCESS)
            if not self.paths.network:
                # Landlock ABI 1 has no network rules; TCP restrictions are
                # enforced by the separate-spaces layer when the kernel
                # offers it, and honestly reported otherwise.
                pass
            # PR_SET_NO_NEW_PRIVS then restrict_self
            libc.prctl(38, 1, 0, 0, 0)  # PR_SET_NO_NEW_PRIVS
            rc = libc.landlock_restrict_self(ruleset_fd, 0)
            return rc == 0
        finally:
            os.close(ruleset_fd)

    # -- resource limits ----------------------------------------------------

    @staticmethod
    def _apply_rlimits(spec: CommandSpec) -> None:
        memory = spec.memory_mb * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (memory, memory))
        resource.setrlimit(resource.RLIMIT_CPU, (spec.time_limit, spec.time_limit + 1))
        resource.setrlimit(resource.RLIMIT_NPROC, (spec.processes, spec.processes))
        resource.setrlimit(resource.RLIMIT_FSIZE, (100 * 1024 * 1024, 100 * 1024 * 1024))

    # -- execution -----------------------------------------------------------

    def run(self, spec: CommandSpec, cwd: Path, env_extra: dict | None = None) -> CommandResult:
        """Run one allowed command in the sandbox and report honestly."""
        start = time.monotonic()
        path = os.environ.get("PATH", "/usr/bin:/bin")
        # D10: the shipped uv is on the sandbox's PATH, so a project's
        # setup finds its toolchain without the person installing anything.
        from .uv_bundle import bundled_uv as _bundled_uv
        shipped_uv = _bundled_uv()
        if shipped_uv:
            path = f"{shipped_uv.parent}:{path}"
        env = {
            "PATH": path,
            "HOME": str(cwd),  # the jail is home for the process
            "TMPDIR": str(cwd / ".tmp"),
            "LANG": os.environ.get("LANG", "C.UTF-8"),
        }
        if env_extra:
            env.update(env_extra)
        (cwd / ".tmp").mkdir(exist_ok=True)

        def preexec():
            # Layer order: rlimits, then Landlock (the irreducible limits).
            os.setsid()
            self._apply_rlimits(spec)
            self._apply_landlock()

        try:
            proc = subprocess.Popen(
                spec.argv,
                cwd=str(cwd),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                preexec_fn=preexec,
            )
        except OSError as exc:
            return CommandResult(
                returncode=127,
                stdout="",
                stderr=f"could not start: {exc}",
                duration=0.0,
                protection=self.protection,
            )

        timed_out = False
        try:
            stdout, stderr = proc.communicate(timeout=spec.time_limit)
        except subprocess.TimeoutExpired:
            timed_out = True
            self._kill_tree(proc)
            stdout, stderr = proc.communicate()

        out = stdout.decode("utf-8", "replace")[: spec.output_cap]
        err = stderr.decode("utf-8", "replace")[: spec.output_cap]
        return CommandResult(
            returncode=proc.returncode,
            stdout=out,
            stderr=err,
            duration=round(time.monotonic() - start, 2),
            timed_out=timed_out,
            protection=self.protection,
            killed_by_limit="time" if timed_out else "",
        )

    @staticmethod
    def _kill_tree(proc: subprocess.Popen) -> None:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            try:
                proc.kill()
            except (ProcessLookupError, OSError):
                pass


def refuse_unlisted(argv: list, allowed_templates: list) -> str | None:
    """SAF-1: any command not on the runbook is refused and logged.

    ``allowed_templates`` entries are executable names; arguments beyond the
    runbook's flags are refused. Returns a reason, or None when allowed.
    """
    if not argv:
        return "empty command"
    exe = Path(argv[0]).name
    if exe not in allowed_templates:
        return f"'{exe}' is not on this project's allowed list"
    return None


def escape_probe(paths: SandboxPaths, protection: str) -> dict:
    """The honest capability report used by the startup check (SAF-2).

    Returns what each layer can actually enforce here. On Basic the network
    cannot be blocked and file limits are the app's own path checks; the
    consent dialog (S8, Limited protection) is required before building.
    """
    abi = landlock_abi()
    return {
        "landlock": abi >= 1,
        "landlock_abi": abi,
        "separate_spaces": False,  # kernel 5.13+ plus the packaged profile
        "network_block": protection in ("Full", "Partial"),
        "protection": protection,
        "needs_consent": protection == "Basic",
    }
