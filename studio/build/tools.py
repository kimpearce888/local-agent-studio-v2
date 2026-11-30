"""Helper abilities and the tool loop (spec 6.13, BLD-3/6).

The Builder works through these abilities only: read_file, find_symbol,
list_files, edit_file, run_checks. There is no shell and no network. Edits
are limited to the piece's own files and an allowlist of configuration
files; edits to check files, to .studio, or outside the project are
refused and reported. A session lasts at most 12 turns; the loop runs at
most 4 rounds and 8 calls per turn.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from ..codemap import CodeMap
from ..jsonio import parse_json_loose
from ..runner import TrustedRunner, trim_failure_output
from ..sandbox import Sandbox, SandboxPaths

MAX_ROUNDS = 4
MAX_CALLS_PER_TURN = 8
MAX_TURNS = 12

# An allowlist of configuration files the Builder may touch (spec 6.13).
CONFIG_ALLOWLIST = {
    "pyproject.toml",
    "package.json",
    "package-lock.json",
    "uv.lock",
    "requirements.txt",
    "Makefile",
    "app/__init__.py",
}

READ_ONLY_MARKERS = ("tests/checks", ".studio/")


@dataclass
class ToolCall:
    name: str
    args: dict
    raw: str


@dataclass
class ToolResult:
    ok: bool
    text: str
    refused: bool = False


class BuilderTools:
    """The five abilities, jailed to the piece (spec 6.13)."""

    def __init__(
        self,
        folder: Path,
        piece_files: list,
        codemap: Optional[CodeMap] = None,
        check_files: Optional[list] = None,
        runner: Optional[TrustedRunner] = None,
    ):
        self.folder = Path(folder)
        self.allowed = set(piece_files) | CONFIG_ALLOWLIST
        self.check_files = set(check_files or [])
        self.codemap = codemap
        self.runner = runner or TrustedRunner(
            self.folder,
            Sandbox(
                SandboxPaths(readable=[str(self.folder)], writable=[str(self.folder)], network=False)
            ),
        )
        self.audit: list = []

    # -- refusals ------------------------------------------------------------

    def _guard_edit(self, rel: str) -> Optional[str]:
        path = (self.folder / rel).resolve()
        if not str(path).startswith(str(self.folder.resolve())):
            return "the file is outside the project"
        normalized = Path(rel).as_posix()
        if normalized in self.check_files or any(
            normalized.startswith(marker) or "/tests/" in f"/{normalized}"
            for marker in READ_ONLY_MARKERS
        ):
            return "check files are read-only; a builder can never change them"
        if normalized.startswith(".studio/"):
            return "the plan files are read-only"
        if normalized not in self.allowed:
            return f"{normalized} is not one of this piece's files"
        return None

    # -- abilities -------------------------------------------------------------

    def read_file(self, rel: str, start: int = None, end: int = None) -> ToolResult:
        path = (self.folder / rel).resolve()
        if not str(path).startswith(str(self.folder.resolve())):
            return ToolResult(False, "reading outside the project is refused", refused=True)
        if not path.is_file():
            return ToolResult(False, f"{rel} does not exist")
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        if start is not None or end is not None:
            start = max(1, start or 1)
            end = min(len(lines), end or len(lines))
            text = "\n".join(lines[start - 1 : end])
            return ToolResult(True, f"lines {start}-{end} of {rel}:\n{text}")
        return ToolResult(True, f"{rel}:\n" + "\n".join(lines))

    def find_symbol(self, name: str) -> ToolResult:
        if not self.codemap:
            return ToolResult(False, "no code map is loaded")
        hits = [s for s in self.codemap.symbols if s.name == name]
        if not hits:
            return ToolResult(False, f"{name} is not defined anywhere the map knows")
        lines = [
            f"{s.kind} {s.name} in {s.file} (line {s.lineno}): {s.signature}"
            for s in hits
        ]
        return ToolResult(True, "\n".join(lines))

    def list_files(self, folder: str = ".") -> ToolResult:
        base = (self.folder / folder).resolve()
        if not str(base).startswith(str(self.folder.resolve())):
            return ToolResult(False, "listing outside the project is refused", refused=True)
        entries = []
        for path in sorted(base.rglob("*")):
            if path.is_file() and ".studio" not in path.parts and "__pycache__" not in path.parts:
                entries.append(path.relative_to(self.folder).as_posix())
            if len(entries) >= 1000:
                break
        return ToolResult(True, "\n".join(entries))

    def edit_file(self, rel: str, new_content: str = "", search: str = "", replace: str = "") -> ToolResult:
        reason = self._guard_edit(rel)
        if reason:
            self.audit.append({"tool": "edit_file", "file": rel, "refused": reason})
            return ToolResult(False, reason, refused=True)
        path = self.folder / rel
        if search:
            current = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
            if search not in current:
                return ToolResult(False, "the search block was not found in the file")
            path.write_text(current.replace(search, replace, 1), encoding="utf-8")
            return ToolResult(True, f"edited {rel} by search-and-replace")
        if not new_content:
            return ToolResult(False, "nothing to write")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(new_content, encoding="utf-8")
        return ToolResult(True, f"wrote {rel}")

    def run_checks(self, command: list) -> ToolResult:
        result = self.runner.run_class(command, "check")
        text = trim_failure_output(result["stdout"] + "\n" + result["stderr"])
        return ToolResult(result["returncode"] == 0, text)


def parse_tool_calls(text: str) -> list:
    """Tool calls from a model reply.

    The engine accepts bare one-line JSON objects (the measured idiom real
    models emit), the wrapped form, and nothing else - any other line is
    read as the final message. A call is a JSON object naming a tool.
    """
    calls: list = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("{"):
            continue
        try:
            data = json.loads(stripped)
        except json.JSONDecodeError:
            continue
        if not isinstance(data, dict):
            continue
        name = data.get("tool") or data.get("tool_call") or data.get("ability")
        if isinstance(name, str) and name:
            args = data.get("args") or {k: v for k, v in data.items() if k not in ("tool", "tool_call", "ability")}
            calls.append(ToolCall(name=name, args=args if isinstance(args, dict) else {}, raw=stripped))
    return calls


@dataclass
class ToolLoopResult:
    final_text: str
    calls: list = field(default_factory=list)
    refusals: list = field(default_factory=list)
    rounds: int = 0


class ToolLoop:
    """Give the model its abilities; every result is visible to it."""

    ABILITY_SCHEMAS = {
        "read_file": "read a project file: {\"tool\": \"read_file\", \"file\": \"path\", \"start\": 1, \"end\": 50}",
        "find_symbol": "ask where a name is defined: {\"tool\": \"find_symbol\", \"name\": \"the_name\"}",
        "list_files": "list files: {\"tool\": \"list_files\", \"folder\": \".\"}",
        "edit_file": "change a file: {\"tool\": \"edit_file\", \"file\": \"path\", \"search\": \"old\", \"replace\": \"new\"} or {\"tool\": \"edit_file\", \"file\": \"path\", \"content\": \"whole new file\"}",
        "run_checks": "run the checks: {\"tool\": \"run_checks\", \"command\": [\"pytest\", \"-q\"]}",
    }

    def __init__(self, tools: BuilderTools):
        self.tools = tools

    def run(self, engine, model: str, messages: list) -> ToolLoopResult:
        result = ToolLoopResult(final_text="")
        conversation = list(messages)
        for _ in range(MAX_ROUNDS):
            result.rounds += 1
            if len(conversation) > MAX_TURNS:
                break
            reply = self._chat(engine, model, conversation)
            calls = parse_tool_calls(reply)
            if not calls:
                result.final_text = reply
                return result
            # Give the model another round with every result visible.
            conversation.append({"role": "assistant", "content": reply})
            for call in calls[:MAX_CALLS_PER_TURN]:
                result.calls.append(call)
                outcome = self._execute(call)
                if outcome.refused:
                    result.refusals.append(outcome.text)
                conversation.append(
                    {"role": "tool", "name": f"call_{len(result.calls)}", "content": outcome.text}
                )
        result.final_text = reply if not result.final_text else result.final_text
        return result

    def _chat(self, engine, model: str, conversation: list) -> str:
        from ..adapters.messages import ChatRequest, Message

        request = ChatRequest(
            model=model,
            messages=[Message(**m) if isinstance(m, dict) else m for m in conversation],
            max_tokens=4096,
            stream=False,
        )
        parts = []
        for chunk in engine.chat(request):
            if chunk.kind == "word":
                parts.append(chunk.text)
            elif chunk.kind == "done":
                break
        return "".join(parts)

    def _execute(self, call: ToolCall) -> ToolResult:
        tools = self.tools
        if call.name == "read_file":
            return tools.read_file(call.args.get("file", ""), call.args.get("start"), call.args.get("end"))
        if call.name == "find_symbol":
            return tools.find_symbol(call.args.get("name", ""))
        if call.name == "list_files":
            return tools.list_files(call.args.get("folder", "."))
        if call.name == "edit_file":
            return tools.edit_file(
                call.args.get("file", ""),
                new_content=call.args.get("content", ""),
                search=call.args.get("search", ""),
                replace=call.args.get("replace", ""),
            )
        if call.name == "run_checks":
            command = call.args.get("command") or []
            return tools.run_checks(command)
        return ToolResult(False, f"unknown ability: {call.name}", refused=True)
