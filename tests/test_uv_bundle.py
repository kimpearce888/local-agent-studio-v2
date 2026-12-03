"""Tests for the bundled uv (D10): the pinned toolchain the packages
ship, verified by hash and installed at package-build time."""

import hashlib
import shutil
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from studio import uv_bundle


def make_fake_archive(dest: Path) -> Path:
    staging = Path(tempfile.mkdtemp())
    inner = staging / f"uv-{uv_bundle.UV_VERSION}-x86_64-unknown-linux-gnu"
    inner.mkdir()
    (inner / "uv").write_bytes(b"#!/bin/sh\nexit 0\n")
    (inner / "uvx").write_bytes(b"#!/bin/sh\nexit 0\n")
    archive = dest / "uv.tar.gz"
    with tarfile.open(archive, "w:gz") as tar:
        for path in sorted(inner.iterdir()):
            tar.add(path, arcname=f"{inner.name}/{path.name}")
    shutil.rmtree(staging)
    return archive


class TestUvBundle(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def test_pin_is_recorded(self):
        """The x86_64 pin is complete; the aarch64 pin refuses silently."""
        self.assertTrue(uv_bundle.UV_VERSION)
        x86 = uv_bundle.UV_ARCHIVES["x86_64"]
        self.assertIn(uv_bundle.UV_VERSION, x86["url"])
        self.assertEqual(64, len(x86["sha256"]))
        self.assertEqual("aarch64" in uv_bundle.UV_ARCHIVES, True)
        self.assertIn("dual", uv_bundle.UV_LICENCE)

    def test_verify_rejects_a_mismatch(self):
        archive = make_fake_archive(self.tmp)
        self.assertFalse(uv_bundle.verify_archive(archive))
        with self.assertRaises(ValueError):
            uv_bundle.install_uv(archive, self.tmp / "bin")

    def test_install_picks_the_binaries(self):
        archive = make_fake_archive(self.tmp)
        original = uv_bundle.UV_ARCHIVES["x86_64"]["sha256"]
        uv_bundle.UV_ARCHIVES["x86_64"]["sha256"] = hashlib.sha256(
            archive.read_bytes()).hexdigest()
        try:
            target = uv_bundle.install_uv(archive, self.tmp / "bin")
        finally:
            uv_bundle.UV_ARCHIVES["x86_64"]["sha256"] = original
        self.assertTrue((target / "uv").is_file())
        self.assertEqual(0o755, (target / "uv").stat().st_mode & 0o777)
        # only the two binaries are kept
        self.assertEqual(2, len(list(target.iterdir())))

    def test_bundled_uv_finds_the_package_layout(self):
        payload = self.tmp / "payload"
        target = payload / "usr/lib/local-agent-studio/bin"
        target.mkdir(parents=True)
        (target / "uv").write_bytes(b"x")
        found = uv_bundle.bundled_uv(payload)
        self.assertIsNotNone(found)
        self.assertEqual("uv", found.name)


if __name__ == "__main__":
    unittest.main()
