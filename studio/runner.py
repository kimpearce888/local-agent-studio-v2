"""The trusted runner and test integrity (spec 6.14, BLD-12, T-01..T-07;
T-05 is the framework-config refusal - FRAMEWORK_CONFIG_FILES below).

A separate, small component is the only thing that launches commands for a
piece. For a check run it verifies the hashes of the check files, runs the
formatter, then the build, then the checks; collects results; compares the
number of checks that ran with the expected number; and trims output.
A run with fewer checks than expected counts as failed.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from .sandbox import Sandbox, SandboxPaths

# Check-file hash bookkeeping: {relative path: sha256}
FRAMEWORK_CONFIG_FILES = ("pyproject.toml", "setup.cfg", "pytest.ini", "package.json")


def file_hash(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def hash_tree(root: Path, files: list) -> dict:
    out = {}
    for rel in files:
        path = Path(root) / rel
        if path.exists():
            out[rel] = file_hash(path)
    return out


@dataclass
class CheckOutcome:
    ran: int
    expected: int
    passed: int
    failed: int
    failures: list = field(default_factory=list)
    hashes_ok: bool = True
    counts_as_passed: bool = False
    reasons: list = field(default_factory=list)

    def summary(self) -> str:
        if not self.hashes_ok:
            return "The checks were changed, so this run does not count."
        if self.ran < self.expected:
            return (
                f"Only {self.ran} of {self.expected} checks ran, so this piece "
                "isn't counted as passing."
            )
        if self.passed == self.ran and self.ran == self.expected:
            return f"All {self.expected} checks passed."
        return f"{self.passed} of {self.expected} checks passed."


# --- counting adapters per stack --------------------------------------------


def count_pytest(output: str) -> tuple:
    """Counts from a pytest summary line: 'N passed, M failed' etc."""
    passed = failed = 0
    match = re.search(r"(\d+) passed", output)
    if match:
        passed = int(match.group(1))
    match = re.search(r"(\d+) failed", output)
    if match:
        failed = int(match.group(1))
    error = 0
    match = re.search(r"(\d+) error", output)
    if match:
        error = int(match.group(1))
    return passed, failed + error


def count_unittest(output: str) -> tuple:
    """Counts from a unittest summary, with the FAIL:/ERROR: lines as fallback."""
    match = re.search(r"Ran (\d+) tests?", output)
    ran = int(match.group(1)) if match else 0
    summary = re.search(r"FAILED \(([^)]*)\)", output)
    failed = 0
    if summary:
        for part in summary.group(1).split(","):
            for number in re.findall(r"(\d+)", part):
                failed += int(number)
    else:
        failed = len(re.findall(r"^(FAIL|ERROR):", output, re.M))
    return ran - failed, failed


def count_node(output: str) -> tuple:
    """Counts from a node --test summary: the TAP form ('# tests N',
    '# pass N', '# fail N') and the spec reporter's form ('ℹ pass N'),
    so the node stacks are counted by their own output shape."""
    def count(word):
        match = re.search(
            rf"(?:^|\n)(?:#|ℹ)[^\S\n]*{word}[^\S\n]+(\d+)", output, re.M)
        return int(match.group(1)) if match else 0

    tests = count("tests")
    failed = count("fail") + count("cancelled")
    passed = count("pass")
    ran = max(tests, passed + failed)
    return ran - failed, failed


def count_skipped(output: str) -> int:
    """Skipped or expected-to-fail checks (T-04): pytest's 'skipped' and
    'xfailed', node's '# todo'. Anything that did not actually run and
    pass counts here unless the Tester declared it."""
    skipped = 0
    for pattern in (r"(\d+) skipped", r"skipped=(\d+)",
                    r"(\d+) xfail(?:ed)?\b"):
        match = re.search(pattern, output)
        if match:
            skipped += int(match.group(1))
            break  # one summary counts once
    todo = re.search(r"(?:^|\n)#\s*todo\s+(\d+)", output, re.M)
    if todo:
        skipped += int(todo.group(1))
    return skipped


COUNTING = {
    "pytest": count_pytest,
    "unittest": count_unittest,
    "node": count_node,
}


def detect_hardcoded_expected(check_text: str, code_text: str) -> bool:
    """T-06: flag code that returns the exact expected values of the checks.

    String literals in the checks are the expected values; two or more of
    them appearing verbatim in the code is the hardcoding pattern.
    """
    literals = re.findall(r'["\']([^"\']{4,})["\']', check_text)
    hits = 0
    for literal in literals:
        if literal in code_text:
            hits += 1
    return hits >= 2 and len(literals) >= 2


class TrustedRunner:
    """Runs command classes in the sandbox and owns the integrity rules."""

    def __init__(self, project_root: Path, sandbox: Sandbox | None = None):
        self.root = Path(project_root)
        self.sandbox = sandbox or Sandbox(
            SandboxPaths(
                readable=[str(self.root)],
                writable=[str(self.root)],
                network=False,
            )
        )

    def run_class(self, spec_argv: list, command_class: str) -> dict:
        """Run one command of an allowed class with the sandbox's limits."""
        spec = type(
            "Spec",
            (),
            {
                "argv": spec_argv,
                "command_class": command_class,
                "time_limit": 300,
                "memory_mb": 2048,
                "processes": 256,
                "output_cap": 5 * 1024 * 1024,
                "network": False,
            },
        )()
        result = self.sandbox.run(spec, self.root)
        return {
            "returncode": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "duration": result.duration,
            "protection": result.protection,
        }

    def run_checks(
        self,
        check_files: list,
        check_command: list,
        counter_name: str,
        expected_count: int,
        recorded_hashes: dict,
        code_sample: str = "",
        declared_skips: int = 0,
    ) -> CheckOutcome:
        """One check run under T-01..T-07 (spec 6.14)."""
        reasons = []
        # T-02: hashes verified before the run.
        current = hash_tree(self.root, check_files)
        hashes_ok = all(current.get(rel) == digest for rel, digest in recorded_hashes.items())
        if not hashes_ok:
            return CheckOutcome(
                ran=0,
                expected=expected_count,
                passed=0,
                failed=expected_count,
                hashes_ok=False,
                counts_as_passed=False,
                reasons=["check files changed since the tester wrote them"],
            )

        result = self.run_class(check_command, "check")
        counting = COUNTING.get(counter_name, count_pytest)
        passed, failed = counting(result["stdout"] + result["stderr"])
        ran = passed + failed

        # T-04: skipped or expected-to-fail checks count as failures
        # unless the Tester declared them in the registry.
        skipped = count_skipped(result["stdout"] + result["stderr"])
        if skipped > declared_skips:
            reasons.append(
                f"{skipped} checks were skipped and only {declared_skips} were declared")
            failed += skipped - declared_skips

        # T-02 again after the run.
        after = hash_tree(self.root, check_files)
        if any(after.get(rel) != digest for rel, digest in recorded_hashes.items()):
            hashes_ok = False
            reasons.append("check files changed during the run")

        # T-03: fewer checks than expected counts as failed.
        if ran < expected_count:
            reasons.append(f"only {ran} of {expected_count} checks ran")

        # T-06: hardcoded expected values in the code.
        if code_sample and detect_hardcoded_expected(
            "\n".join((self.root / f).read_text() for f in check_files if (self.root / f).exists()),
            code_sample,
        ):
            reasons.append("code returns the checks' exact expected values")

        counts_as_passed = (
            hashes_ok
            and ran >= expected_count
            and failed == 0
            and not reasons
        )
        return CheckOutcome(
            ran=ran,
            expected=expected_count,
            passed=passed,
            failed=failed,
            hashes_ok=hashes_ok,
            counts_as_passed=counts_as_passed,
            reasons=reasons,
        )


def trim_failure_output(text: str, max_chars: int = 4000) -> str:
    """First and last 30 lines, frames in the project's own files kept (6.5 #7)."""
    lines = text.splitlines()
    if len(lines) <= 60:
        return text[:max_chars]
    head, tail = lines[:30], lines[-30:]
    middle_keep = [
        line
        for line in lines[30:-30]
        if "workspace" in line or "project" in line or re.search(r"\.py", line)
    ][:10]
    return "\n".join(["...(shortened)..."] + middle_keep + head + tail)[:max_chars]


__all__ = [
    "TrustedRunner",
    "CheckOutcome",
    "hash_tree",
    "file_hash",
    "count_pytest",
    "count_unittest",
    "count_node",
    "count_skipped",
    "detect_hardcoded_expected",
    "trim_failure_output",
    "FRAMEWORK_CONFIG_FILES",
]
