"""Project folders: rules, scaffold and version history (spec 6.10, SAF-6).

The project folder is created where the person chooses (default Projects,
then the project's name), starts with version history from the first
minute, and opens normally in any editor and file manager. Home folders,
system folders and other projects are refused as project locations.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from .blueprint.model import Blueprint
from .stacks import stack_for

STUDIO_DIR = ".studio"
STUB_SUFFIX = ".py"
# COM-4: the AI-assistance notice ships in every generated README by
# default; the same words are used on the save-and-share screen.
AI_NOTICE = "Parts of this software were written with AI assistance."


class FolderRefused(Exception):
    """SAF-6 with the spec's message."""

    def __init__(self, reason: str):
        self.reason = reason
        super().__init__(reason)


def validate_project_folder(path: Path, known_projects: list = None) -> Path:
    """Refuse a home folder, a system folder or another project (SAF-6)."""
    resolved = Path(path).resolve()
    home = Path.home().resolve()
    if resolved == home or resolved == home.parent:
        raise FolderRefused(
            "This folder can't be used. Choose the folder that holds one project."
        )
    system_prefixes = ("/etc", "/usr", "/var", "/bin", "/sbin", "/lib", "/boot", "/dev", "/proc", "/sys")
    text = str(resolved)
    if any(text == p or text.startswith(p + "/") for p in system_prefixes):
        raise FolderRefused(
            "This folder can't be used. Choose the folder that holds one project."
        )
    for other in known_projects or []:
        if Path(other).resolve() in (resolved, *resolved.parents):
            raise FolderRefused(
                "This folder can't be used. Choose the folder that holds one project."
            )
    if (resolved / STUDIO_DIR).exists():
        raise FolderRefused(
            "This folder can't be used. Choose the folder that holds one project."
        )
    return resolved


def git_available() -> bool:
    try:
        subprocess.run(["git", "--version"], capture_output=True, timeout=5)
        return True
    except (OSError, subprocess.TimeoutExpired):
        return False


def init_history(folder: Path) -> bool:
    """Start version history from the first minute (REQ-8)."""
    if not git_available():
        return False
    subprocess.run(["git", "init", "-q"], cwd=folder, capture_output=True)
    ignore = folder / ".gitignore"
    if not ignore.exists():
        ignore.write_text("__pycache__/\n*.pyc\n.venv/\nnode_modules/\n.tmp/\n")
    subprocess.run(["git", "add", "-A"], cwd=folder, capture_output=True)
    subprocess.run(
        ["git", "-c", "user.name=Local Agent Studio", "-c", "user.email=studio@local",
         "commit", "-q", "-m", "Project created"],
        cwd=folder, capture_output=True,
    )
    return True


def restore_point(folder: Path, message: str) -> bool:
    """Make a restore point with a plain message (BLD-8)."""
    if not git_available() or not (folder / ".git").exists():
        return False
    subprocess.run(["git", "add", "-A"], cwd=folder, capture_output=True)
    committed = subprocess.run(
        ["git", "-c", "user.name=Local Agent Studio", "-c", "user.email=studio@local",
         "commit", "-q", "-m", message],
        cwd=folder, capture_output=True,
    )
    if committed.returncode == 0:
        return True
    # Nothing to commit is not an error.
    return b"nothing to commit" in committed.stderr + committed.stdout


def git_history(folder: Path, limit: int = 50) -> list:
    """Restore points as a timeline with plain messages (CODE-3)."""
    if not (folder / ".git").exists():
        return []
    proc = subprocess.run(
        ["git", "log", f"-n{limit}", "--pretty=%H%x1f%ct%x1f%s"],
        cwd=folder, capture_output=True, text=True,
    )
    history = []
    for line in proc.stdout.splitlines():
        parts = line.split("\x1f")
        if len(parts) == 3:
            history.append({"hash": parts[0], "time": int(parts[1]), "message": parts[2]})
    return history


def git_diff(folder: Path, from_ref: str, to_ref: str = "HEAD") -> str:
    """A diff view for every restore point (CODE-2)."""
    proc = subprocess.run(
        ["git", "diff", from_ref, to_ref], cwd=folder, capture_output=True, text=True
    )
    return proc.stdout


def _contract_stub_text(contract, language: str) -> str:
    """A typed stub in the stack's own language, honest about not being
    implemented. The Python form stays Contract.stub_text(); this renders
    the same contract for the other families."""
    name = contract.signature.get("name", contract.name)
    if language == "js":
        return (
            f"// Contract {contract.name} ({contract.id}) - offered by part "
            f"{contract.part}.\nfunction {name}() {{\n"
            '  throw new Error("not implemented");\n}\n\n'
            f"module.exports = {{ {name} }};\n"
        )
    if language == "go":
        go_name = "".join(word.capitalize() for word in name.split("_"))
        return (
            f"// Contract {contract.name} ({contract.id}) - offered by part "
            f"{contract.part}.\npackage app\n\nfunc {go_name}() {{\n"
            '\tpanic("not implemented")\n}\n'
        )
    if language == "rust":
        return (
            f"// Contract {contract.name} ({contract.id}) - offered by part "
            f"{contract.part}.\npub fn {name}() {{\n    todo!();\n}}\n"
        )
    if language in ("c", "cpp"):
        return (
            f"/* Contract {contract.name} ({contract.id}) - offered by part "
            f"{contract.part}. */\n"
            f"int {name}(void) {{\n"
            f"    /* not implemented */\n"
            f"    return -1;\n"
            f"}}\n"
        )
    return contract.stub_text()


