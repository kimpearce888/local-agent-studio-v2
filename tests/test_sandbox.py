import tempfile
import unittest
from pathlib import Path

from studio.sandbox import CommandSpec, Sandbox, SandboxPaths, escape_probe, refuse_unlisted


class TestCommandPolicy(unittest.TestCase):
    def test_unlisted_command_refused(self):
        reason = refuse_unlisted(["bash", "-c", "curl evil"], allowed_templates=["pytest", "ruff"])
        self.assertIsNotNone(reason)
        self.assertIn("not on this project's allowed list", reason)

    def test_listed_command_allowed(self):
        self.assertIsNone(refuse_unlisted(["pytest", "-q"], allowed_templates=["pytest", "ruff"]))

    def test_empty_command_refused(self):
        self.assertIsNotNone(refuse_unlisted([], allowed_templates=["pytest"]))


class TestSandboxRun(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        paths = SandboxPaths(readable=[str(self.root)], writable=[str(self.root)], network=False)
        self.sandbox = Sandbox(paths)

    def tearDown(self):
        self.tmp.cleanup()

    def test_protection_is_honest_for_this_kernel(self):
        """This sandbox reports exactly what it can enforce (SAF-2)."""
        report = escape_probe(self.sandbox.paths, self.sandbox.protection)
        self.assertEqual(self.sandbox.protection, report["protection"])
        if self.sandbox.protection == "Basic":
            self.assertTrue(report["needs_consent"])
            self.assertFalse(report["landlock"])
        else:
            self.assertTrue(report["landlock"])

    def test_simple_command_runs_jailed(self):
        (self.root / "hello.txt").write_text("hi")
        spec = CommandSpec(argv=["cat", "hello.txt"], command_class="check", time_limit=10)
        result = self.sandbox.run(spec, self.root)
        self.assertEqual(0, result.returncode)
        self.assertIn("hi", result.stdout)
        self.assertEqual(self.sandbox.protection, result.protection)

    def test_time_limit_kills(self):
        spec = CommandSpec(argv=["sleep", "30"], command_class="check", time_limit=1)
        result = self.sandbox.run(spec, self.root)
        self.assertTrue(result.timed_out)
        self.assertEqual("time", result.killed_by_limit)

    def test_missing_command_reported(self):
        spec = CommandSpec(argv=["definitely-not-a-real-command"], command_class="check")
        result = self.sandbox.run(spec, self.root)
        self.assertEqual(127, result.returncode)

    def test_tmpdir_is_inside_the_jail(self):
        spec = CommandSpec(
            argv=["python3", "-c", "import tempfile,os; f=tempfile.NamedTemporaryFile(delete=False); os.write(f.fileno(), b'x')"],
            command_class="check",
            time_limit=15,
        )
        result = self.sandbox.run(spec, self.root)
        self.assertEqual(0, result.returncode, result.stderr)


class TestBasicConsent(unittest.TestCase):
    def test_basic_requires_consent(self):
        paths = SandboxPaths(readable=["/tmp"], writable=["/tmp"], network=False)
        sandbox = Sandbox(paths)
        report = escape_probe(paths, sandbox.protection)
        # On any kernel: the report must match reality (SAF-2's honesty rule).
        self.assertEqual(sandbox.protection, report["protection"])
        self.assertEqual(report["needs_consent"], sandbox.protection == "Basic")


if __name__ == "__main__":
    unittest.main()
