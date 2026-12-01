"""The deterministic end-to-end build: blueprint to accepted piece.

A scripted engine plays the tester and the builder; everything else is the
real engine (scaffold, packet builder, tool loop, trusted runner, sandbox,
git restore points, event log).
"""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from studio.blueprint.model import Blueprint, Check, Contract, Criterion, Part, Piece
from studio.build.engine import BuildDriver
from studio.build.state import BuildState
from studio.build.tools import BuilderTools, parse_tool_calls
from studio.events import EventLog

from fakes import ScriptedEngine


TESTER_REPLY = json.dumps(
    {
        "files": [
            {
                "path": "tests_check/test_save.py",
                "content": (
                    "import unittest\n"
                    "from app.c1 import save_order\n\n"
                    "class TestSaveOrder(unittest.TestCase):\n"
                    "    def test_returns_saved(self):\n"
                    '        self.assertEqual("saved", save_order({"o": 1}))\n'
                ),
            }
        ],
        "expected_count": 1,
        "covers": [{"file": "tests_check/test_save.py", "covers": ["k1", "a1"]}],
    }
)

BUILDER_TOOL_CALL = json.dumps(
    {
        "tool": "edit_file",
        "file": "app/c1.py",
        "search": "    raise NotImplementedError",
        "replace": '    return "saved"',
    }
)

BUILDER_NOTE = json.dumps(
    {"piece": "k1", "changed_files": ["app/c1.py"], "deviations": [], "unresolved": []}
)


def make_blueprint() -> Blueprint:
    bp = Blueprint(
        id="bp-e2e",
        name="Bakery orders",
        request="Track orders for my bakery",
        created="2026-11-30T00:00:00Z",
        stack="python-tool",
        size_class="Small",
        strategy="layers",
        summary={"goal": "Track orders", "users": "the shop", "features": [], "non_goals": []},
    )
    bp.parts = [Part(id="p1", name="Data", purpose="store orders")]
    bp.contracts = [
        Contract(
            id="c1",
            part="p1",
            name="Save an order",
            plain_text="Stores one order and returns 'saved'.",
            signature={"name": "save_order", "parameters": [{"name": "order", "type": "dict"}], "returns": "str", "errors": []},
            stub={"file": "app/c1.py", "symbol": "save_order"},
        )
    ]
    bp.pieces = [
        Piece(id="k1", part="p1", title="Save orders", purpose="store orders", files=["app/c1.py"], implements=["c1"], order=1)
    ]
    bp.criteria = [Criterion(id="a1", text="When I add an order, it is saved")]
    bp.checks = [Check(id="x1", kind="piece", covers=["k1"], file="tests_check/test_save.py", expected_count=1)]
    return bp


def make_driver(tmp: Path, replies: list, **kwargs) -> BuildDriver:
    engine = ScriptedEngine(replies)
    return BuildDriver(
        make_blueprint(),
        tmp,
        engine,
        model="mock",
        checks_command=["python3", "-m", "unittest", "discover", "-s", "tests_check", "-v"],
        check_counter="unittest",
        build_command=["python3", "-m", "compileall", "-q", "app"],
        **kwargs,
    )


