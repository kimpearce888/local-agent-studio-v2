"""The code map (spec 6.6, BLD-4).

Parse every source file, extract definitions and references, build a file
graph, rank with personalised PageRank (damping 0.85) seeded by the files
in play, and render the best-ranked signatures until the budget fills.
Re-built incrementally: only files whose hash changed are re-parsed.
Languages without a dedicated parser fall back to an outline from common
patterns.
"""

from __future__ import annotations

import ast
import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path

DAMPING = 0.85
ITERATIONS = 30


@dataclass
class Symbol:
    file: str
    name: str
    kind: str  # function | class | method
    signature: str
    lineno: int
    description: str = ""


@dataclass
class CodeMap:
    symbols: list = field(default_factory=list)
    edges: dict = field(default_factory=dict)  # file -> set(files it references)
    hashes: dict = field(default_factory=dict)  # file -> content hash

    def files(self) -> list:
        return sorted(self.hashes)


def _file_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def extract_python(text: str, relpath: str) -> tuple:
    """Definitions and references from one Python file (stdlib ast)."""
    symbols: list = []
    references: set = set()
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return symbols, references

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = [a.arg for a in node.args.args]
            signature = f"def {node.name}({', '.join(args)})"
            doc = ast.get_docstring(node) or ""
            symbols.append(
                Symbol(relpath, node.name, "function", signature, node.lineno, doc.splitlines()[0] if doc else "")
            )
        elif isinstance(node, ast.ClassDef):
            symbols.append(
                Symbol(relpath, node.name, "class", f"class {node.name}", node.lineno, "")
            )
        elif isinstance(node, ast.Import):
            for alias in node.names:
                references.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                references.add(node.module)

    return symbols, references


def extract_generic(text: str, relpath: str) -> tuple:
    """Outline from common patterns, for languages without a parser here."""
    symbols: list = []
    references: set = set()
    for match in re.finditer(r"^\s*func(?:tion)?\s+([A-Za-z_]\w*)", text, re.M):
        symbols.append(Symbol(relpath, match.group(1), "function", f"func {match.group(1)}", 0))
    for match in re.finditer(r"^\s*(?:pub\s+)?fn\s+([A-Za-z_]\w*)", text, re.M):
        symbols.append(Symbol(relpath, match.group(1), "function", f"fn {match.group(1)}", 0))
    for match in re.finditer(r"^\s*class\s+([A-Za-z_]\w*)", text, re.M):
        symbols.append(Symbol(relpath, match.group(1), "class", f"class {match.group(1)}", 0))
    for match in re.finditer(r'^\s*(?:import|require|include)\s+.*?["\']([\w./-]+)["\']', text, re.M):
        references.add(match.group(1))
    return symbols, references


EXTRACTORS = {
    ".py": extract_python,
}


def build_map(root: Path, previous: Optional[CodeMap] = None) -> CodeMap:
    """Build the map incrementally: re-parse only files whose hash changed."""
    code_map = CodeMap()
    code_map.hashes = dict(previous.hashes) if previous else {}
    old_symbols_by_file: dict = {}
    old_edges: dict = {}
    if previous:
        for symbol in previous.symbols:
            old_symbols_by_file.setdefault(symbol.file, []).append(symbol)
        old_edges = {f: set(v) for f, v in previous.edges.items()}

    for path in sorted(Path(root).rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        if _skip(rel):
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        digest = _file_hash(text)
        if code_map.hashes.get(rel) == digest and rel in old_symbols_by_file:
            code_map.symbols.extend(old_symbols_by_file[rel])
            code_map.edges[rel] = old_edges.get(rel, set())
            continue
        code_map.hashes[rel] = digest
        extractor = EXTRACTORS.get(path.suffix, extract_generic)
        symbols, references = extractor(text, rel)
        code_map.symbols.extend(symbols)
        code_map.edges[rel] = references

    # Resolve references to files that exist in the map: full module paths
    # first, then the top-level package of the dotted path.
    module_of_file: dict = {}
    for f in code_map.hashes:
        if f.endswith(".py"):
            stem = f[:-3].replace("/", ".")
            module_of_file[stem] = f
            if stem.endswith(".__init__"):
                module_of_file[stem[: -len(".__init__")]] = f
    resolved: dict = {}
    for f, refs in code_map.edges.items():
        targets = set()
        for ref in refs:
            target = None
            if ref in module_of_file:
                target = module_of_file[ref]
            else:
                root = ref.split(".")[0]
                if root in module_of_file:
                    target = module_of_file[root]
            if target and target != f:
                targets.add(target)
        resolved[f] = targets
    code_map.edges = resolved
    return code_map


def _skip(rel: str) -> bool:
    parts = Path(rel).parts
    if any(p.startswith(".") for p in parts):
        return True
    if any(p in ("node_modules", "__pycache__", "venv", ".venv", "dist", "build") for p in parts):
        return True
    suffix = Path(rel).suffix.lower()
    return suffix not in {".py", ".js", ".ts", ".go", ".rs", ".c", ".h", ".cpp", ".hpp"}


def rank(code_map: CodeMap, seed_files: list) -> dict:
    """Personalised PageRank (damping 0.85) seeded on the files in play.

    The graph is treated as undirected, the way a repository map does it:
    both what a file depends on and what depends on it are relevant to the
    piece, so a hub file between the seed and its foundations ranks highest.
    """
    files = list(code_map.hashes)
    if not files:
        return {}
    index = {f: i for i, f in enumerate(files)}
    n = len(files)
    scores = [1.0 / n] * n
    seeds = {index[f] for f in seed_files if f in index}
    if not seeds:
        seeds = set(range(n))
    teleport = [0.0] * n
    for i in seeds:
        teleport[i] = 1.0 / len(seeds)
    neighbors: dict = {i: set() for i in range(n)}
    for f, i in index.items():
        for t in code_map.edges.get(f, ()):
            if t in index:
                neighbors[i].add(index[t])
                neighbors[index[t]].add(i)
    for _ in range(ITERATIONS):
        nxt = [0.0] * n
        for i in range(n):
            targets = neighbors[i]
            if targets:
                share = scores[i] / len(targets)
                for t in targets:
                    nxt[t] += share
        for i in range(n):
            nxt[i] = DAMPING * nxt[i] + (1 - DAMPING) * teleport[i]
        total = sum(nxt) or 1.0
        scores = [s / total for s in nxt]
    return {files[i]: scores[i] for i in range(n)}


def render(code_map: CodeMap, budget_tokens: int, seed_files: list, counter) -> str:
    """Signatures file by file in rank order until the budget fills (spec 6.6)."""
    scores = rank(code_map, seed_files)
    by_file: dict = {}
    for symbol in code_map.symbols:
        by_file.setdefault(symbol.file, []).append(symbol)
    order = sorted(by_file, key=lambda f: -scores.get(f, 0.0))

    lines = []
    used = 0
    for f in order:
        header = f"# {f}"
        cost = counter.count(header + "\n")
        if used + cost > budget_tokens:
            break
        lines.append(header)
        used += cost
        for symbol in by_file[f]:
            entry = f"{symbol.signature}"
            cost = counter.count(entry + "\n")
            if used + cost > budget_tokens:
                return "\n".join(lines)
            lines.append(entry)
            used += cost
    return "\n".join(lines)
