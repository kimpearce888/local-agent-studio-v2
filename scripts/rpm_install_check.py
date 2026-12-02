#!/usr/bin/env python3
"""Prove the built .rpm really installs and carries the payload.

Two checks, both honest about what ran:

1. Extract check (any user): rpm2cpio + cpio unpack the payload and it
   must match the build/payload tree file for file.
2. Install check (root only, e.g. CI): rpm -i --root into a throwaway
   root, then the installed tree must match the payload tree file for
   file. Skipped with a printed notice when not root - chroot(2) needs
   real root, the same honest-skip discipline as the Landlock tests.

Exit code 0 only when every check that ran passed.

Usage: python3 scripts/rpm_install_check.py [rpm-file]
       (default: the newest build/local-agent-studio-*.rpm)
"""

import glob
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAYLOAD = os.path.join(ROOT, "build", "payload")


def fail(msg: str) -> None:
    print(f"FAIL: {msg}", file=sys.stderr)
    sys.exit(1)


def find_rpm() -> str:
    if len(sys.argv) > 1:
        rpm = sys.argv[1]
    else:
        candidates = sorted(
            glob.glob(os.path.join(ROOT, "build", "local-agent-studio-*.noarch.rpm"))
        )
        rpm = candidates[-1] if candidates else ""
    if not rpm or not os.path.exists(rpm):
        fail("no .rpm found; build one with scripts/make_rpm.sh first")
    return rpm


def run(cmd: list, **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, check=False, capture_output=True, text=True, **kw)


def payload_files() -> set:
    found = set()
    for dirpath, _dirnames, filenames in os.walk(PAYLOAD):
        for name in filenames:
            rel = os.path.relpath(os.path.join(dirpath, name), PAYLOAD)
            found.add("/" + rel)
    return found


def extract_check(rpm: str, tmp: str) -> set:
    """Unpack the payload archive and return the file paths it carries."""
    out = os.path.join(tmp, "extracted")
    os.makedirs(out)
    cpio = os.path.join(tmp, "payload.cpio")
    with open(cpio, "wb") as fh:
        proc = subprocess.run(["rpm2cpio", rpm], stdout=fh,
                              stderr=subprocess.PIPE)
    if proc.returncode != 0:
        fail(f"rpm2cpio failed: {proc.stderr.decode().strip()}")
    with open(cpio, "rb") as fh:
        proc = subprocess.run(["cpio", "-idm", "--quiet"], cwd=out,
                              stdin=fh, capture_output=True)
    if proc.returncode != 0:
        fail(f"cpio failed: {proc.stderr.decode(errors='replace').strip()}")
    found = set()
    for dirpath, _dirnames, filenames in os.walk(out):
        for name in filenames:
            rel = os.path.relpath(os.path.join(dirpath, name), out)
            found.add("/" + rel)
    return found


def install_check(rpm: str, tmp: str) -> set:
    """Really install into a throwaway root and return the installed paths."""
    root = os.path.join(tmp, "install-root")
    db = os.path.join(root, "var", "lib", "rpm")
    os.makedirs(db)
    proc = run(
        ["rpm", "-i", "--root", root, "--dbpath", db, "--nodeps", "--notriggers",
         rpm],
    )
    if proc.returncode != 0:
        fail(f"rpm -i failed: {(proc.stderr or proc.stdout).strip()}")
    found = set()
    for dirpath, _dirnames, filenames in os.walk(root):
        for name in filenames:
            rel = os.path.relpath(os.path.join(dirpath, name), root)
            if rel.startswith(("var/lib/rpm", "var/lib/rpmdb", "tmp")):
                continue
            found.add("/" + rel)
    return found


def main() -> None:
    rpm = find_rpm()
    expected = payload_files()
    if not expected:
        fail("build/payload is empty; run scripts/assemble_payload.py first")
    print(f"rpm: {rpm}")
    print(f"payload: {len(expected)} files")

    with tempfile.TemporaryDirectory(prefix="las-rpm-check-") as tmp:
        got = extract_check(rpm, tmp)
        if got != expected:
            fail(
                "extracted payload differs:\n"
                f"  missing from rpm: {sorted(expected - got)[:5]}\n"
                f"  extra in rpm: {sorted(got - expected)[:5]}"
            )
        print(f"extract check: OK ({len(got)} files match the payload)")

        if os.geteuid() != 0:
            print("install check: SKIPPED (not root; chroot(2) needs real root)")
        else:
            got = install_check(rpm, tmp)
            extra_db = {p for p in got if p.startswith("/var/lib/rpm")}
            got -= extra_db
            if got != expected:
                fail(
                    "installed tree differs:\n"
                    f"  missing after install: {sorted(expected - got)[:5]}\n"
                    f"  extra after install: {sorted(got - expected)[:5]}"
                )
            print(f"install check: OK ({len(got)} files landed where %files says)")

    print("rpm check: all ran checks passed")


if __name__ == "__main__":
    main()
