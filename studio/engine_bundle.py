"""The bundled engine program (spec 6.1, ENG-3, D5): a pinned llama.cpp
build the packages ship, so the built-in engine works right after install.

The tarball is pinned twice - by version tag and by sha256 - and unpacked
into the payload at package-build time; nothing is downloaded at runtime.
The Vulkan backend is not built here (no Vulkan toolchain in the build
sandbox); the CPU backend is the shipped one, and the record says so.
"""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path

# Pinned upstream build (ggml-org/llama.cpp nightly tag b12774, 2026-12).
ENGINE_VERSION = "b12774"
ENGINE_TARBALL_URL = (
    "https://github.com/ggml-org/llama.cpp/releases/download/"
    f"{ENGINE_VERSION}/llama-{ENGINE_VERSION}-bin-ubuntu-x64.tar.gz"
)
ENGINE_TARBALL_SHA256 = (
    "ab5837cca2317cfb7ecb5f85b550934e7355cd9df74cdde6e106581457034dbb"
)
ENGINE_LICENCE = "MIT (llama.cpp)"

# Where the packages install the engine, and where the app looks for it.
ENGINE_INSTALL_DIR = "/usr/lib/local-agent-studio/engine"
ENGINE_BIN_NAME = "llama-server"

BACKENDS = {"cpu": "shipped", "vulkan": "not built here - no Vulkan toolchain"}


def verify_tarball(path: Path) -> bool:
    """The pinned hash must match; a mismatched download is never unpacked."""
    digest = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    return digest == ENGINE_TARBALL_SHA256


def install_engine(tarball_path: Path, target_dir: Path) -> Path:
    """Unpack the pinned engine into target_dir (the payload's
    /usr/lib/local-agent-studio/engine). Refuses a tarball whose hash does
    not match the pin.
    """
    if not verify_tarball(tarball_path):
        raise ValueError("engine tarball does not match the pinned sha256")
    target = Path(target_dir)
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)
    with tarfile.open(tarball_path) as tar:
        for member in tar.getmembers():
            name = Path(member.name).name  # flatten, never trust paths
            if member.isfile() and name:
                extracted = tar.extractfile(member)
                if extracted is not None:
                    (target / name).write_bytes(extracted.read())
    binary = target / ENGINE_BIN_NAME
    binary.chmod(0o755)
    return target


def download_engine(dest_dir: Path, fetcher=None) -> Path:
    """Download the pinned tarball for packaging (used by make_deb/make_rpm)."""
    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    tarball = dest_dir / f"llama-{ENGINE_VERSION}-bin-ubuntu-x64.tar.gz"
    if tarball.exists() and verify_tarball(tarball):
        return tarball
    fetch = fetcher or _curl_fetch
    fetch(ENGINE_TARBALL_URL, tarball)
    if not verify_tarball(tarball):
        tarball.unlink(missing_ok=True)
        raise ValueError(f"downloaded engine tarball failed the pinned sha256 check")
    return tarball


def _curl_fetch(url: str, dest: Path) -> None:
    subprocess.run(["curl", "-sL", "--fail", "-o", str(dest), url], check=True)


def bundled_binary(payload_root: Path | None = None) -> Path | None:
    """The shipped engine binary: the package's install dir, or the payload
    layout when run from the assembled payload tree."""
    candidates = [
        Path(ENGINE_INSTALL_DIR) / ENGINE_BIN_NAME,
        Path(payload_root or "build/payload")
        / "usr/lib/local-agent-studio/engine" / ENGINE_BIN_NAME,
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None