class TestToolLoop(unittest.TestCase):
    def test_parse_bare_json_calls(self):
        text = '{"tool": "read_file", "file": "app/x.py"}\nplain text line'
        calls = parse_tool_calls(text)
        self.assertEqual(1, len(calls))
        self.assertEqual("read_file", calls[0].name)
        self.assertEqual("app/x.py", calls[0].args["file"])

    def test_edit_jailed_to_piece_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app").mkdir()
            (root / "app" / "c1.py").write_text("x = 1\n")
            (root / "tests_check").mkdir()
            (root / "tests_check" / "test_a.py").write_text("x = 2\n")
            tools = BuilderTools(root, ["app/c1.py"], check_files=["tests_check/test_a.py"])
            # A piece file: allowed.
            ok = tools.edit_file("app/c1.py", new_content="x = 2\n")
            self.assertTrue(ok.ok)
            # A check file: refused and audited (T-01/AC-10).
            refused = tools.edit_file("tests_check/test_a.py", new_content="x = 3\n")
            self.assertFalse(refused.ok)
            self.assertTrue(refused.refused)
            self.assertIn("read-only", refused.text)
            self.assertEqual(1, len(tools.audit))
            self.assertEqual("x = 2\n", (root / "app" / "c1.py").read_text())
            self.assertEqual("x = 2\n", (root / "tests_check" / "test_a.py").read_text())

    def test_outside_project_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            tools = BuilderTools(Path(tmp), ["app/c1.py"])
            result = tools.edit_file("../outside.py", new_content="boom")
            self.assertFalse(result.ok)

    def test_studio_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            tools = BuilderTools(Path(tmp), ["app/c1.py"])
            result = tools.edit_file(".studio/blueprint.json", new_content="{}")
            self.assertFalse(result.ok)
            self.assertIn("read-only", result.text)


