"""The computer check (spec 6.1, ENG-2, ENG-4, ENG-15; D12's tier caps
16K/24K/32K live here - benchmark confirmation pending).

Reads memory, graphics, disk, processor and tools, tests which safety
features the system offers, and produces one computer summary with a tier
and the working-space cap. All system reads are injectable so the check is
testable on any machine.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import re
from dataclasses import dataclass, field
from pathlib import Path

from .uv_bundle import bundled_uv

# Tier thresholds (spec 6.1, defaults to confirm on the benchmark).
LITE_USABLE_GB = 6.0
PLUS_USABLE_GB = 14.0
CAPS_BY_TIER = {"Lite": 16_000, "Standard": 24_000, "Plus": 32_000}

TOOL_CHECKS = (
    # (name, executable, version flag)
    ("Python", "python3", "--version"),
    ("uv", "uv", "--version"),
    ("Node.js", "node", "--version"),
    ("npm", "npm", "--version"),
    ("Go", "go", "version"),
    ("Rust", "rustc", "--version"),
    ("Cargo", "cargo", "--version"),
    ("C compiler", "cc", "--version"),
    ("C++ compiler", "c++", "--version"),
    ("git", "git", "--version"),
)

LANDLOCK_KERNEL_FLOOR = (5, 13)  # ABI 1 landed in 5.13


@dataclass
class ComputerSummary:
    memory_total_gb: float = 0.0
    memory_available_gb: float = 0.0
    graphics_name: str = "no graphics card found"
    graphics_memory_gb: float = 0.0
    graphics_is_integrated: bool = False
    disk_free_gb: float = 0.0
    cpu_arch: str = ""
    cpu_threads: int = 0
    tools_found: list = field(default_factory=list)
    tools_missing: list = field(default_factory=list)
    landlock_version: int = 0
    seccomp_ok: bool = False
    namespaces_ok: bool = False
    protection: str = "Basic"  # Full | Partial | Basic
    test_load_wps: float = 0.0  # words per second from the test load
    usable_gb: float = 0.0
    tier: str = "Lite"
    working_space_cap: int = 16_000
    cache_bits: int = 16  # 16 by default, 8 when memory is tight, never 4

    def verdict(self) -> str:
        if self.tier == "Plus":
            return "Your computer works well with this app."
        if self.tier == "Standard":
            return "Your computer can build small projects, but slowly."
        return "Your computer is below what we recommend. We can still try a small setup."

    def protection_line(self) -> str:
        lines = {
            "Full": "Full protection: your files stay in the project while software runs.",
            "Partial": "Partial protection: files are watched, but your system could watch them closer.",
            "Basic": "Basic protection: the app asks before anything leaves the project.",
        }
        return lines[self.protection]


# --- system readers (each injectable) -------------------------------------


def read_memory(proc_meminfo: str = "/proc/meminfo") -> tuple:
    """Total and available memory in GB from the kernel's memory report."""
    total = available = 0
    try:
        text = Path(proc_meminfo).read_text()
        for line in text.splitlines():
            if line.startswith("MemTotal:"):
                total = int(line.split()[1])
            elif line.startswith("MemAvailable:"):
                available = int(line.split()[1])
    except OSError:
        pass
    return total / 1024 / 1024, available / 1024 / 1024


def read_disk(path: Path) -> float:
    """Free space in GB for the folder the projects live in."""
    try:
        usage = shutil.disk_usage(path)
        return usage.free / 1024**3
    except OSError:
        return 0.0


def detect_landlock() -> int:
    """The highest Landlock ABI version the kernel accepts (0 = none)."""
    try:
        import ctypes

        libc = ctypes.CDLL("libc.so.6", use_errno=True)
        # landlock_create_ruleset(NULL, 0, LANDLOCK_CREATE_RULESET_VERSION=1<<0)
        libc.landlock_create_ruleset.restype = ctypes.c_long
        abi = libc.landlock_create_ruleset(None, 0, 1)
        if abi < 0:
            return 0
        return int(abi)
    except (OSError, AttributeError):
        return 0


def kernel_version() -> tuple:
    try:
        release = Path("/proc/sys/kernel/osrelease").read_text().strip()
        match = re.match(r"(\d+)\.(\d+)", release)
        if match:
            return int(match.group(1)), int(match.group(2))
    except OSError:
        pass
    return (0, 0)


