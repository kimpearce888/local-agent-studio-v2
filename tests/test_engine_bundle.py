"""Tests for the bundled engine (ENG-3, D5): the pinned llama.cpp build
the packages ship, verified by hash and installed at package-build time."""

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

from studio import engine_bundle


def make_fake_tarball(dest: Path) -> Path:
    """A tarball with the layout the pinned real one has (flat files)."""
    staging = Path(tempfile.mkdtemp())
    inner = staging / f"llama-{engine_bundle.ENGINE_VERSION}"
    inner.mkdir()
    (inner / engine_bundle.ENGINE_BIN_NAME).write_bytes(b"#!/bin/sh\nexit 0\n")
    (inner / "libggml.so").write_bytes(b"fake ggml")
    tarball = dest / "engine.tar.gz"
    with tarfile.open(tarball, "w:gz") as tar:
        for path in sorted(inner.iterdir()):
            tar.add(path, arcname=f"{inner.name}/{path.name}")
    shutil.rmtree(staging)
    return tarball


class TestEngineBundle(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_pin_is_recorded(self):
        """The pin is complete: version, URL and sha256, and the licence."""
        self.assertTrue(engine_bundle.ENGINE_VERSION.startswith("b"))
        self.assertIn(engine_bundle.ENGINE_VERSION, engine_bundle.ENGINE_TARBALL_URL)
        self.assertEqual(64, len(engine_bundle.ENGINE_TARBALL_SHA256))
        self.assertEqual("MIT (llama.cpp)", engine_bundle.ENGINE_LICENCE)
        self.assertEqual("shipped", engine_bundle.BACKENDS["cpu"])
        self.assertIn("not built", engine_bundle.BACKENDS["vulkan"])

    def test_verify_tarball_rejects_a_mismatch(self):
        tarball = make_fake_tarball(self.tmp)
        self.assertFalse(engine_bundle.verify_tarball(tarball))
        with self.assertRaises(ValueError):
            engine_bundle.install_engine(tarball, self.tmp / "engine")

    def test_install_flattens_and_makes_executable(self):
        """The engine installs by hash only; paths are flattened (no
        archive-chosen directories), and the binary is executable."""
        tarball = make_fake_tarball(self.tmp)
        engine_bundle.ENGINE_TARBALL_SHA256_backup = engine_bundle.ENGINE_TARBALL_SHA256
        engine_bundle.ENGINE_TARBALL_SHA256 = hashlib.sha256(tarball.read_bytes()).hexdigest()
        try:
            target = engine_bundle.install_engine(tarball, self.tmp / "engine")
        finally:
            engine_bundle.ENGINE_TARBALL_SHA256 = engine_bundle.ENGINE_TARBALL_SHA256_backup
        binary = target / engine_bundle.ENGINE_BIN_NAME
        self.assertTrue(binary.is_file())
        self.assertEqual(0o755, binary.stat().st_mode & 0o777)
        self.assertTrue((target / "libggml.so").is_file())
        # nothing from the archive's directory structure survives
        self.assertEqual(2, len(list(target.iterdir())))

    def test_bundled_binary_finds_the_package_layout(self):
        payload = self.tmp / "payload"
        target = payload / "usr/lib/local-agent-studio/engine"
        target.mkdir(parents=True)
        (target / engine_bundle.ENGINE_BIN_NAME).write_bytes(b"x")
        found = engine_bundle.bundled_binary(payload)
        self.assertIsNotNone(found)
        self.assertEqual(engine_bundle.ENGINE_BIN_NAME, found.name)


if __name__ == "__main__":
    unittest.main()