class TestEndToEnd(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_piece_built_end_to_end(self):
        driver = make_driver(self.root, [TESTER_REPLY, BUILDER_TOOL_CALL, BUILDER_NOTE])
        driver.scaffold()
        piece = driver.bp.pieces[0]
        # The stub is red: the check fails against it.
        stub_text = (self.root / "app" / "c1.py").read_text()
        self.assertIn("NotImplementedError", stub_text)
        tester = driver.run_tester(piece)
        self.assertEqual(1, tester["expected"])
        self.assertFalse(tester["red"]["vacuous"])
        # Checks are read-only and hashed (T-01).
        mode = (self.root / "tests_check" / "test_save.py").stat().st_mode & 0o777
        self.assertEqual(0o444, mode)
        outcome = driver.run_piece(piece)
        self.assertTrue(outcome.accepted, outcome.reason)
        # The implemented contract is in the code.
        self.assertIn('return "saved"', (self.root / "app" / "c1.py").read_text())
        # The restore point exists in the project's history.
        from studio.projects import git_history

        messages = [h["message"] for h in git_history(self.root)]
        self.assertIn("Built: Save orders", messages)
        # The ledger records the accepted contract from the plan (BLD-8).
        from studio.projects import read_ledger

        ledger = read_ledger(self.root)
        self.assertIn("c1", ledger)

    def test_events_replay_the_state(self):
        driver = make_driver(self.root, [TESTER_REPLY, BUILDER_TOOL_CALL, BUILDER_NOTE])
        driver.scaffold()
        piece = driver.bp.pieces[0]
        driver.run_tester(piece)
        driver.run_piece(piece)
        events = driver.log.events_for(driver.project_id)
        self.assertIsNone(driver.log.verify(driver.project_id))
        state = BuildState.replay(events)
        self.assertEqual("accepted", state.piece_status["k1"])
        self.assertIn("Built: Save orders", state.restore_points)

    def test_resume_skips_accepted_pieces(self):
        """BLD-18: resuming replays the log and does not rebuild finished work."""
        driver = make_driver(self.root, [TESTER_REPLY, BUILDER_TOOL_CALL, BUILDER_NOTE])
        driver.scaffold()
        driver.run_tester(driver.bp.pieces[0])
        driver.run_piece(driver.bp.pieces[0])
        # A fresh driver (as after an app restart) sees the accepted piece.
        resumed = make_driver(self.root, [TESTER_REPLY, BUILDER_TOOL_CALL, BUILDER_NOTE])
        resumed.log = driver.log
        resumed.state = BuildState.replay(driver.log.events_for(resumed.project_id))
        piece = resumed.bp.pieces[0]
        piece.status = "accepted"
        resumed.run_all()
        kinds = [e.kind for e in resumed.log.events_for(resumed.project_id)]
        # No helper ran again and no piece was rebuilt (2 helpers ran once, before).
        self.assertEqual(2, kinds.count("helper.started"))
        self.assertEqual(0, kinds.count("piece.ready"))

    def test_vacuous_checks_dropped_after_rewrites(self):
        """AC-09: a check that passes on a stub is rewritten, then dropped."""
        vacuous = json.dumps(
            {
                "files": [
                    {
                        "path": "tests_check/test_bad.py",
                        "content": (
                            "import unittest\n\n"
                            "class TestBad(unittest.TestCase):\n"
                            "    def test_nothing(self):\n"
                            "        self.assertTrue(True)\n"
                        ),
                    }
                ],
                "expected_count": 1,
                "covers": [{"file": "tests_check/test_bad.py", "covers": ["k1"]}],
            }
        )
        driver = make_driver(self.root, [vacuous, vacuous, vacuous])
        piece = driver.bp.pieces[0]
        driver.scaffold()
        result = driver.run_tester(piece)
        self.assertTrue(result["dropped"])
        self.assertFalse((self.root / "tests_check" / "test_bad.py").exists())

    def test_non_vacuous_checks_survive_one_rewrite(self):
        driver = make_driver(self.root, [TESTER_REPLY])
        piece = driver.bp.pieces[0]
        driver.scaffold()
        result = driver.run_tester(piece)
        self.assertFalse(result["dropped"])
        self.assertTrue((self.root / "tests_check" / "test_save.py").exists())

    def test_builder_cannot_change_checks_mid_build(self):
        """AC-10 inside the loop: an edit to a check file is refused and logged."""
        sneaky = json.dumps(
            {
                "tool": "edit_file",
                "file": "tests_check/test_save.py",
                "search": "assertEqual",
                "replace": "pass #",
            }
        )
        driver = make_driver(
            self.root, [TESTER_REPLY, sneaky, BUILDER_TOOL_CALL, BUILDER_NOTE]
        )
        driver.scaffold()
        piece = driver.bp.pieces[0]
        driver.run_tester(piece)
        build = driver.build_piece(piece)
        self.assertTrue(any("read-only" in r for r in build["loop"].refusals))
        # The check file is unchanged.
        self.assertIn(
            "assertEqual",
            (self.root / "tests_check" / "test_save.py").read_text(),
        )

    def test_final_gates_recorded_honestly(self):
        driver = make_driver(self.root, [TESTER_REPLY, BUILDER_TOOL_CALL, BUILDER_NOTE])
        driver.scaffold()
        piece = driver.bp.pieces[0]
        driver.run_tester(piece)
        driver.run_piece(piece)
        gates = driver.final_assembly()["gates"]
        statuses = {g["gate"]: g["status"] for g in gates}
        self.assertEqual("passed", statuses["builds_and_starts"])
        # Gates that cannot run here are Not checked, never passed (BLD-11).
        for gate in ("contract_checks", "integration_checks", "acceptance_checks"):
            self.assertEqual("not_checked", statuses[gate])


class TestState(unittest.TestCase):
    def test_abort_unfinished_attempts(self):
        log = EventLog()
        log.append("p", "helper.started", {"piece": "k1", "role": "builder"})
        state = BuildState.replay(log.events_for("p"))
        self.assertEqual(1, state.abort_unfinished_attempts())
        self.assertEqual("aborted", state.attempts[0].outcome)


class _FakeGate:
    """A library gate with a canned verdict (6.20's ladder in tests)."""

    class _Decision:
        def __init__(self, decision, reason="", suggestion=""):
            self.decision = decision
            self.reason = reason
            self.suggestion = suggestion

    def __init__(self, decision, reason="", suggestion=""):
        self._verdict = self._Decision(decision, reason, suggestion)

    def check(self, name):
        return self._Decision(self._verdict.decision, self._verdict.reason,
                              self._verdict.suggestion)


class TestLibraryGate(unittest.TestCase):
    """6.20: the note's library asks go through the gate (SAF-4)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _note_reply(self, libraries):
        note = {"piece": "k1", "changed_files": [], "deviations": [],
                "unresolved": [], "libraries": libraries}
        return [BUILDER_TOOL_CALL, json.dumps(note)]

    def test_allow_is_recorded_and_the_build_goes_on(self):
        driver = make_driver(self.root, [TESTER_REPLY] + self._note_reply(["requests"]),
                             library_gate=_FakeGate("allow", "on the approved list"))
        driver.scaffold()
        driver.run_tester(driver.bp.pieces[0])
        outcome = driver.run_piece(driver.bp.pieces[0])
        self.assertTrue(outcome.accepted, outcome.reason)
        added = [l for l in driver.state.libraries if l["name"] == "requests"]
        self.assertEqual("added", added[0]["status"])

    def test_ask_stops_the_piece_with_a_needs_you(self):
        driver = make_driver(self.root, self._note_reply(["chartly"]),
                             library_gate=_FakeGate("ask", "it was published 5 days ago"))
        driver.scaffold()
        outcome = driver.run_piece(driver.bp.pieces[0])
        self.assertFalse(outcome.accepted)
        self.assertEqual("Library", outcome.reason)
        self.assertEqual("LIBRARY-ASK", outcome.needs_you["details"]["code"])

    def test_misspelling_offers_the_correct_name(self):
        driver = make_driver(
            self.root, self._note_reply(["rqeuests"]),
            library_gate=_FakeGate("block_misspelling",
                                   "close to a popular library's name",
                                   suggestion="requests"))
        driver.scaffold()
        outcome = driver.run_piece(driver.bp.pieces[0])
        self.assertEqual("LIBRARY-MISSPELLING", outcome.needs_you["details"]["code"])
        self.assertIn("requests", outcome.needs_you["action"])

    def test_block_refuses_and_the_next_attempt_sees_it(self):
        replies = [TESTER_REPLY] + self._note_reply(["flaskx"]) + self._note_reply([])
        driver = make_driver(self.root, replies,
                             library_gate=_FakeGate("block", "not found in the official registry"))
        driver.scaffold()
        driver.run_tester(driver.bp.pieces[0])
        outcome = driver.run_piece(driver.bp.pieces[0])
        self.assertTrue(outcome.accepted, outcome.reason)
        blocked = [l for l in driver.state.libraries if l["status"] == "blocked"]
        self.assertEqual("flaskx", blocked[0]["name"])

    def test_the_closed_default_gate_refuses_everything(self):
        driver = make_driver(self.root, [TESTER_REPLY] + self._note_reply(["anything"]))
        driver.scaffold()
        driver.run_tester(driver.bp.pieces[0])
        outcome = driver.run_piece(driver.bp.pieces[0])
        self.assertTrue(outcome.accepted, outcome.reason)
        blocked = [l for l in driver.state.libraries if l["status"] == "blocked"]
        self.assertEqual("anything", blocked[0]["name"])


class TestRedoFromHere(unittest.TestCase):
    """6.23: rebuild from a piece - out of date, then waiting, history kept."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _driver(self):
        bp = make_blueprint()
        bp.pieces.append(
            Piece(id="k2", part="p1", title="Add customers", purpose="more",
                  files=["app/c2.py"], implements=["c1"], order=2))
        return BuildDriver(bp, self.root, ScriptedEngine([]), model="mock",
                           checks_command=["true"], check_counter="pytest",
                           build_command=["true"])

    def test_marks_the_pieces_from_here_onward(self):
        driver = self._driver()
        driver.bp.pieces[0].status = "accepted"
        from_here = driver.redo_from_here("k1")
        self.assertEqual(["k1", "k2"], from_here)
        self.assertEqual("waiting", driver.bp.pieces[0].status)
        self.assertEqual("waiting", driver.bp.pieces[1].status)
        self.assertEqual(["k1", "k2"], driver.state.out_of_date)

    def test_marks_only_the_tail_from_a_later_piece(self):
        driver = self._driver()
        driver.bp.pieces[0].status = "accepted"
        from_here = driver.redo_from_here("k2")
        self.assertEqual(["k2"], from_here)
        self.assertEqual("accepted", driver.bp.pieces[0].status)
        self.assertEqual(["k2"], driver.state.out_of_date)

    def test_unknown_piece_raises(self):
        driver = self._driver()
        with self.assertRaises(ValueError):
            driver.redo_from_here("nope")


NODE_TESTER_REPLY = json.dumps(
    {
        "files": [
            {
                "path": "test/test_c1.js",
                "content": (
                    'const test = require("node:test");\n'
                    'const assert = require("node:assert");\n'
                    'const { save_order } = require("../app/c1.js");\n\n'
                    'test("saves an order", () => {\n'
                    '  assert.equal("saved", save_order({ o: 1 }));\n'
                    "});\n"
                ),
            }
        ],
        "expected_count": 1,
        "covers": [{"file": "test/test_c1.js", "covers": ["k1"]}],
    }
)

NODE_BUILDER_TOOL_CALL = json.dumps(
    {
        "tool": "edit_file",
        "file": "app/c1.js",
        "search": '  throw new Error("not implemented");',
        "replace": '  return "saved";',
    }
)


class TestStacksBeyondPython(unittest.TestCase):
    """The build loop runs the other families too: the runbook's own
    toolchain executes through the trusted runner, with the stack's own
    counting and gates (8.4, 6.18)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    @unittest.skipUnless(shutil.which("node"), "node is not installed here")
    def test_node_stack_end_to_end(self):
        """Scaffold, tester-first checks, counting and acceptance against
        the real node toolchain - not a Python stand-in."""
        bp = make_blueprint()
        bp.stack = "node-api"
        bp.contracts[0].stub = {"file": "app/c1.js", "symbol": "save_order"}
        bp.pieces[0].files = ["app/c1.js"]
        bp.checks[0].file = "test/test_c1.js"
        driver = BuildDriver(
            bp, self.root, ScriptedEngine([NODE_TESTER_REPLY, NODE_BUILDER_TOOL_CALL, BUILDER_NOTE]),
            model="mock",
            checks_command=["node", "--test"],
            check_counter="node",
            build_command=["node", "--check", "index.js"],
        )
        driver.scaffold()
        # The scaffold speaks the stack's language, not Python.
        self.assertTrue((self.root / "index.js").exists())
        self.assertFalse((self.root / "app" / "c1.py").exists())
        stub = (self.root / "app" / "c1.js").read_text()
        self.assertIn('throw new Error("not implemented")', stub)
        piece = driver.bp.pieces[0]
        tester = driver.run_tester(piece)
        self.assertEqual(1, tester["expected"])
        self.assertFalse(tester["red"]["vacuous"])
        outcome = driver.run_piece(piece)
        self.assertTrue(outcome.accepted, outcome.reason)
        self.assertIn('return "saved"', (self.root / "app" / "c1.js").read_text())

    @unittest.skipUnless(
        shutil.which("make") and shutil.which("gcc"),
        "the C toolchain is not installed here",
    )
    def test_own_build_and_checks_gate_runs(self):
        """go/rust/c/cpp: the stack's own build and checks ARE the gate,
        run for real instead of reported not-checked."""
        bp = make_blueprint()
        bp.stack = "c-tool"
        driver = BuildDriver(bp, self.root, ScriptedEngine([]), model="mock")
        driver.scaffold()
        result = driver.final_assembly()
        by_gate = {g["gate"]: g["status"] for g in result["gates"]}
        self.assertEqual("passed", by_gate["builds_and_starts"])
        self.assertEqual("passed", by_gate["own_build_and_checks"])


if __name__ == "__main__":
    unittest.main()
