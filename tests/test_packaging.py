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

    def test_uninstall_note_ships_in_both_formats(self):
        """DST-6: removal explains what stays and where, in .deb and .rpm."""
        postrm = (ROOT / "packaging" / "debian" / "postrm").read_text()
        self.assertIn("~/.local/share/local-agent-studio/", postrm)
        self.assertIn("projects", postrm)
        rpm_spec = (ROOT / "packaging" / "rpm" / "local-agent-studio.spec").read_text()
        self.assertIn("%postun", rpm_spec)

    def test_appstream_matches(self):
        text = (ROOT / "packaging" / "appstream"
                / "io.github.kimpearce888.local-agent-studio.metainfo.xml").read_text()
        version = re.search(r'<release version="([^"]+)"', text).group(1)
        self.assertEqual(pyproject_version(), version)

    def test_python_package_matches(self):
        text = (ROOT / "studio" / "__init__.py").read_text()
        version = re.search(r'__version__ = "([^"]+)"', text).group(1)
        self.assertEqual(pyproject_version(), version)

    def test_sbom_is_valid_and_declares_the_inventory(self):
        """COM-1: a deterministic CycloneDX SBOM listing what ships."""
        import json
        from make_sbom import app_version, make_sbom

        version = app_version()
        bom = make_sbom(version)
        self.assertEqual("CycloneDX", bom["bomFormat"])
        self.assertEqual("1.5", bom["specVersion"])
        app = bom["metadata"]["component"]
        self.assertEqual("application", app["type"])
        self.assertEqual(version, app["version"])
        names = [c["name"] for c in bom["components"]]
        for package in ("python3-gi", "gir1.2-gtk-4.0", "git"):
            self.assertIn(package, names)
        props = {p["name"]: p["value"] for p in app["properties"]}
        self.assertEqual("llama.cpp server (MIT), pinned b12774; otherwise "
                         "Python 3 standard library only",
                         props["local-agent-studio:bundled-third-party-components"])
        # the bundled engine is its own component with its licence
        self.assertIn("llama.cpp", names)
        engine = [c for c in bom["components"] if c["name"] == "llama.cpp"][0]
        self.assertEqual("MIT", engine["licenses"][0]["license"]["id"])
        # deterministic: same version, same bytes
        self.assertEqual(
            json.dumps(make_sbom(version), indent=2, sort_keys=True),
            json.dumps(bom, indent=2, sort_keys=True))

    def test_sbom_runs_as_a_script(self):
        import json
        out = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, out, ignore_errors=True)
        subprocess.run(["python3", str(ROOT / "scripts" / "make_sbom.py"),
                        "--out", str(out)], check=True, capture_output=True, cwd=ROOT)
        sboms = list(out.glob("sbom-*.json"))
        self.assertEqual(1, len(sboms))
        self.assertEqual("CycloneDX", json.loads(sboms[0].read_text())["bomFormat"])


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
        # The postrm (DST-6) rides along, executable, and explains what stays.
        ctrldir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, ctrldir, ignore_errors=True)
        subprocess.run(["dpkg-deb", "-e", str(debs[0]), str(ctrldir)],
                       check=True, capture_output=True)
        postrm = ctrldir / "postrm"
        self.assertTrue(postrm.exists(), "the deb is missing its postrm")
        self.assertTrue(postrm.stat().st_mode & 0o111, "postrm is not executable")
        self.assertIn("~/.local/share/local-agent-studio/", postrm.read_text())
        info = subprocess.run(["dpkg-deb", "-f", str(debs[0]), "Version"],
                              check=True, capture_output=True, text=True).stdout.strip()
        self.assertEqual(pyproject_version(), info)


@unittest.skipIf(shutil.which("dpkg-deb") is None, "dpkg-deb is not installed")
class TestDebInstall(unittest.TestCase):
    """The install test: the built .deb extracted to a root carries the
    payload where packaging_data's INSTALL_PATHS say it lands."""

    @classmethod
    def setUpClass(cls):
        cls._out = Path(tempfile.mkdtemp())
        subprocess.run(["bash", str(ROOT / "scripts" / "make_deb.sh"),
                        str(cls._out)], check=True, capture_output=True, cwd=ROOT)
        cls._deb = list(cls._out.glob("local-agent-studio_*_all.deb"))[0]
        cls._root = Path(tempfile.mkdtemp())
        subprocess.run(["dpkg-deb", "-x", str(cls._deb), str(cls._root)],
                       check=True, capture_output=True)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls._out, ignore_errors=True)
        shutil.rmtree(cls._root, ignore_errors=True)

    def test_the_app_lands_in_usr_lib_with_its_version(self):
        from studio import __version__

        init = self._root / "usr" / "lib" / "local-agent-studio" / "studio" / "__init__.py"
        self.assertTrue(init.exists())
        self.assertIn(f'__version__ = "{__version__}"', init.read_text())

    def test_the_launcher_is_installed_and_executable(self):
        launcher = self._root / "usr" / "bin" / "local-agent-studio"
        self.assertTrue(launcher.exists())
        self.assertEqual(0o755, launcher.stat().st_mode & 0o777)

    def test_the_desktop_entry_lands_with_all_its_keys(self):
        from studio import packaging_data

        desktop = (self._root / "usr" / "share" / "applications"
                   / "io.github.kimpearce888.local-agent-studio.desktop")
        self.assertTrue(desktop.exists())
        text = desktop.read_text()
        for key in packaging_data.DESKTOP_KEYS:
            self.assertIn(f"{key}=", text, key)

    def test_the_metainfo_and_the_apparmor_profile_land(self):
        self.assertTrue((self._root / "usr" / "share" / "metainfo"
                         / "io.github.kimpearce888.local-agent-studio.metainfo.xml").exists())
        self.assertTrue((self._root / "etc" / "apparmor.d"
                         / "local-agent-studio-sandbox").exists())

    def test_the_tests_are_not_shipped(self):
        self.assertFalse((self._root / "usr" / "lib" / "local-agent-studio"
                          / "tests").exists())


@unittest.skipIf(shutil.which("rpmbuild") is None, "rpmbuild is not installed")
class TestRpmBuild(unittest.TestCase):
    """The .rpm builds from the same payload; skipped where rpmbuild
    is absent (recorded, not hidden)."""

    def test_rpm_builds_and_carries_the_version(self):
        out = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, out, ignore_errors=True)
        result = subprocess.run(
            ["bash", str(ROOT / "scripts" / "make_rpm.sh"), str(out)],
            capture_output=True, text=True, cwd=ROOT)
        self.assertTrue(result.returncode == 0,
                        f"make_rpm.sh failed:\n{result.stdout[-2000:]}\n"
                        f"{result.stderr[-2000:]}")
        rpms = list(out.glob(f"local-agent-studio-{pyproject_version()}-1*.rpm"))
        self.assertEqual(1, len(rpms))


if __name__ == "__main__":
    unittest.main()
