"""Change plans (CHG-1..3, spec 6.8), opening an existing project
(CHG-4, spec 6.9) and the bring-in flow (CHG-6) - the data layer behind
S14 and S26.

The person's request ranks the code map and the contract ledger to pick
candidates; a fresh planner session sees only those candidates (as
signatures) and returns a change plan; code works out the closure: every
piece that depends on a changed contract is rebuilt, and every check
that covers a changed piece runs again. A fix writes its failing check
first. Nothing on the person's own branch changes until they bring
changes in.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .projects import read_ledger, restore_point
from .jsonio import parse_json_loose

# The three kinds of change S14 offers (spec 3.3 wording).
CHANGE_KINDS = {
    "add": "Add something",
    "fix": "Fix a problem",
    "improve": "Improve it",
}

IMPROVE_GOALS = {
    "Add checks": "Reach 80% of the code covered by checks",
    "Write documentation": "Every public contract is documented",
    "Clean up the code": "No file exceeds 300 lines",
    "Make it faster": "Make this action at least 2 times faster",
}


@dataclass
class ChangePlan:
    kind: str
    request: str
    candidates: dict = field(default_factory=dict)  # files / contracts, ranked
    pieces_to_change: list = field(default_factory=list)
    new_pieces: list = field(default_factory=list)
    contracts_changed: list = field(default_factory=list)
    contracts_new: list = field(default_factory=list)
    checks_to_add: list = field(default_factory=list)
    rebuild: list = field(default_factory=list)  # the closure (CHG-3.4)
    checks_to_run: list = field(default_factory=list)
    problems: list = field(default_factory=list)
    error_message: str = ""  # CHG-2: the pasted error, for the failing check

    def to_dict(self) -> dict:
        return asdict(self)

    def summary_line(self, minutes: str = "") -> str:
        """The S14 card: what will change, in one plain line."""
        pieces = len(set(self.pieces_to_change) | set(self.rebuild))
        added = len(self.new_pieces)
        checks = len(self.checks_to_add)

        def count(number: int, word: str) -> str:
            return f"{number} {word}{'' if number == 1 else 's'}"

        parts = []
        if pieces:
            parts.append(f"change {count(pieces, 'piece')}")
        if added:
            parts.append(f"add {count(added, 'piece')}")
        if checks:
            parts.append(f"add {count(checks, 'check')}")
        if not parts:
            line = "This change needs nothing rebuilt"
        elif len(parts) == 1:
            line = f"This will {parts[0]}"
        else:
            line = "This will " + ", ".join(parts[:-1]) + " and " + parts[-1]
        return line + "." + (f" {minutes} (estimate)." if minutes else "")

    def clean(self) -> bool:
        """The blueprint checks (6.7) run on the change plan (CHG-3.3)."""
        return not self.problems


def _request_words(request: str) -> set:
    return set(re.findall(r"[a-z_]{3,}", request.lower()))


def candidates(request: str, code_map, max_files: int = 8) -> dict:
    """CHG-3.1: rank the code map and the contract ledger for a request."""
    words = _request_words(request)
    files = []
    for name in code_map.files():
        tokens = set(re.split(r"[._/\-]", name.lower()))
        if words & tokens:
            files.append(name)
    if not files:
        files = code_map.files()
    scored = code_map_rank(code_map, files)
    ranked_files = [f for f, _score in sorted(scored.items(), key=lambda kv: -kv[1])]
    return {"files": ranked_files[:max_files], "contracts": []}


def code_map_rank(code_map, seeds: list) -> dict:
    """The codemap rank, imported lazily so callers without it still work."""
    from .codemap import rank

    return rank(code_map, seeds)


def ledger_candidates(request: str, folder: Path, max_items: int = 6) -> list:
    """The contract-ledger half of CHG-3.1: contracts whose words match."""
    words = _request_words(request)
    ledger = read_ledger(folder)
    scored = []
    for cid, entry in ledger.items():
        signature_words = set(re.findall(r"[a-z_]{3,}", json_dumps(entry).lower()))
        overlap = len(words & signature_words)
        scored.append((overlap, cid, entry))
    scored.sort(key=lambda item: -item[0])
    return [
        {
            "id": cid,
            "signature": entry.get("signature", {}),
            "file": entry.get("file", ""),
            "piece": entry.get("piece", ""),
        }
        for _overlap, cid, entry in scored[:max_items]
    ]


def json_dumps(value) -> str:
    import json

    return json.dumps(value, sort_keys=True, default=str)


def plan_change(engine, request: str, kind: str, cand: dict,
                model: str = "mock", error_message: str = "",
                max_tries: int = 3) -> ChangePlan:
    """CHG-3.2: a fresh session sees only the candidates, as signatures.

    The engine's reply is parsed loosely and validated; an unreadable or
    empty plan is a problem on the plan, never a crash.
    """
    plan = ChangePlan(kind=kind, request=request, candidates=cand,
                      error_message=error_message)
    contracts = cand.get("contracts", [])
    signature_lines = [
        f"{c['id']} ({c['file']}): {json_dumps(c.get('signature', {}))}"
        for c in contracts
    ]
    prompt = (
        f"Request: {request}\n"
        f"Kind of change: {CHANGE_KINDS.get(kind, kind)}\n"
        "Only these contracts are in play (id, file, signature):\n"
        + ("\n".join(signature_lines) or "(none)")
        + "\nAnswer with JSON only: {\"pieces_to_change\": [ids], "
          "\"new_pieces\": [{\"title\", \"purpose\", \"files\"}], "
          "\"contracts_changed\": [ids], \"contracts_new\": [ids], "
          "\"checks_to_add\": [\"what each check verifies, in plain words\"]}."
    )
    from .adapters.messages import ChatRequest

    reply = ""
    for _ in range(max_tries):
        text = ""
        for chunk in engine.chat(ChatRequest(model=model, messages=[
            {"role": "user", "content": prompt},
        ])):
            if chunk.kind == "word" and chunk.text:
                text += chunk.text
            elif chunk.kind == "done":
                break
        reply = text
        try:
            data = parse_json_loose(text)
        except ValueError:
            continue  # an unreadable reply: try again, then record the problem
        if isinstance(data, dict) and data:
            plan.pieces_to_change = [
                p for p in data.get("pieces_to_change", []) if isinstance(p, str)
            ]
            plan.new_pieces = [
                p for p in data.get("new_pieces", []) if isinstance(p, dict)
            ]
            plan.contracts_changed = [
                c for c in data.get("contracts_changed", []) if isinstance(c, str)
            ]
            plan.contracts_new = [
                c for c in data.get("contracts_new", []) if isinstance(c, str)
            ]
            plan.checks_to_add = [
                c for c in data.get("checks_to_add", []) if isinstance(c, str)
            ]
            break
    else:
        plan.problems.append("The change plan could not be read after three tries.")
        return plan

    # The plan's checks (6.7 spirit, applied to the change plan).
    if not (plan.pieces_to_change or plan.new_pieces):
        plan.problems.append("The change plan does not name any piece to build.")
    known_pieces = {c.get("piece", "") for c in contracts if c.get("piece")}
    unknown = [p for p in plan.pieces_to_change if p not in known_pieces]
    if unknown and known_pieces:
        plan.problems.append(
            "The plan names pieces that are not in the project's contracts: "
            + ", ".join(unknown)
        )
    if kind == "fix" and not plan.checks_to_add:
        plan.problems.append(
            "A fix writes a failing check first; the plan adds no check."
        )
    if kind == "improve" and not plan.checks_to_add:
        plan.problems.append(
            "An improvement states its goal; the plan adds no check to measure it."
        )
    return plan


def closure(plan: ChangePlan, ledger: dict, checks: list) -> ChangePlan:
    """CHG-3.4: work out what must be rebuilt and re-checked.

    Every ledger contract whose piece is changed pulls its dependents in;
    every check that covers a changed piece runs again. Mutates and
    returns the plan so callers can chain it.
    """
    changed_pieces = set(plan.pieces_to_change) | set(plan.rebuild)
    # Contract closure: contracts recorded against a changed piece.
    for cid, entry in ledger.items():
        if entry.get("piece") in changed_pieces and cid not in plan.contracts_changed:
            plan.contracts_changed.append(cid)
    # Every contract that changed marks its piece for rebuild (transitively).
    frontier = list(plan.contracts_changed)
    seen = set()
    while frontier:
        cid = frontier.pop()
        if cid in seen:
            continue
        seen.add(cid)
        piece = (ledger.get(cid) or {}).get("piece", "")
        if piece and piece not in changed_pieces:
            changed_pieces.add(piece)
            plan.rebuild.append(piece)
            # the rebuilt piece's other contracts change with it
            for other_cid, entry in ledger.items():
                if entry.get("piece") == piece and other_cid not in seen:
                    frontier.append(other_cid)
                    if other_cid not in plan.contracts_changed:
                        plan.contracts_changed.append(other_cid)
    plan.rebuild = [p for p in plan.rebuild if p not in set(plan.pieces_to_change)]
    # Checks that cover a changed piece run again.
    for check in checks:
        covered = set(check.get("covers", [])) if isinstance(check, dict) else set()
        if covered & (changed_pieces | {p.get("id", "") for p in plan.new_pieces}):
            plan.checks_to_run.append(check.get("id", ""))
    plan.checks_to_run = [c for c in plan.checks_to_run if c]
    return plan


def fix_first_check(plan: ChangePlan) -> str:
    """CHG-2: the fix's failing check comes first, in plain words."""
    if plan.kind != "fix" or not plan.checks_to_add:
        return ""
    return f"{plan.checks_to_add[0]} - written first, failing until the fix lands."


