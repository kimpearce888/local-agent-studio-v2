import tempfile
import unittest
from pathlib import Path

from studio.blueprint.model import Blueprint, Contract, Part, Piece
from studio.projects import (
    FolderRefused,
    git_history,
    read_ledger,
    restore_point,
    scaffold,
    secret_scan,
    validate_project_folder,
    write_ledger,
)


def make_blueprint():
    bp = Blueprint(
        id="bp1", name="Bakery orders", request="r", created="t",
        stack="python-tool", summary={"goal": "Track orders"},
    )
    bp.parts = [Part(id="p1", name="Data", purpose="store")]
    bp.contracts = [
        Contract(
            id="c1", part="p1", name="Save an order", plain_text="Stores one order",
            signature={"name": "save_order", "parameters": [{"name": "order", "type": "dict"}], "returns": "None", "errors": []},
            stub={"file": "app/c1.py", "symbol": "save_order"},
        )
    ]
    bp.pieces = [Piece(id="k1", part="p1", title="Save orders", purpose="store", files=["app/c1.py"], implements=["c1"], order=1)]
    return bp


class TestFolderRules(unittest.TestCase):
    """SAF-6: the person's files stay safe."""

    def test_home_refused(self):
        with self.assertRaises(FolderRefused):
            validate_project_folder(Path.home())

    def test_system_folder_refused(self):
        with self.assertRaises(FolderRefused):
            validate_project_folder(Path("/etc"))

    def test_existing_project_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "existing"
            root.mkdir()
            (root / ".studio").mkdir()
            with self.assertRaises(FolderRefused):
                validate_project_folder(root)

    def test_normal_folder_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "My Project"
            resolved = validate_project_folder(folder)
            self.assertEqual(folder.resolve(), resolved)


class TestScaffold(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self.tmp.name) / "orders"
        self.bp = make_blueprint()

    def tearDown(self):
        self.tmp.cleanup()

    def test_scaffold_creates_layout(self):
        result = scaffold(self.folder, self.bp)
        self.assertTrue((self.folder / ".studio" / "blueprint.json").exists())
        self.assertTrue((self.folder / ".studio" / "ledger.json").exists())
        self.assertTrue((self.folder / ".studio" / "conventions.md").exists())
        self.assertTrue((self.folder / "pyproject.toml").exists())
        self.assertIn("app/c1.py", result["stubs"])
        stub = (self.folder / "app" / "c1.py").read_text()
        self.assertIn("NotImplementedError", stub)
        self.assertIn("save_order", stub)

    def test_scaffold_readme_carries_the_ai_notice(self):
        """COM-4 and spec 6.10: the README skeleton ships the notice by
        default, and removing it is the person's one-file edit."""
        result = scaffold(self.folder, self.bp)
        readme = (self.folder / "README.md").read_text()
        self.assertIn("AI assistance", readme)
        self.assertIn(self.bp.name, readme)
        self.assertIn("README.md", result["created"])

    def test_blueprint_file_round_trips(self):
        scaffold(self.folder, self.bp)
        from studio.blueprint.model import Blueprint

        restored = Blueprint.from_json((self.folder / ".studio" / "blueprint.json").read_text())
        self.assertEqual(self.bp.name, restored.name)

    def test_history_starts_from_the_first_minute(self):
        scaffold(self.folder, self.bp)
        history = git_history(self.folder)
        self.assertTrue(history)
        self.assertEqual("Project created", history[-1]["message"])

    def test_restore_point_and_diff(self):
        scaffold(self.folder, self.bp)
        (self.folder / "app" / "extra.py").write_text("x = 1\n")
        self.assertTrue(restore_point(self.folder, "Built: extra"))
        history = git_history(self.folder)
        self.assertEqual("Built: extra", history[0]["message"])


class TestLedger(unittest.TestCase):
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_ledger(Path(tmp), {"c1": {"piece": "k1", "signature": {}}})
            self.assertEqual({"c1": {"piece": "k1", "signature": {}}}, read_ledger(Path(tmp)))


