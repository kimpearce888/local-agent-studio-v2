"""Tests for the packaging pipeline (PRD D4): version sync, payload
assembly, and a real .deb built and inspected when dpkg-deb exists."""

import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))


def pyproject_version() -> str:
    text = (ROOT / "pyproject.toml").read_text()
    return re.search(r'^version\s*=\s*"([^"]+)"', text, re.M).group(1)


class TestVersionSync(unittest.TestCase):
    """One version everywhere: pyproject is the single source of truth."""

    def test_debian_control_matches(self):
        text = (ROOT / "packaging" / "debian" / "control").read_text()
        version = re.search(r"(?m)^Version: (.+)$", text).group(1).strip()
        self.assertEqual(pyproject_version(), version)

    def test_rpm_spec_matches(self):
        text = (ROOT / "packaging" / "rpm" / "local-agent-studio.spec").read_text()
        version = re.search(r"(?m)^Version:\s+(.+)$", text).group(1).strip()
        self.assertEqual(pyproject_version(), version)

    def test_appstream_matches(self):
        text = (ROOT / "packaging" / "appstream"
                / "io.github.kimpearce888.local-agent-studio.metainfo.xml").read_text()
        version = re.search(r'<release version="([^"]+)"', text).group(1)
        self.assertEqual(pyproject_version(), version)

    def test_python_package_matches(self):
        text = (ROOT / "studio" / "__init__.py").read_text()
        version = re.search(r'__version__ = "([^"]+)"', text).group(1)
        self.assertEqual(pyproject_version(), version)


class TestDepends(unittest.TestCase):
    """The system packages the app needs are all declared (DST-1)."""

    def test_debian_declares_the_gtk_stack(self):
        text = (ROOT / "packaging" / "debian" / "control").read_text()
        depends = re.search(r"(?m)^Depends: (.+)$", text).group(1)
        for package in ("python3-gi", "gir1.2-gtk-4.0", "gir1.2-adw-1", "git"):
            self.assertIn(package, depends)

    def test_no_container_or_store_formats(self):
        """PRD D4: no Flatpak, Snap, AppImage or Docker artifacts."""
        forbidden = ["snapcraft.yaml", "Dockerfile", "flatpak", "AppImage"]
        present = [
            name for name in forbidden
            if any(p.name == name for p in ROOT.rglob(name))
        ]
        self.assertEqual([], present,
                         f"forbidden distribution formats found: {present}")


class TestPayloadAssembly(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.staging = Path(self._tmp.name) / "payload"
        self.addCleanup(self._tmp.cleanup)

    def test_payload_tree(self):
        from assemble_payload import assemble

        version = assemble(self.staging)
        self.assertEqual(pyproject_version(), version)
        lib = self.staging / "usr" / "lib" / "local-agent-studio"
        self.assertTrue((lib / "studio" / "ui" / "app.py").exists())
        self.assertFalse((lib / "studio" / "__pycache__").exists())
        launcher = self.staging / "usr" / "bin" / "local-agent-studio"
        self.assertEqual(0o755, launcher.stat().st_mode & 0o777)
        self.assertTrue((self.staging / "usr" / "share" / "applications"
                         / "io.github.kimpearce888.local-agent-studio.desktop").exists())
        self.assertTrue((self.staging / "etc" / "apparmor.d"
                         / "local-agent-studio-sandbox").exists())
        # The tests are not shipped.
        self.assertFalse((lib / "tests").exists())


@unittest.skipIf(shutil.which("dpkg-deb") is None, "dpkg-deb is not installed")
class TestDebBuild(unittest.TestCase):
    def test_deb_builds_and_carries_the_payload(self):
        out = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, out, ignore_errors=True)
        subprocess.run(["bash", str(ROOT / "scripts" / "make_deb.sh"), str(out)],
                       check=True, capture_output=True, cwd=ROOT)
        debs = list(out.glob("local-agent-studio_*_all.deb"))
        self.assertEqual(1, len(debs))
        listing = subprocess.run(["dpkg-deb", "-c", str(debs[0])],
                                 check=True, capture_output=True, text=True).stdout
        self.assertIn("usr/lib/local-agent-studio/studio/ui/app.py", listing)
        self.assertIn("usr/bin/local-agent-studio", listing)
        info = subprocess.run(["dpkg-deb", "-f", str(debs[0]), "Version"],
                              check=True, capture_output=True, text=True).stdout.strip()
        self.assertEqual(pyproject_version(), info)


if __name__ == "__main__":
    unittest.main()