def open_existing(folder: Path) -> dict:
    """CHG-4 (spec 6.9): read an existing project, honestly.

    Detects the language and tools from the project's own files, runs the
    project's checks as the baseline (in the trusted runner, when the
    folder carries them), reads the code map, and records everything in
    the project's hidden .studio folder. The work branch is created; the
    person's branch is never touched.
    """
    folder = Path(folder)
    if not folder.exists():
        raise FileNotFoundError(f"no project at {folder}")
    report = {
        "folder": str(folder),
        "language": "",
        "commands": {},
        "baseline": {"passed": [], "failed": [], "not_run": []},
        "branch": "",
        "version_history": "found" if (folder / ".git").exists() else "none",
        "problems": [],
    }
    manifest = None
    for name, stack_id in (("pyproject.toml", "python-tool"),
                           ("package.json", "node-web")):
        if (folder / name).exists():
            manifest = (name, stack_id)
            break
    if manifest is None:
        report["problems"].append(
            "No project manifest was found; the language and commands stay unknown."
        )
        language = ""
        stack_id = ""
    else:
        name, stack_id = manifest
        language = "Python" if name == "pyproject.toml" else "Node.js"
    report["language"] = language
    if stack_id:
        from .stacks import stack_for

        stack = stack_for(stack_id)
        report["commands"] = {
            "checks": list(stack.checks[0]) if stack.checks else [],
            "build": list(stack.build[0]) if stack.build else [],
        }
    # The code map and the reverse blueprint summary.
    from .codemap import build_map

    try:
        code_map = build_map(folder)
        report["files_read"] = len(code_map.files())
    except Exception as exc:  # noqa: BLE001 - recorded, never fatal
        code_map = None
        report["files_read"] = 0
        report["problems"].append(f"The code could not be read: {exc.__class__.__name__}")
    # The baseline: run the project's own checks when the folder has them.
    check_dir = ("tests_check" if (folder / "tests_check").exists()
                 else "tests" if (folder / "tests").exists() else "")
    if check_dir:
        from .sandbox import Sandbox, SandboxPaths
        from .runner import TrustedRunner

        sandbox = Sandbox(SandboxPaths(readable=[str(folder)],
                                       writable=[str(folder)], network=False))
        runner = TrustedRunner(folder, sandbox)
        command = ["python3", "-m", "unittest", "discover", "-s", check_dir, "-v"]
        try:
            result = runner.run_checks([], command, "unittest", 0, {})
            report["baseline"]["passed"] = result.passed
            report["baseline"]["failed"] = result.failed
        except Exception as exc:  # noqa: BLE001 - honest not-run
            report["baseline"]["not_run"].append(
                f"the checks did not run: {exc.__class__.__name__}"
            )
    else:
        report["baseline"]["not_run"].append("No check folder was found.")
    # The work branch: a separate copy; the person's branch is untouched.
    branch = _ensure_work_branch(folder)
    report["branch"] = branch
    # Record the report in the project's hidden folder.
    studio_dir = folder / ".studio"
    studio_dir.mkdir(exist_ok=True)
    (studio_dir / "existing_project.json").write_text(json_dumps(report))
    return report