class TestSecretScan(unittest.TestCase):
    """SAF-7: keys and passwords never reach a restore point."""

    def test_api_key_pattern_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "app.py").write_text('API_KEY = "ghp_ABCDEFGHIJKLMNOPQRSTUVWXYZ12345"\n')
            found = secret_scan(Path(tmp), ["app.py"])
            self.assertEqual(["app.py"], found)

    def test_private_key_block_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "id.py").write_text("blob = '-----BEGIN OPENSSH PRIVATE KEY-----\\nabc'\n")
            self.assertEqual(["id.py"], secret_scan(Path(tmp), ["id.py"]))

    def test_clean_code_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "app.py").write_text("def add(a, b):\n    return a + b\n")
            self.assertEqual([], secret_scan(Path(tmp), ["app.py"]))


class TestStackTemplates(unittest.TestCase):
    """Every stack family gets a real scaffold in its own language (6.10):
    tool files for the runbook's commands, contract stubs that admit they
    are not implemented - never Python files on a Go project."""

    def scaffold_of(self, stack_id: str) -> tuple:
        bp = make_blueprint()
        bp.stack = stack_id
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        result = scaffold(root, bp)
        return root, result

    def test_node_api_layout(self):
        root, result = self.scaffold_of("node-api")
        self.assertTrue((root / "package.json").exists())
        self.assertTrue((root / "index.js").exists())
        stub = (root / "app" / "c1.js").read_text()
        self.assertIn('throw new Error("not implemented")', stub)
        self.assertIn("module.exports = { save_order }", stub)
        self.assertIn("app/c1.js", result["stubs"])

    def test_website_static_layout(self):
        root, _result = self.scaffold_of("website-static")
        page = (root / "index.html").read_text()
        self.assertIn("main.js", page)
        self.assertTrue((root / "main.js").exists())

    def test_go_tool_layout(self):
        root, result = self.scaffold_of("go-tool")
        self.assertIn("module app", (root / "go.mod").read_text())
        self.assertIn("package main", (root / "main.go").read_text())
        stub = (root / "app" / "c1.go").read_text()
        self.assertIn("package app", stub)
        self.assertIn("func SaveOrder()", stub)
        self.assertIn('panic("not implemented")', stub)
        self.assertIn("app/c1.go", result["stubs"])

    def test_rust_tool_layout(self):
        root, result = self.scaffold_of("rust-tool")
        self.assertIn("[package]", (root / "Cargo.toml").read_text())
        self.assertIn("fn main()", (root / "src" / "main.rs").read_text())
        stub = (root / "src" / "c1.rs").read_text()
        self.assertIn("pub fn save_order()", stub)
        self.assertIn("todo!()", stub)
        self.assertIn("src/c1.rs", result["stubs"])

    def test_c_tool_layout(self):
        root, result = self.scaffold_of("c-tool")
        makefile = (root / "Makefile").read_text()
        self.assertIn("gcc -o app src/main.c", makefile)
        self.assertIn("test:", makefile)
        self.assertIn("int main(void)", (root / "src" / "main.c").read_text())
        stub = (root / "src" / "c1.c").read_text()
        self.assertIn("int save_order(void)", stub)
        self.assertIn("not implemented", stub)
        self.assertIn("return -1;", stub)
        self.assertIn("src/c1.c", result["stubs"])

    def test_cpp_tool_layout(self):
        root, _result = self.scaffold_of("cpp-tool")
        self.assertIn("g++ -o app src/main.cpp", (root / "Makefile").read_text())
        self.assertTrue((root / "src" / "main.cpp").exists())

    def test_python_family_keeps_python_stubs(self):
        root, result = self.scaffold_of("python-tool")
        stub = (root / "app" / "c1.py").read_text()
        self.assertIn("NotImplementedError", stub)
        self.assertIn("app/c1.py", result["stubs"])


if __name__ == "__main__":
    unittest.main()
