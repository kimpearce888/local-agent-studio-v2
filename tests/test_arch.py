"""Executable architecture checks (GAADS: enforce, do not merely describe).

Run standalone (`python3 tests/test_arch.py`) and in the test suite. The
dependency direction table is the project law; violations fail loudly with
the offending file and the rule that was broken.
"""

import ast
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    # Standalone use (`python3 tests/test_arch.py`) puts tests/ on the
    # path, not the repo root; add the root so the studio package imports.
    sys.path.insert(0, str(ROOT))

PACKAGE = ROOT / "studio"

# Allowed dependency direction (DEPENDENCY_RULES.md, section 1). The
# interface may compose the whole engine; every other edge must be listed.
ALLOWED = {
    "studio": set(),
    "studio.adapters": {"studio.words", "studio.tokens"},
    "studio.benchmark": {"studio.adapters", "studio.blueprint", "studio.build"},
    "studio.change": {
        "studio.adapters", "studio.codemap", "studio.jsonio", "studio.projects",
        "studio.runner", "studio.sandbox", "studio.stacks",
    },
    "studio.blueprint": {"studio.adapters", "studio.jsonio", "studio.tokens"},
    "studio.build": {
        "studio.adapters", "studio.blueprint", "studio.codemap", "studio.context",
        "studio.events", "studio.jsonio", "studio.projects", "studio.runner",
        "studio.sandbox", "studio.stacks", "studio.words", "studio.tokens",
    },
    "studio.catalog": set(),
    "studio.codemap": {"studio.tokens"},
    "studio.computer_check": {"studio.uv_bundle"},
    "studio.connections": {"studio.adapters", "studio.words"},
    "studio.engine_bundle": set(),
    "studio.engine_local": {"studio.adapters", "studio.engine_bundle", "studio.words"},
    "studio.estimation": set(),
    "studio.run_project": {"studio.sandbox"},
    "studio.sandbox": {"studio.uv_bundle"},
    "studio.suspend": set(),
    "studio.uv_bundle": set(),
    "studio.context": {"studio.blueprint", "studio.tokens"},
    "studio.depgate": set(),
    "studio.downloads": {"studio.adapters", "studio.words"},
    "studio.estimation": set(),
    "studio.events": set(),
    "studio.jsonio": set(),
    "studio.models": {"studio.catalog", "studio.words"},
    "studio.paths": set(),
    "studio.problems": {"studio.words"},
    "studio.projects": {"studio.blueprint", "studio.stacks"},
    "studio.results": set(),
    "studio.runner": {"studio.sandbox"},
    "studio.storage": {"studio.events"},
    "studio.tokens": set(),
    "studio.words": set(),
}


def module_of(path: Path) -> str:
    rel = path.relative_to(ROOT).with_suffix("")
    parts = list(rel.parts)
    if parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def top(name: str) -> str:
    """Truncate a studio module name to its top-level component."""
    parts = name.split(".")
    if parts[0] != "studio":
        return ""
    return ".".join(parts[:2])


def resolve_import(path: Path, node: ast.ImportFrom) -> str:
    """Resolve an import (absolute or relative) to a studio module name.

    For a module, one package part is dropped per level step (its package
    is its directory). For a package ``__init__.py``, the package is the
    module itself, so level 1 stays inside it.
    """
    package_parts = module_of(path).split(".")
    if not node.level:
        return node.module or ""
    drop = node.level if path.name != "__init__.py" else node.level - 1
    base = package_parts[: len(package_parts) - drop]
    prefix = ".".join(base)
    full = ".".join(p for p in (prefix, node.module) if p)
    return full


def collect_edges():
    edges = []
    for path in PACKAGE.rglob("*.py"):
        source = top(module_of(path))
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    target = top(alias.name)
                    if target and target != source:
                        edges.append((source, target, path))
            elif isinstance(node, ast.ImportFrom):
                if node.module == "__future__":
                    continue
                target = top(resolve_import(path, node))
                if target and target != source:
                    edges.append((source, target, path))
    return edges


class TestDependencyDirection(unittest.TestCase):
    def test_no_module_imports_the_interface(self):
        """Only the interface composes the engine; nothing depends on the ui."""
        for source, target, path in collect_edges():
            self.assertFalse(
                target == "studio.ui" and source != "studio.ui",
                f"{path.name} imports the interface ({source} -> {target})",
            )

    def test_adapters_stay_leaflike(self):
        """The adapter layer speaks to engines, never to the build engine."""
        for source, target, path in collect_edges():
            if source == "studio.adapters":
                self.assertIn(
                    target, ALLOWED["studio.adapters"],
                    f"{path.name}: adapters must not import {target}",
                )

    def test_import_edges_are_declared(self):
        """Every edge is either listed in ALLOWED or is the ui composing the app."""
        for source, target, path in collect_edges():
            if source == "studio.ui":
                continue  # the interface may compose the whole engine
            allowed = ALLOWED.get(source, set())
            self.assertIn(
                target, allowed,
                f"{path.name}: {source} -> {target} is not a declared dependency",
            )

    def test_no_cycles_between_core_modules(self):
        edges = {(s, t) for s, t, _ in collect_edges() if s != "studio.ui"}
        graph = {}
        for s, t in edges:
            graph.setdefault(s, set()).add(t)
        state = {}

        def visit(node, stack):
            if state.get(node) == 1:
                return stack[stack.index(node):]
            if state.get(node) == 2:
                return None
            state[node] = 1
            stack.append(node)
            for nxt in graph.get(node, ()):
                cycle = visit(nxt, stack)
                if cycle:
                    return cycle
            state[node] = 2
            stack.pop()
            return None

        for node in sorted(graph):
            cycle = visit(node, [])
            self.assertIsNone(cycle, f"circular dependency: {' -> '.join(cycle or [])}")

    def test_only_adapters_speak_http(self):
        """Only the adapters layer may open network connections (SAF-3)."""
        forbidden = ("urllib.request", "http.client", "socket")
        for path in PACKAGE.rglob("*.py"):
            source = top(module_of(path))
            if source == "studio.adapters":
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertNotIn(
                            alias.name, forbidden,
                            f"{path.name}: {source} imports {alias.name}",
                        )
                elif isinstance(node, ast.ImportFrom):
                    self.assertNotIn(
                        node.module, forbidden,
                        f"{path.name}: {source} imports {node.module}",
                    )

    def test_no_free_form_shell_anywhere(self):
        """No module may spawn a shell (SAF-1): argv arrays only."""
        for path in PACKAGE.rglob("*.py"):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("shell=True", text, f"{path.name} uses shell=True")
            for bad in ("os.system(", "popen("):
                self.assertNotIn(bad, text, f"{path.name} uses {bad}")


class TestImports(unittest.TestCase):
    def test_engine_modules_import_cleanly(self):
        """The whole package imports without a display (no hidden GI needs)."""
        import importlib

        for path in sorted(PACKAGE.rglob("*.py")):
            rel = path.relative_to(ROOT).with_suffix("")
            parts = [p for p in rel.parts if p != "__init__"]
            if not parts or parts[0] == "ui":
                continue
            importlib.import_module(".".join(parts))

    def test_ui_imports_without_gtk(self):
        """studio.ui is importable everywhere; the GTK guard is honest."""
        from studio.ui import app as ui_app

        self.assertIsInstance(ui_app.HAVE_GTK, bool)


if __name__ == "__main__":
    unittest.main()