def _ensure_work_branch(folder: Path) -> str:
    """Create (or reuse) the app's work branch; the person's branch stays."""
    import subprocess

    def git(*args: str) -> str:
        return subprocess.run(
            ["git", "-C", str(folder), *args], capture_output=True, text=True
        ).stdout.strip()

    if not (folder / ".git").exists():
        return ""
    branch = "local-agent-studio-work"
    existing = git("branch", "--list", branch)
    if not existing:
        git("branch", branch)
    return branch


def diff_summary(folder: Path) -> list:
    """CHG-6: the changed files between the work branch and the base."""
    import subprocess

    folder = Path(folder)
    if not (folder / ".git").exists():
        return []
    result = subprocess.run(
        ["git", "-C", str(folder), "diff", "--name-only",
         "master...local-agent-studio-work"],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        result = subprocess.run(
            ["git", "-C", str(folder), "diff", "--name-only",
             "main...local-agent-studio-work"],
            capture_output=True, text=True,
        )
    if result.returncode != 0:
        return []
    return [line for line in result.stdout.splitlines() if line.strip()]


def bring_in(folder: Path, selected: list) -> dict:
    """CHG-6: bring selected files from the work branch to the person's.

    Only the chosen files move; `Leave it` is selected=[] and moves
    nothing. The person's branch is the one checked out when this runs.
    """
    import subprocess

    folder = Path(folder)
    if not (folder / ".git").exists():
        return {"brought": [], "problem": "The project has no history."}
    brought = []
    for rel in selected:
        result = subprocess.run(
            ["git", "-C", str(folder), "checkout",
             "local-agent-studio-work", "--", rel],
            capture_output=True, text=True,
        )
        if result.returncode == 0:
            brought.append(rel)
    if brought:
        restore_point(folder, "Brought in changes from the studio's work branch")
    return {"brought": brought, "problem": ""}