def _stack_layout(stack_id: str) -> dict:
    """The per-family scaffold shapes: entry files, tool config, the
    contract-stub folder and language (Python keeps its own branch)."""
    layouts = {
        "node-api": {
            "language": "js",
            "ext": "js",
            "stub_dir": "app",
            "files": {
                "package.json": (
                    '{\n  "name": "app",\n  "version": "0.1.0",\n'
                    '  "type": "commonjs"\n}\n'
                ),
                "index.js": "// index.js - the app starts here.\n",
            },
        },
        "website-static": {
            "language": "js",
            "ext": "js",
            "stub_dir": "app",
            "files": {
                "index.html": (
                    "<!doctype html>\n<html>\n<head>\n"
                    '  <meta charset="utf-8">\n'
                    "  <title>App</title>\n</head>\n<body>\n"
                    '  <script src="main.js"></script>\n</body>\n</html>\n'
                ),
                "main.js": "// main.js - the page's behaviour starts here.\n",
            },
        },
        "go-tool": {
            "language": "go",
            "ext": "go",
            "stub_dir": "app",
            "files": {
                "go.mod": "module app\n\ngo 1.21\n",
                "main.go": "package main\n\nfunc main() {\n}\n",
            },
        },
        "rust-tool": {
            "language": "rust",
            "ext": "rs",
            "stub_dir": "src",
            "files": {
                "Cargo.toml": (
                    "[package]\nname = \"app\"\nversion = \"0.1.0\"\n"
                    "edition = \"2021\"\n"
                ),
                "src/main.rs": "fn main() {\n}\n",
            },
        },
        "c-tool": {
            "language": "c",
            "ext": "c",
            "stub_dir": "src",
            "files": {
                "Makefile": (
                    "all:\n"
                    "\tgcc -o app src/main.c\n\n"
                    "test:\n"
                    '\t@echo "no checks yet"\n\n'
                    ".PHONY: all test\n"
                ),
                "src/main.c": "int main(void) {\n    return 0;\n}\n",
            },
        },
        "cpp-tool": {
            "language": "cpp",
            "ext": "cpp",
            "stub_dir": "src",
            "files": {
                "Makefile": (
                    "all:\n"
                    "\tg++ -o app src/main.cpp\n\n"
                    "test:\n"
                    '\t@echo "no checks yet"\n\n'
                    ".PHONY: all test\n"
                ),
                "src/main.cpp": "int main() {\n    return 0;\n}\n",
            },
        },
    }
    return layouts.get(stack_id, {"language": "py", "ext": "py", "stub_dir": "app", "files": {}})


def scaffold(folder: Path, bp: Blueprint) -> dict:
    """Create the project by code, not a model (spec 6.10, BLD-1)."""
    stack = stack_for(bp.stack)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / STUDIO_DIR).mkdir(exist_ok=True)

    # 2. The stack's template: source layout, check folder, tool config,
    #    and the README skeleton. The AI-assistance notice ships in it by
    #    default (COM-4); removing it is the person's one-file edit.
    created = []
    (folder / "README.md").write_text(
        f"# {bp.name}\n\n"
        f"{AI_NOTICE}\n\n"
        "Generated by Local Agent Studio. Review everything before use.\n"
    )
    created.append("README.md")
    if bp.stack.startswith("python"):
        (folder / "app").mkdir(exist_ok=True)
        (folder / "app" / "__init__.py").write_text('"""The application."""\n')
        (folder / "tests").mkdir(exist_ok=True)
        (folder / "tests" / "__init__.py").write_text("")
        pyproject = folder / "pyproject.toml"
        if not pyproject.exists():
            pyproject.write_text(
                '[project]\nname = "app"\nversion = "0.1.0"\n'
                'requires-python = ">=3.10"\ndependencies = []\n'
            )
        created += ["app/", "tests/", "pyproject.toml"]
    else:
        layout = _stack_layout(bp.stack)
        for rel, text in layout["files"].items():
            path = folder / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        created += [f"{rel}*" for rel in layout["files"]]
        # The contract-stub folder exists even before any contract does.
        (folder / layout["stub_dir"]).mkdir(parents=True, exist_ok=True)

    # 3. The hidden .studio folder: blueprint, ledger, conventions.
    (folder / STUDIO_DIR / "blueprint.json").write_text(bp.to_json())
    (folder / STUDIO_DIR / "ledger.json").write_text("{}")
    conventions = (
        f"# Conventions for {bp.name}\n\n"
        f"- Language and tools: {stack.plain_name}\n"
        "- Naming: snake_case for files and functions, PascalCase for classes\n"
        "- Every file stays under 300 lines\n"
        "- Errors: raise with a plain message; never swallow a failure\n"
        f"- Format command: {' '.join(stack.format[0]) if stack.format else 'none'}\n"
    )
    (folder / STUDIO_DIR / "conventions.md").write_text(conventions)

    # 4. Every contract as a typed stub in the stack's own language.
    layout = _stack_layout(bp.stack)
    stub_dir = folder / layout["stub_dir"]
    stub_files = []
    for contract in bp.contracts:
        target = stub_dir / f"{contract.id}.{layout['ext']}"
        target.write_text(_contract_stub_text(contract, layout["language"]))
        stub_files.append(target.relative_to(folder).as_posix())
        created.append(target.name)

    # 5. A first restore point.
    init_history(folder)

    return {"created": created, "stubs": stub_files}


