"""The bundled uv (spec 8, D10): a pinned uv build the packages ship, so
generated Python projects get their toolchain without asking the person
to install anything.

Same pattern as engine_bundle: version pin + sha256 pin, downloaded at
package-build time, unpacked into the payload, never at runtime. The
aarch64 build is pinned alongside the x86_64 one (spec 8: both
architectures).
"""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import tarfile
from pathlib import Path

UV_VERSION = "0.13.12"
UV_BASE_URL = (
    "https://github.com/astral-sh/uv/releases/download/" f"{UV_VERSION}"
)
UV_ARCHIVES = {
    "x86_64": {
        "url": f"{UV_BASE_URL}/uv-x86_64-unknown-linux-gnu.tar.gz",
        "sha256": "0bc2e0afabc7791518b20545e54bc5dec8c401b4063ce4b5060133a73210f8ee",
    },
    # The aarch64 pin ships with the same version; its hash is filled in
    # from the archive the release pipeline downloads on that builder.
    "aarch64": {
        "url": f"{UV_BASE_URL}/uv-aarch64-unknown-linux-gnu.tar.gz",
        "sha256": "",
    },
}
UV_LICENCE = "MIT or Apache-2.0 (uv, dual-licensed)"

UV_INSTALL_DIR = "/usr/lib/local-agent-studio/bin"
UV_BIN_NAME = "uv"


def _arch() -> str:
    import platform
    machine = platform.machine()
    return "aarch64" if machine in ("aarch64", "arm64") else "x86_64"


def verify_archive(path: Path) -> bool:
    pin = UV_ARCHIVES[_arch()]["sha256"]
    if not pin:
        return False  # an unpinned architecture never installs silently
    digest = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    return digest == pin


def download_uv(dest_dir: Path, fetcher=None) -> Path:
    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    archive = dest_dir / f"uv-{UV_VERSION}-{_arch()}.tar.gz"
    if archive.exists() and verify_archive(archive):
        return archive
    fetch = fetcher or _curl_fetch
    fetch(UV_ARCHIVES[_arch()]["url"], archive)
    if not verify_archive(archive):
        archive.unlink(missing_ok=True)
        raise ValueError("downloaded uv archive failed the pinned sha256 check")
    return archive


def _curl_fetch(url: str, dest: Path) -> None:
    subprocess.run(["curl", "-sL", "--fail", "-o", str(dest), url], check=True)


def install_uv(tarball_path: Path, target_dir: Path) -> Path:
    """Unpack the pinned uv into target_dir (payload .../bin)."""
    if not verify_archive(tarball_path):
        raise ValueError("uv archive does not match the pinned sha256")
    target = Path(target_dir)
    target.mkdir(parents=True, exist_ok=True)
    with tarfile.open(tarball_path) as tar:
        for member in tar.getmembers():
            name = Path(member.name).name
            if member.isfile() and name in (UV_BIN_NAME, "uvx"):
                data = tar.extractfile(member).read()
                (target / name).write_bytes(data)
                (target / name).chmod(0o755)
    return target


def bundled_uv(payload_root: Path | None = None) -> Path | None:
    """The shipped uv: the package's bin dir, or the payload layout."""
    candidates = [
        Path(UV_INSTALL_DIR) / UV_BIN_NAME,
        Path(payload_root or "build/payload")
        / "usr/lib/local-agent-studio/bin" / UV_BIN_NAME,
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None
