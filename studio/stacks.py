"""Project kinds and their runbooks (spec 8.4, SAF-1, BLD-11).

Each kind has the allowed command templates: setup, format, build or type
check, checks, run. Templates take only the arguments the runbook defines -
there is no free-form shell anywhere in the product.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Stack:
    id: str
    kind: str  # the project kind
    plain_name: str  # 'A website with a small Python server'
    setup: list = field(default_factory=list)
    format: list = field(default_factory=list)
    build: list = field(default_factory=list)
    checks: list = field(default_factory=list)
    run: list = field(default_factory=list)
    check_counter: str = "pytest"  # counting adapter for the trusted runner
    gates: tuple = ()  # verification gates by kind (spec 6.18)

    def allowed_executables(self) -> list:
        return [
            cmd[0]
            for group in (self.setup, self.format, self.build, self.checks, self.run)
            for cmd in group
            if cmd
        ]


STACKS = {
    "python-tool": Stack(
        id="python-tool",
        kind="Python program or tool",
        plain_name="A Python program or tool",
        setup=[["uv", "sync"]],
        format=[["ruff", "format", "."]],
        build=[["ruff", "check", "."]],
        checks=[["pytest", "-q"]],
        run=[["python", "-m", "app"]],
        check_counter="pytest",
        gates=("builds_and_starts", "contract_checks", "integration_checks", "acceptance_checks"),
    ),
    "python-cli": Stack(
        id="python-cli",
        kind="Command-line tool",
        plain_name="A command-line tool",
        setup=[["uv", "sync"]],
        format=[["ruff", "format", "."]],
        build=[["ruff", "check", "."]],
        checks=[["pytest", "-q"]],
        run=[["python", "-m", "app"]],
        check_counter="pytest",
        gates=("starts_and_shows_help", "readme_examples", "acceptance_checks"),
    ),
    "python-gtk-app": Stack(
        id="python-gtk-app",
        kind="Linux desktop app",
        plain_name="A desktop app with Python and GTK",
        setup=[["uv", "sync"]],
        format=[["ruff", "format", "."]],
        build=[["ruff", "check", "."]],
        checks=[["pytest", "-q"]],
        run=[["python", "-m", "app"]],
        check_counter="pytest",
        gates=("starts_and_closes_cleanly", "logic_checks", "acceptance_checks"),
    ),
    "website-python": Stack(
        id="website-python",
        kind="Website or web app",
        plain_name="A website with a small Python server and a simple data store",
        setup=[["uv", "sync"]],
        format=[["ruff", "format", "."]],
        build=[["python", "-m", "compileall", "-q", "."]],
        checks=[["pytest", "-q"]],
        run=[["python", "-m", "app"]],
        check_counter="pytest",
        gates=("pages_load", "scripts_without_errors", "acceptance_checks", "links_work"),
    ),
    "website-static": Stack(
        id="website-static",
        kind="Website or web app",
        plain_name="A static website",
        format=[["npx", "prettier", "--check", "."]],
        build=[["node", "--check", "main.js"]],
        checks=[["node", "--test"]],
        run=[["python", "-m", "http.server", "8000"]],
        check_counter="unittest",
        gates=("pages_load", "scripts_without_errors", "acceptance_checks"),
    ),
    "node-api": Stack(
        id="node-api",
        kind="Node.js app or API",
        plain_name="A Node.js app",
        setup=[["npm", "install"]],
        format=[["npx", "prettier", "--check", "."]],
        build=[["node", "--check", "index.js"]],
        checks=[["node", "--test"]],
        run=[["node", "index.js"]],
        check_counter="unittest",
        gates=("starts", "endpoints_answer_as_contract", "acceptance_checks"),
    ),
    "game-python": Stack(
        id="game-python",
        kind="2D game",
        plain_name="A small game in Python",
        setup=[["uv", "sync"]],
        format=[["ruff", "format", "."]],
        build=[["ruff", "check", "."]],
        checks=[["pytest", "-q"]],
        run=[["python", "-m", "app"]],
        check_counter="pytest",
        gates=("starts", "runs_300_steps_through_test_hooks", "rules_checks"),
    ),
    "library-python": Stack(
        id="library-python",
        kind="Library",
        plain_name="A Python library",
        setup=[["uv", "sync"]],
        format=[["ruff", "format", "."]],
        build=[["ruff", "check", "."]],
        checks=[["pytest", "-q"]],
        run=[["python", "-c", "import package"]],
        check_counter="pytest",
        gates=("imports_cleanly", "examples_run", "acceptance_checks"),
    ),
    "go-tool": Stack(
        id="go-tool",
        kind="Other languages",
        plain_name="A tool in Go",
        format=[["gofmt", "-l", "."]],
        build=[["go", "build", "./..."]],
        checks=[["go", "test", "./..."]],
        run=[["./app"]],
        check_counter="unittest",
        gates=("own_build_and_checks",),
    ),
    "rust-tool": Stack(
        id="rust-tool",
        kind="Other languages",
        plain_name="A tool in Rust",
        format=[["cargo", "fmt", "--check"]],
        build=[["cargo", "build"]],
        checks=[["cargo", "test"]],
        run=[["./target/release/app"]],
        check_counter="unittest",
        gates=("own_build_and_checks",),
    ),
    "c-tool": Stack(
        id="c-tool",
        kind="Other languages",
        plain_name="A tool in C",
        build=[["make"]],
        checks=[["make", "test"]],
        run=[["./app"]],
        check_counter="unittest",
        gates=("own_build_and_checks",),
    ),
    "cpp-tool": Stack(
        id="cpp-tool",
        kind="Other languages",
        plain_name="A tool in C++",
        build=[["make"]],
        checks=[["make", "test"]],
        run=[["./app"]],
        check_counter="unittest",
        gates=("own_build_and_checks",),
    ),
}


def stack_for(stack_id: str) -> Stack:
    if stack_id not in STACKS:
        raise KeyError(f"unknown stack: {stack_id}")
    return STACKS[stack_id]


def not_checked_items(kind: str) -> list:
    """The always-present 'what was not checked' items per kind (spec 6.18)."""
    table = {
        "Website or web app": ["How it looks in each browser and on a phone"],
        "Command-line tool": ["Behavior with unusual input not covered by a check"],
        "Linux desktop app": ["Layout and appearance"],
        "2D game": ["How it feels to play"],
        "Library": ["Use with other libraries"],
        "Node.js app or API": ["Load and long-running behavior"],
        "Python program or tool": ["Behavior with very large amounts of data"],
        "Other languages": ["Everything, when the project has no check runner"],
    }
    return table.get(kind, [])


__all__ = ["Stack", "STACKS", "stack_for", "not_checked_items"]
