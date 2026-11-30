#!/usr/bin/env python3
"""Assemble the payload tree for the .deb and .rpm builds (PRD D4).

Both package scripts call this so the two formats carry exactly the same
files. The staging tree is written to the given directory; the version is
read from pyproject.toml - the single source of truth - and printed so
the package scripts can pass it to dpkg-deb / rpmbuild.
"""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def app_version() -> str:
    text = (ROOT / "pyproject.toml").read_text()
    match = re.search(r'^version\s*=\s*"([^"]+)"', text, re.MULTILINE)
    if not match:
        raise SystemExit("pyproject.toml has no version line")
    return match.group(1)


def assemble(staging: Path) -> str:
    """Build the payload tree; returns the version string."""
    version = app_version()
    if staging.exists():
        shutil.rmtree(staging)
    # The python package (no __pycache__, no tests - those are not shipped).
    (staging / "usr" / "lib" / "local-agent-studio").mkdir(parents=True)
    shutil.copytree(
        ROOT / "studio",
        staging / "usr" / "lib" / "local-agent-studio" / "studio",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    # The entry point.
    bin_dir = staging / "usr" / "bin"
    bin_dir.mkdir(parents=True)
    launcher = bin_dir / "local-agent-studio"
    launcher.write_text(
        "#!/bin/sh\n"
        'exec python3 -c \'import sys; sys.path.insert(0, "/usr/lib/local-agent-studio")'
        "; from studio.ui.app import main; sys.exit(main())' \"$@\"\n"
    )
    launcher.chmod(0o755)
    # Desktop entry and icons directory (icons are added by the release
    # pipeline when the artwork exists; the file references the name).
    data = staging / "usr" / "share" / "applications"
    data.mkdir(parents=True)
    shutil.copy(
        ROOT / "packaging" / "desktop" / "io.github.kimpearce888.local-agent-studio.desktop",
        data / "io.github.kimpearce888.local-agent-studio.desktop",
    )
    appstream = staging / "usr" / "share" / "metainfo"
    appstream.mkdir(parents=True)
    shutil.copy(
        ROOT / "packaging" / "appstream" / "io.github.kimpearce888.local-agent-studio.metainfo.xml",
        appstream / "io.github.kimpearce888.local-agent-studio.metainfo.xml",
    )
    apparmor = staging / "etc" / "apparmor.d" / "local-agent-studio-sandbox"
    apparmor.parent.mkdir(parents=True)
    shutil.copy(
        ROOT / "packaging" / "apparmor" / "local-agent-studio-sandbox", apparmor
    )
    return version


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build" / "payload"
    print(json.dumps({"version": assemble(target), "staging": str(target)}))