def write_ledger(folder: Path, entries: dict) -> None:
    """The contract ledger (spec 7.2) - extracted from the code, not the helper."""
    import json

    path = folder / STUDIO_DIR / "ledger.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(entries, sort_keys=True, indent=2))


def read_ledger(folder: Path) -> dict:
    import json

    path = folder / STUDIO_DIR / "ledger.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text())


def secret_scan(folder: Path, changed_files: list) -> list:
    """SAF-7: a scan before every restore point blocks anything secret-like.

    The patterns catch the common shapes: keys and passwords assigned in
    code, private key blocks of the kind kept under ``~/.ssh``, and the
    token formats of the big forges. A hit keeps the file out of the
    restore point and names it under Details.
    """
    import re

    patterns = (
        re.compile(r"(?i)(api[_-]?key|secret|password|token)\s*[=:]\s*['\"][^'\"]{8,}['\"]"),
        re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"),
        re.compile(r"ghp_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,}"),
    )
    found = []
    for rel in changed_files:
        path = folder / rel
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for pattern in patterns:
            if pattern.search(text):
                found.append(rel)
                break
    return found


def slugify(name: str) -> str:
    """A folder-safe slug: letters and digits, dashes between."""
    slug = "".join(ch if ch.isalnum() else "-" for ch in name.lower()).strip("-")
    return slug or "project"


def rename_project(store, folder: Path, project_id: str, new_name: str) -> Path:
    """S15's Rename: a new slug, the folder moved, the record follows.

    The new folder must not collide with another project (FolderRefused
    otherwise); the store record carries the new name and folder.
    """
    folder = Path(folder)
    known = [p["folder"] for p in store.projects() if p["id"] != project_id]
    target = validate_project_folder(folder.parent / slugify(new_name),
                                     known_projects=known)
    if target == folder.resolve():
        return folder  # the name changed but the folder slug did not
    folder.rename(target)
    from datetime import datetime, timezone

    store.rename_project(project_id, new_name, str(target),
                         datetime.now(timezone.utc).isoformat())
    return target


def archive_project(store, project_id: str) -> bool:
    """S15's Archive: out of the lists, the folder untouched."""
    from datetime import datetime, timezone

    return store.archive_project(project_id,
                                 datetime.now(timezone.utc).isoformat())


def folder_size(path: Path) -> int:
    """The size of a project folder in bytes; 0 when it isn't there."""
    path = Path(path)
    if not path.exists():
        return 0
    total = 0
    for current, _dirs, files in os.walk(path):
        for name in files:
            try:
                total += (Path(current) / name).stat().st_size
            except OSError:
                continue  # a file that vanished mid-walk
    return total


__all__ = [
    "FolderRefused",
    "validate_project_folder",
    "folder_size",
    "scaffold",
    "init_history",
    "restore_point",
    "restore_snapshot",
    "git_history",
    "git_diff",
    "write_ledger",
    "read_ledger",
    "secret_scan",
    "STUDIO_DIR",
]


def restore_snapshot(folder, ref: str) -> dict:
    """BPR-14: restore the project tree to an earlier recorded version
    (a git restore point). The history keeps everything; the working
    tree goes back to the chosen version."""
    folder = Path(folder)
    if not (folder / ".git").exists():
        raise FolderRefused("This project has no history to restore from.")
    verify = subprocess.run(
        ["git", "rev-parse", "--verify", ref], cwd=str(folder),
        capture_output=True, text=True)
    if verify.returncode != 0:
        raise FolderRefused("That version isn't in this project's history.")
    result = subprocess.run(
        ["git", "checkout", ref, "--", "."], cwd=str(folder),
        capture_output=True, text=True)
    if result.returncode != 0:
        raise FolderRefused("The restore didn't finish.")
    return {"ok": True, "restored_to": ref}