def detect_seccomp() -> bool:
    """Confirm that seccomp filters can be installed (prctl probe)."""
    try:
        import ctypes

        libc = ctypes.CDLL("libc.so.6", use_errno=True)
        PR_GET_SECCOMP = 21
        libc.prctl.restype = ctypes.c_long
        libc.prctl(PR_GET_SECCOMP, 0, 0, 0, 0)
        # EINVAL means seccomp is unavailable; anything else (0/1) means present.
        import ctypes as _ct

        err = _ct.get_errno()
        return err != 22
    except (OSError, AttributeError):
        return False


def find_tools(runner=subprocess.run) -> tuple:
    found, missing = [], []
    shipped_uv = bundled_uv()
    for name, exe, flag in TOOL_CHECKS:
        if name == "uv" and shipped_uv:
            # D10: the package ships uv; the person installs nothing.
            found.append(name)
            continue
        path = shutil.which(exe)
        if not path:
            missing.append(name)
            continue
        try:
            proc = runner([exe, flag], capture_output=True, text=True, timeout=3)
            if proc.returncode == 0:
                found.append(name)
            else:
                missing.append(name)
        except (OSError, subprocess.TimeoutExpired):
            missing.append(name)
    return found, missing


def graphics_report(vulkan_list=None) -> tuple:
    """Graphics devices from the engine's own device listing when available.
    The engine reports memory as text; a listing that cannot be read is
    reported as no card, never guessed."""
    if vulkan_list:
        try:
            vmem = float(vulkan_list[1])
        except (TypeError, ValueError, IndexError):
            vmem = 0.0
        return str(vulkan_list[0]), vmem, bool(vulkan_list[2])
    return "no graphics card found", 0.0, False


def protection_level(landlock: int, seccomp: bool, namespaces: bool) -> str:
    """Full when file+syscall limits and separate spaces all work (spec 6.1)."""
    if landlock >= 1 and seccomp and namespaces:
        return "Full"
    if landlock >= 1 and seccomp:
        return "Partial"
    return "Basic"


def run_check(
    memory_reader=read_memory,
    disk_reader=read_disk,
    tool_runner=subprocess.run,
    vulkan_list=None,
    test_load_wps: float = 0.0,
) -> ComputerSummary:
    """Run the whole check in order and produce one summary (spec 6.1)."""
    total, available = memory_reader()
    summary = ComputerSummary()
    summary.memory_total_gb = round(total, 1)
    summary.memory_available_gb = round(available, 1)

    name, vmem, integrated = graphics_report(vulkan_list)
    summary.graphics_name = name
    summary.graphics_memory_gb = vmem
    summary.graphics_is_integrated = integrated

    summary.disk_free_gb = round(disk_reader(Path.home()), 1)
    summary.cpu_arch = os.uname().machine
    summary.cpu_threads = os.cpu_count() or 1

    summary.tools_found, summary.tools_missing = find_tools(tool_runner)

    summary.landlock_version = detect_landlock()
    summary.seccomp_ok = detect_seccomp()
    kernel = kernel_version()
    # Namespaces (separate file/process/network spaces) need the AppArmor
    # profile on Ubuntu; without Landlock the kernel cannot offer them.
    summary.namespaces_ok = (
        summary.landlock_version >= 1 and kernel >= LANDLOCK_KERNEL_FLOOR
    )
    summary.protection = protection_level(
        summary.landlock_version, summary.seccomp_ok, summary.namespaces_ok
    )

    summary.test_load_wps = test_load_wps

    # Usable memory and tier (spec 6.1).
    if vmem > 0:
        summary.usable_gb = round(vmem * 0.9, 1)
    else:
        summary.usable_gb = round(max(0.0, available - 3.0), 1)

    if summary.usable_gb < LITE_USABLE_GB:
        summary.tier = "Lite"
    elif summary.usable_gb <= PLUS_USABLE_GB:
        summary.tier = "Standard"
    else:
        summary.tier = "Plus"

    cap = CAPS_BY_TIER[summary.tier]
    summary.working_space_cap = cap
    # The cache must fit in usable memory minus the model and 1 GB; the model
    # size is unknown here, so tight machines get the 8-bit cache (never 4-bit).
    if summary.usable_gb < 6.0:
        summary.cache_bits = 8
    return summary
