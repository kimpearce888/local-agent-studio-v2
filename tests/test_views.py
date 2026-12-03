"""Tests for the view text builders (headless): the strings the widgets
will show, checked against the writing rules before any display exists."""

import unittest

from studio.ui import screens, views
from studio.words import scan_for_banned_words


def review():
    """A small review view-model built by hand (no engine needed)."""
    from studio.ui.flows import BlueprintReview, PieceView

    return BlueprintReview(
        name="Bakery orders",
        goal="Track orders",
        features=["a customer list", "a weekly summary"],
        non_goals=["no shop front"],
        parts=[{"name": "Records", "purpose": "keep orders", "depends_on": []}],
        pieces=[
            PieceView(
                label="Piece 1", title="Keep orders", purpose="store and list orders",
                size_word="a small piece", estimate="about 10 to 15 minutes",
            ),
            PieceView(
                label="Piece 2", title="Weekly summary", purpose="sum the week",
                size_word="a small piece", estimate="about 5 to 10 minutes",
            ),
        ],
        criteria=["orders survive a restart"],
        assumptions=["one bakery uses it"],
        strategy_word="layer by layer",
        size_class="Small",
        stack_name="Python command-line",
        estimate_text="about 15 to 25 minutes",
    )


def model_row(**overrides):
    row = {
        "id": "m1",
        "name": "Test Model",
        "tier": "Balanced",
        "good_for": "everyday scripts",
        "size_gb": 2.0,
        "licence": "Open licence; keep the notice.",
        "fit": "Works well",
        "needed_gb": 3.7,
        "downloaded": False,
    }
    row.update(overrides)
    return row


class TestWritingRules(unittest.TestCase):
    def test_every_fixed_string_is_clean(self):
        for key, text in views.LABELS.items():
            self.assertEqual([], scan_for_banned_words(text), f"LABELS[{key}]")

    def test_model_row_texts_are_clean(self):
        texts = views.model_row_texts(model_row())
        joined = " ".join(str(value) for value in texts.values())
        self.assertEqual([], scan_for_banned_words(joined))

    def test_review_texts_are_clean(self):
        texts = views.review_screen_texts(review())
        parts = [texts["title"], texts["goal"], texts["strategy"], texts["estimate"]]
        parts += [p["line"] for p in texts["pieces"]]
        self.assertEqual([], scan_for_banned_words(" ".join(parts)))


class TestModelRowTexts(unittest.TestCase):
    def test_row_texts_shape(self):
        texts = views.model_row_texts(model_row())
        self.assertEqual("Test Model", texts["title"])
        self.assertEqual("Balanced, good for everyday scripts", texts["purpose"])
        self.assertEqual(
            "2.0 GB on disk; about 3.7 GB of memory while running", texts["size"]
        )
        self.assertEqual("Download", texts["button"])
        self.assertFalse(texts["downloaded"])

    def test_downloaded_row_button(self):
        texts = views.model_row_texts(model_row(downloaded=True))
        self.assertEqual("On this computer", texts["button"])
        self.assertTrue(texts["downloaded"])

    def test_no_licence_line_when_blank(self):
        texts = views.model_row_texts(model_row(licence=""))
        self.assertEqual("", texts["licence"])


class TestReviewTexts(unittest.TestCase):
    def test_review_lines(self):
        texts = views.review_screen_texts(review())
        self.assertEqual("Goal: Track orders", texts["goal"])
        self.assertEqual(
            "Built layer by layer, as a Small project (Python command-line)",
            texts["strategy"],
        )
        self.assertEqual("The whole job: about 15 to 25 minutes", texts["estimate"])
        self.assertEqual("Piece 1: Keep orders - a small piece, about 10 to 15 minutes",
                         texts["pieces"][0]["line"])
        self.assertTrue(texts["start_enabled"])

    def test_start_disabled_with_problems(self):
        r = review()
        r.problems = ["The plan does not say which technology to use."]
        texts = views.review_screen_texts(r)
        self.assertFalse(texts["start_enabled"])


class TestScreenTexts(unittest.TestCase):
    def test_models_screen_empty_honest(self):
        texts = views.models_screen_texts([], note="1 catalog entries are hidden.")
        self.assertIn("No models", texts["empty"])
        self.assertEqual("1 catalog entries are hidden.", texts["note"])

    def test_home_screen_jobs_match(self):
        texts = views.home_screen_texts()
        self.assertEqual(list(screens.JOB_TYPES), texts["jobs"])

    def test_placeholder_honest(self):
        texts = views.placeholder_texts()
        self.assertIn("isn't built yet", texts["title"])


class _Piece:
    def __init__(self, pid, title, label):
        self.id, self.title = pid, title
        self._label = label

    def label(self):
        return self._label


class _BP:
    def __init__(self, pieces):
        self._pieces = pieces

    def pieces_in_order(self):
        return list(self._pieces)


def build_state():
    """A build state from replayed events - the single source of truth."""
    from studio.build.state import BuildState

    state = BuildState()
    state.apply("piece.ready", {"piece": "p1"})
    state.apply("piece.accepted", {"piece": "p1"})
    state.apply("piece.ready", {"piece": "p2"})
    state.apply("needs_you.raised", {"piece": "p2", "form": "question",
                                     "message": "Which port should it use?"})
    return state


class TestBuildScreenTexts(unittest.TestCase):
    def test_rows_and_progress(self):
        bp = _BP([_Piece("p1", "Keep orders", "Piece 1"),
                  _Piece("p2", "Weekly summary", "Piece 2")])
        state = build_state()
        texts = views.build_screen_texts(bp, state)
        self.assertEqual("Progress: 1 of 2 pieces", texts["progress"])
        self.assertEqual("Accepted", texts["rows"][0]["status_word"])
        self.assertEqual("Needs you", texts["rows"][1]["status_word"])
        self.assertEqual(
            ["Piece p2: Which port should it use?"], texts["needs_you"]
        )

    def test_buttons_follow_the_build_state(self):
        bp = _BP([])
        # A needs-you question pauses the build but it is still alive.
        self.assertTrue(views.build_screen_texts(bp, build_state())["building"])
        from studio.build.state import BuildState

        state = BuildState()  # up_next: nothing is running
        self.assertFalse(views.build_screen_texts(bp, state)["building"])

    def test_build_texts_are_clean(self):
        bp = _BP([_Piece("p1", "Keep orders", "Piece 1")])
        texts = views.build_screen_texts(bp, build_state())
        joined = " ".join(
            [texts["title"], texts["progress"], texts["pause"], texts["stop"]]
            + texts["needs_you"]
            + [f"{r['label']}: {r['title']} {r['status_word']}" for r in texts["rows"]]
        )
        self.assertEqual([], scan_for_banned_words(joined))


def report():
    """A results report built through results.build_report."""
    from studio.results import build_report

    return build_report(
        criteria=[], gates=[], assumptions=[],
        not_checked_items=["Nothing was run on real hardware"],
        problems=[], run_instructions="python3 main.py", stopped=True,
    )


def connect_form_texts():
    from studio.connections import Connection

    saved = [Connection(name="LM Studio", base_url="http://localhost:1234",
                        verified=True)]
    return views.connect_screen_texts(saved), saved


class TestChangeScreenTexts(unittest.TestCase):
    def _plan(self, **overrides):
        from studio.change import ChangePlan

        plan = ChangePlan(
            kind="fix", request="Fix the wrong totals",
            pieces_to_change=["k1"], rebuild=["k5"],
            new_pieces=[{"title": "Correct totals", "purpose": "recompute",
                         "files": ["app/orders.py"]}],
            checks_to_add=["the totals match the week's orders"],
        )
        for key, value in overrides.items():
            setattr(plan, key, value)
        return plan

    def test_card_lines(self):
        texts = views.change_screen_texts(self._plan())
        self.assertEqual("What would you like to change?", texts["title"])
        self.assertEqual("Kind of change: Fix a problem", texts["kind"])
        self.assertIn("This will change 2 pieces", texts["card"])
        self.assertEqual(["Correct totals (app/orders.py)"], texts["new_pieces"])
        self.assertTrue(texts["can_build"])

    def test_problems_disable_build(self):
        texts = views.change_screen_texts(
            self._plan(problems=["The change plan does not name any piece to build."])
        )
        self.assertFalse(texts["can_build"])
        self.assertTrue(texts["problems"])

    def test_change_texts_are_clean(self):
        texts = views.change_screen_texts(self._plan())
        joined = " ".join(
            [texts["title"], texts["kind"], texts["request"], texts["card"],
             texts["separate_copy"], texts["build_button"]]
            + texts["changed"] + texts["rebuild"] + texts["new_pieces"]
            + texts["checks"]
        )
        self.assertEqual([], scan_for_banned_words(joined))


class TestRequestPathTexts(unittest.TestCase):
    """S2 and S3: the request box and the quick questions."""

    def test_request_texts_carry_the_job(self):
        texts = views.request_screen_texts("Build something new")
        self.assertEqual("What would you like to build?", texts["title"])
        self.assertEqual("Build something new", texts["job"])
        self.assertEqual("Continue", texts["continue"])

    def test_questions_track_the_flow(self):
        from studio.ui.flows import RequestFlow

        flow = RequestFlow()
        flow.start("Track orders for my bakery. It should keep a customer list.")
        texts = views.questions_screen_texts(flow)
        self.assertEqual("A few quick questions", texts["title"])
        self.assertFalse(texts["ready"])
        self.assertGreaterEqual(texts["missing"], 1)
        self.assertTrue(texts["missing_line"])
        ids = [row["id"] for row in texts["rows"]]
        self.assertIn("kind", ids)
        self.assertIn("size", ids)
        flow.answer("kind", "app")
        flow.answer("users", "My team")
        flow.answer("size", "small")
        texts = views.questions_screen_texts(flow)
        self.assertTrue(texts["ready"])
        self.assertEqual("", texts["missing_line"])

    def test_request_texts_are_clean(self):
        texts = views.request_screen_texts("Build something new")
        joined = " ".join([texts["title"], texts["job"], texts["hint"],
                           texts["label"], texts["continue"]])
        self.assertEqual([], scan_for_banned_words(joined))

    def test_question_texts_are_clean(self):
        from studio.ui.flows import RequestFlow

        flow = RequestFlow()
        flow.start("Track orders for my bakery.")
        texts = views.questions_screen_texts(flow)
        joined = " ".join(
            [texts["title"], texts["save"], texts["plan_button"],
             texts["missing_line"]]
            + [row["text"] for row in texts["rows"]]
        )
        self.assertEqual([], scan_for_banned_words(joined))


class _FullPiece:
    def __init__(self, pid, title):
        self.id, self.title = pid, title
        self.part = "Keep orders"
        self.purpose = "Store every order."
        self.files = ["app/orders.py"]
        self.implements = ["c1"]
        self.uses = []
        self.depends_on = []
        self.checks = ["ch1"]


class TestPieceDetailTexts(unittest.TestCase):
    def test_fields(self):
        bp = _BP([_FullPiece("p1", "Keep orders")])
        texts = views.piece_detail_texts(bp, "p1", build_state())
        self.assertEqual("Part and piece details", texts["title"])
        self.assertIn("Keep orders", texts["name"])
        self.assertEqual("Accepted", texts["status_word"])
        self.assertEqual(["app/orders.py"], texts["files"])
        self.assertEqual(["ch1"], texts["checks"])
        self.assertEqual("Store every order.", texts["purpose"])

    def test_unknown_piece_is_honest(self):
        texts = views.piece_detail_texts(_BP([_FullPiece("p1", "Keep orders")]), "zz")
        self.assertTrue(texts["empty"])
        self.assertEqual([], texts["rows"])

    def test_piece_detail_texts_are_clean(self):
        texts = views.piece_detail_texts(_BP([_FullPiece("p1", "Keep orders")]),
                                         "p1", build_state())
        joined = " ".join([texts["title"], texts["name"], texts["status_word"],
                           texts["purpose"], texts["empty"]]
                          + texts["files"] + texts["checks"])
        self.assertEqual([], scan_for_banned_words(joined))


class TestNeedsYouScreenTexts(unittest.TestCase):
    def test_string_message(self):
        texts = views.needs_you_screen_texts(build_state())
        self.assertEqual("Needs you", texts["title"])
        self.assertEqual(1, len(texts["rows"]))
        self.assertEqual("p2", texts["rows"][0]["piece"])
        self.assertEqual("Which port should it use?", texts["rows"][0]["message"])

    def test_dict_message_gets_three_parts(self):
        from studio.build.state import BuildState
        from studio.words import message

        state = BuildState()
        state.apply("needs_you.raised", {
            "piece": "p2", "form": "question",
            "message": message("The build is stuck.", "A check failed twice.",
                               "Answer the question below."),
        })
        texts = views.needs_you_screen_texts(state)
        row = texts["rows"][0]["message"]
        self.assertIn("The build is stuck.", row)
        self.assertIn("A check failed twice.", row)
        self.assertIn("Answer the question below.", row)

    def test_empty_is_honest(self):
        from studio.build.state import BuildState

        texts = views.needs_you_screen_texts(BuildState())
        self.assertEqual(0, len(texts["rows"]))
        self.assertTrue(texts["empty"])

    def test_needs_you_texts_are_clean(self):
        texts = views.needs_you_screen_texts(build_state())
        joined = " ".join([texts["title"], texts["empty"], texts["answer"],
                           texts["answer_label"], texts["note"]]
                          + [row["message"] for row in texts["rows"]])
        self.assertEqual([], scan_for_banned_words(joined))


class TestRunScreenTexts(unittest.TestCase):
    class _Report:
        chip = "Built"
        run_instructions = "python -m app"

    def test_instructions(self):
        texts = views.run_screen_texts(self._Report())
        self.assertEqual("Run", texts["title"])
        self.assertEqual("python -m app", texts["instructions"])
        self.assertEqual("Built", texts["chip"])
        self.assertTrue(texts["note"])

    def test_run_texts_are_clean(self):
        texts = views.run_screen_texts(self._Report())
        joined = " ".join([texts["title"], texts["chip"], texts["instructions"],
                           texts["note"], texts["run_here"]])
        self.assertEqual([], scan_for_banned_words(joined))


class TestSettingsScreenTexts(unittest.TestCase):
    def test_facts_and_switches(self):
        texts = views.settings_screen_texts(
            "/home/you/Projects", "/home/you/.local/share/models",
            "/home/you/.local/share/local-agent-studio")
        self.assertEqual("Settings", texts["title"])
        self.assertEqual(3, len(texts["folders"]))
        self.assertIn("Projects folder", texts["folders"][0])
        self.assertTrue(texts["memory_free"])
        self.assertFalse(texts["battery_warn"])
        self.assertTrue(texts["never_sends"])

    def test_settings_texts_are_clean(self):
        texts = views.settings_screen_texts("/p", "/m", "/d")
        joined = " ".join(
            [texts["title"], texts["engine_page"], texts["engine_line"],
             texts["folders_page"], texts["building_page"], texts["free_memory"],
             texts["warn_battery"], texts["privacy_page"], texts["never_sends"],
             texts["open_privacy"], texts["delete_all"], texts["delete_disabled"],
             texts["appearance_line"], texts["language_line"]]
            + texts["folders"]
        )
        self.assertEqual([], scan_for_banned_words(joined))


class TestPrivacyScreenTexts(unittest.TestCase):
    class _Connection:
        name = "LM Studio"
        base_url = "http://127.0.0.1:1234"

    def test_rows_and_empty(self):
        texts = views.privacy_screen_texts([self._Connection()])
        self.assertEqual("Privacy activity", texts["title"])
        self.assertEqual(1, len(texts["rows"]))
        self.assertIn("LM Studio", texts["rows"][0])
        self.assertIn("on this computer", texts["rows"][0])
        texts = views.privacy_screen_texts([])
        self.assertTrue(texts["empty"])
        self.assertTrue(texts["clear_note"])

    def test_privacy_texts_are_clean(self):
        texts = views.privacy_screen_texts([self._Connection()])
        joined = " ".join([texts["title"], texts["empty"], texts["never_sends"],
                           texts["clear_list"], texts["clear_note"]]
                          + texts["rows"])
        self.assertEqual([], scan_for_banned_words(joined))


class TestOpenFolderReportTexts(unittest.TestCase):
    def test_full_report(self):
        report = {
            "folder": "/tmp/app", "language": "Python",
            "commands": {"test": "pytest"},
            "baseline": {"passed": ["check one"], "failed": [], "not_run": []},
            "branch": "studio/work", "problems": [],
        }
        texts = views.open_folder_report_texts(report)
        self.assertEqual("Open a project folder", texts["title"])
        self.assertEqual("Language: Python", texts["language_line"])
        self.assertIn("1 passed", texts["baseline_line"])
        self.assertIn("studio/work", texts["branch_line"])
        self.assertIn("test: pytest", texts["commands_line"])
        self.assertEqual([], texts["problems"])

    def test_unknown_language_and_missing_branch_are_honest(self):
        report = {"folder": "/tmp/x", "language": "",
                  "baseline": {"passed": [], "failed": [], "not_run": []},
                  "branch": "", "commands": {},
                  "problems": ["No project manifest was found; the language "
                               "and commands stay unknown."]}
        texts = views.open_folder_report_texts(report)
        self.assertIn("unknown", texts["language_line"])
        self.assertEqual("The app hasn't made its own copy yet.",
                         texts["branch_line"])
        self.assertEqual("No commands were found.", texts["commands_line"])
        self.assertEqual(1, len(texts["problems"]))

    def test_report_texts_are_clean(self):
        report = {"folder": "/tmp/app", "language": "Python",
                  "commands": {"test": "pytest"},
                  "baseline": {"passed": [], "failed": [], "not_run": []},
                  "branch": "studio/work", "problems": []}
        texts = views.open_folder_report_texts(report)
        joined = " ".join([texts["title"], texts["language_line"],
                           texts["baseline_line"], texts["branch_line"],
                           texts["commands_line"]] + texts["problems"])
        self.assertEqual([], scan_for_banned_words(joined))


class TestStartersAndProblemScreens(unittest.TestCase):
    def test_starters_texts(self):
        texts = views.starters_screen_texts()
        self.assertEqual("Starters", texts["title"])
        self.assertEqual(10, len(texts["cards"]))
        self.assertIn("Personal website", texts["cards"][0]["title"])
        self.assertTrue(texts["my_starters_empty"])

    def test_starters_texts_are_clean(self):
        texts = views.starters_screen_texts()
        joined = " ".join(
            [texts["title"], texts["ready_made"], texts["use_starter"],
             texts["my_starters"], texts["my_starters_empty"]]
            + [f"{c['title']} {c['line']} {c['parts']}" for c in texts["cards"]]
        )
        self.assertEqual([], scan_for_banned_words(joined))

    def test_problem_texts(self):
        from studio.problems import engine_stopped

        texts = views.problem_screen_texts(engine_stopped())
        self.assertEqual("Problem", texts["title"])
        self.assertEqual("ENGINE-STOPPED", texts["code"])
        self.assertIn("Try again", texts["what_to_do"])
        self.assertTrue(texts["note"])

    def test_problem_texts_are_clean(self):
        from studio.problems import model_missing

        texts = views.problem_screen_texts(model_missing("Tiny 3B"))
        joined = " ".join(
            [texts["title"], texts["what_happened"], texts["why"],
             texts["what_to_do"], texts["code"], texts["details_label"],
             texts["try_again"], texts["choose_model"], texts["open_settings"],
             texts["stop_building"], texts["note"]]
        )
        self.assertEqual([], scan_for_banned_words(joined))


class TestHelpAndCodeScreens(unittest.TestCase):
    def test_help_texts_first_topic(self):
        texts = views.help_screen_texts()
        self.assertEqual("Help", texts["title"])
        self.assertEqual(17, len(texts["rows"]))
        self.assertIn("What can this app build", texts["chosen_title"])
        self.assertTrue(texts["chosen_body"])

    def test_help_search_narrows(self):
        texts = views.help_screen_texts("restore point")
        self.assertEqual(["Words used in this app"], texts["rows"])

    def test_help_texts_are_clean(self):
        texts = views.help_screen_texts()
        joined = " ".join(
            [texts["title"], texts["search"], texts["search_hint"],
             texts["body_heading"], texts["chosen_title"]]
            + texts["chosen_body"] + texts["rows"])
        self.assertEqual([], scan_for_banned_words(joined))

    def test_code_texts_about_and_content(self):
        import tempfile
        from pathlib import Path

        bp = _BP([_FullPiece("p1", "Keep orders")])
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "app").mkdir()
            (Path(tmp) / "app" / "orders.py").write_text(
                "def keep(order):\n    return order\n")
            texts = views.code_screen_texts(tmp, bp, None, "app/orders.py")
        self.assertEqual("Code", texts["title"])
        self.assertEqual(["app/orders.py"], texts["files"])
        self.assertEqual("Keep orders", texts["about"]["piece"].split(" - ")[1])
        self.assertIn("def keep(order):", texts["content"])
        self.assertEqual("", texts["note"])

    def test_code_texts_are_honest(self):
        bp = _BP([_FullPiece("p1", "Keep orders")])
        texts = views.code_screen_texts(None, bp, None, "app/orders.py")
        self.assertTrue(texts["note"])  # no folder: the file can't be read
        self.assertEqual("", texts["content"])
        texts = views.code_screen_texts("/nowhere", _BP([]), None)
        self.assertTrue(texts["empty"])

    def test_code_texts_are_clean(self):
        bp = _BP([_FullPiece("p1", "Keep orders")])
        texts = views.code_screen_texts("/nowhere", bp, None, "app/orders.py")
        joined = " ".join(
            [texts["title"], texts["empty"], texts["note"],
             texts["changed_note"], texts["selected"]]
            + texts["files"] + texts["headings"])
        self.assertEqual([], scan_for_banned_words(joined))


class TestFirstRunScreen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from studio.computer_check import ComputerSummary

        cls.summary = ComputerSummary(
            memory_total_gb=16.0, memory_available_gb=11.2,
            graphics_name="AMD Radeon, integrated",
            disk_free_gb=212.4, cpu_arch="x86_64", cpu_threads=8,
            tools_found=["git", "python3"], tools_missing=[],
            protection="Full", tier="Standard")

    def test_step_line_and_check_rows(self):
        texts = views.first_run_texts(self.summary, step=2)
        self.assertEqual("Step 2 of 6", texts["step_line"])
        self.assertEqual(5, len(texts["rows"]))
        names = [name for name, _value in texts["rows"]]
        self.assertEqual(["Memory", "Graphics", "Free space", "Tools found",
                          "Protection"], names)
        self.assertIn("16.0 GB", texts["rows"][0][1])
        self.assertEqual("Your computer can build small projects, but "
                         "slowly.", texts["verdict"])

    def test_steps_carry_the_right_choices(self):
        texts = views.first_run_texts(self.summary, step=1)
        self.assertEqual("Welcome", texts["title"])
        texts = views.first_run_texts(self.summary, step=3)
        self.assertIn("Set it up for me (recommended)", texts["path_setup"])
        texts = views.first_run_texts(self.summary, step=6)
        self.assertIn("You're ready.", texts["ready"])
        self.assertIn("It can: build websites", texts["can"])
        self.assertIn("It can't: build Android", texts["cannot"])

    def test_first_run_texts_are_clean(self):
        texts = views.first_run_texts(self.summary, step=6)
        joined = " ".join(
            [texts["title"], texts["step_line"], texts["intro"],
             texts["checking"], texts["verdict"], texts["path_title"],
             texts["path_setup"], texts["path_note"], texts["quality_title"],
             texts["download_title"], texts["download_note"],
             texts["tiny_title"], texts["tiny_waiting"], texts["ready"],
             texts["can"], texts["cannot"], texts["start"]]
            + [f"{n}: {v}" for n, v in texts["rows"]])
        self.assertEqual([], scan_for_banned_words(joined))


class TestContractScreen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fakes import ScriptedEngine
        from studio.ui.flows import RequestFlow
        from test_flows import PLANNER_REPLIES

        flow = RequestFlow()
        flow.start("Track orders for my bakery. It should keep a customer "
                   "list and a weekly summary.")
        flow.answer("kind", "app")
        flow.answer("size", "small")
        result = flow.make_blueprint(
            ScriptedEngine(list(PLANNER_REPLIES)),
            blueprint_id="bp-t", name="Bakery orders",
            created="2026-11-30T00:00:00Z")
        assert result.ok, [p.message for p in result.problems]
        cls.bp = flow.blueprint

    def test_review_carries_contracts(self):
        from studio.ui.flows import BlueprintReview

        review = BlueprintReview.from_blueprint(self.bp)
        self.assertEqual(2, len(review.contracts))
        self.assertEqual("Save an order", review.contracts[0]["name"])

    def test_contract_texts(self):
        texts = views.contract_screen_texts(self.bp, "c11")
        self.assertEqual("Contract", texts["title"])
        self.assertEqual("Save an order", texts["name"])
        self.assertIn("order: dict", texts["inputs"])
        self.assertIn("None", texts["outputs"])
        self.assertIn("Piece 1", texts["used_by"])
        self.assertIn("def save_order", texts["as_code"])
        texts = views.contract_screen_texts(self.bp, "nope")
        self.assertTrue(texts["unknown"])

    def test_contract_texts_are_clean(self):
        texts = views.contract_screen_texts(self.bp, "c11")
        # texts["as_code"] is code, not prose, and stays out of the sweep.
        joined = " ".join(
            [texts["title"], texts["name"], texts["plain"], texts["inputs"],
             texts["outputs"], texts["errors"], texts["example"],
             texts["offered_by"], texts["used_by"], texts["edit_note"]])
        self.assertEqual([], scan_for_banned_words(joined))


class TestDialogScreens(unittest.TestCase):
    PROJECTS = [
        {"id": "p1", "name": "Bakery orders", "folder": "/tmp/a",
         "status": "paused", "created": "", "updated": ""},
        {"id": "p2", "name": "Note export", "folder": "/tmp/b",
         "status": "done", "created": "", "updated": ""},
    ]

    def test_welcome_back_rows(self):
        texts = views.welcome_back_texts(self.PROJECTS)
        self.assertEqual("Welcome back", texts["title"])
        self.assertEqual(1, len(texts["rows"]))
        self.assertIn("Bakery orders", texts["rows"][0]["line"])
        texts = views.welcome_back_texts([])
        self.assertTrue(texts["empty"])

    def test_welcome_texts_are_clean(self):
        texts = views.welcome_back_texts(self.PROJECTS)
        joined = " ".join(
            [texts["title"], texts["empty"], texts["continue_label"],
             texts["look_first"], texts["not_now"]]
            + [r["line"] for r in texts["rows"]])
        self.assertEqual([], scan_for_banned_words(joined))

    def test_save_share_texts(self):
        texts = views.save_share_texts(2.34)
        self.assertEqual("Save and share", texts["title"])
        self.assertEqual(["Markdown", "HTML", "PDF"], texts["formats"])
        self.assertIn("2.3", texts["size"])
        self.assertTrue(texts["note"])

    def test_save_share_texts_are_clean(self):
        texts = views.save_share_texts(0.0)
        joined = " ".join(
            [texts["title"], texts["what_save"], texts["save_archive"],
             texts["save_report"], texts["report_format"], texts["keep_note"],
             texts["save_button"], texts["note"], texts["size"]]
            + texts["formats"])
        self.assertEqual([], scan_for_banned_words(joined))

    def test_problem_report_texts(self):
        included = ["App version: 1.6.0", "Recent problem codes: none"]
        texts = views.problem_report_texts(included)
        self.assertEqual("Report a problem", texts["title"])
        self.assertEqual(included, texts["included"])
        self.assertIn("Nothing is sent anywhere", texts["explain"])
        self.assertEqual("Your requests, files and projects.",
                         texts["not_included_items"])

    def test_problem_report_texts_are_clean(self):
        texts = views.problem_report_texts(["App version: 1.6.0"])
        joined = " ".join(
            [texts["title"], texts["explain"], texts["included_heading"],
             texts["not_included"], texts["not_included_items"],
             texts["include_helpers"], texts["helpers_warn"],
             texts["save_the_file"], texts["note"]]
            + texts["included"])
        self.assertEqual([], scan_for_banned_words(joined))

    def test_about_texts(self):
        texts = views.about_texts("1.6.0", ["llama.cpp under the MIT licence"])
        self.assertEqual("About", texts["title"])
        self.assertEqual("1.6.0", texts["version"])
        self.assertIn("AI assistance", texts["ai_note"])
        self.assertEqual(1, len(texts["licences"]))
        # COM-3: the intended-use statement says what the app ships
        # (no models) and what the output is (a draft to review).
        self.assertIn("no AI models", texts["intended_use"])
        self.assertIn("draft", texts["intended_use"])

    def test_about_texts_are_clean(self):
        texts = views.about_texts("1.6.0", ["tree-sitter under the MIT licence"])
        # texts["name"] is the app's own proper name and stays out of the
        # sweep, like the window title does.
        joined = " ".join(
            [texts["title"], texts["version"], texts["ai_note"],
             texts["intended_use"], texts["licences_heading"], texts["support"]]
            + texts["licences"])
        self.assertEqual([], scan_for_banned_words(joined))


class TestProjectsScreenTexts(unittest.TestCase):
    ROWS = [
        {"id": "p1", "name": "Bakery orders", "folder": "/tmp/a",
         "status": "done", "created": "2026-11-30T10:00:00Z",
         "updated": "2026-11-30T12:00:00Z"},
        {"id": "p2", "name": "Note export", "folder": "/tmp/b",
         "status": "paused", "created": "2026-11-30T09:00:00Z",
         "updated": "2026-11-30T11:00:00Z"},
        {"id": "p3", "name": "Website", "folder": "/tmp/c",
         "status": "up_next", "created": "2026-11-30T08:00:00Z",
         "updated": "2026-11-30T10:30:00Z"},
    ]

    def test_rows_and_status_words(self):
        texts = views.projects_screen_texts(self.ROWS)
        self.assertEqual("Projects", texts["title"])
        self.assertEqual(3, len(texts["rows"]))
        self.assertEqual("Built", texts["rows"][0]["status_word"])
        self.assertEqual(1, len(texts["up_next"]))
        self.assertIn("Projects use", texts["footer"])

    def test_filters_and_search(self):
        texts = views.projects_screen_texts(self.ROWS, filter_name="Built")
        self.assertEqual(["Bakery orders"], [r["name"] for r in texts["rows"]])
        texts = views.projects_screen_texts(self.ROWS, filter_name="Needs attention")
        self.assertEqual(["Note export"], [r["name"] for r in texts["rows"]])
        texts = views.projects_screen_texts(self.ROWS, query="bakery")
        self.assertEqual(["Bakery orders"], [r["name"] for r in texts["rows"]])

    def test_empty_state_is_honest(self):
        texts = views.projects_screen_texts([])
        self.assertTrue(texts["empty"])
        texts = views.projects_screen_texts(self.ROWS, query="nothing")
        self.assertEqual([], texts["rows"])
        self.assertTrue(texts["nothing_here"])

    def test_projects_texts_are_clean(self):
        texts = views.projects_screen_texts(self.ROWS)
        joined = " ".join(
            [texts["title"], texts["footer"], texts["empty"],
             texts["open_folder"], texts["search"], " ".join(texts["filters"])]
            + [row["line"] for row in texts["rows"]]
        )
        self.assertEqual([], scan_for_banned_words(joined))


class TestHistoryScreenTexts(unittest.TestCase):
    class _Event:
        def __init__(self, kind, time, details=None):
            self.kind, self.time = kind, time
            self.details = details or {}

    def test_known_kinds_get_plain_words(self):
        events = [self._Event("piece.accepted", "2026-11-30T10:00:00Z"),
                  self._Event("needs_you.raised", "2026-11-30T10:05:00Z")]
        texts = views.history_screen_texts(events)
        self.assertEqual("History", texts["title"])
        self.assertIn("A piece was accepted", texts["rows"][0])
        self.assertIn("A question needs you", texts["rows"][1])

    def test_unknown_kinds_stay_honest(self):
        events = [self._Event("custom.kind", "2026-11-30T10:00:00Z")]
        self.assertIn("custom.kind", views.history_screen_texts(events)["rows"][0])

    def test_empty_history(self):
        self.assertTrue(views.history_screen_texts([])["empty"])

    def test_history_texts_are_clean(self):
        events = [self._Event("piece.accepted", "2026-11-30T10:00:00Z")]
        texts = views.history_screen_texts(events)
        joined = " ".join([texts["title"], texts["empty"]] + texts["rows"])
        self.assertEqual([], scan_for_banned_words(joined))


class TestConnectScreenTexts(unittest.TestCase):
    def test_form_and_saved_rows(self):
        texts, saved = connect_form_texts()
        self.assertEqual("Connect another app", texts["title"])
        self.assertEqual("Name", texts["name"])
        self.assertIn("LM Studio", texts["known"])
        self.assertEqual("LM Studio at http://localhost:1234 (checked)",
                         texts["saved"][0]["line"])

    def test_result_line_counts_honestly(self):
        from studio.connections import Connection

        verified = Connection(name="Test app", base_url="http://localhost:1",
                              models=["a", "b"], verified=True)
        self.assertEqual("Connected to Test app. 2 models were found.",
                         views.connect_result_texts(verified)["line"])
        one = Connection(name="Test app", base_url="http://localhost:1",
                         models=["a"], verified=True)
        self.assertEqual("Connected to Test app. 1 model was found.",
                         views.connect_result_texts(one)["line"])
        empty = Connection(name="Test app", base_url="http://localhost:1")
        self.assertIn("no models were listed",
                      views.connect_result_texts(empty)["line"])

    def test_error_through_the_formula(self):
        from studio.connections import check_address

        problem = check_address("http://example.com:1234")
        texts = views.connect_error_texts(problem)
        self.assertIn("Connections are for apps on this computer.", texts["line"])

    def test_connect_texts_are_clean(self):
        texts, _ = connect_form_texts()
        # KNOWN_APPS holds other products' proper names ("llama.cpp server");
        # the writing rules govern our own wording, not other apps' names.
        joined = " ".join(
            [texts["title"], texts["hint"], texts["name"], texts["address"],
             texts["key"], texts["test"], texts["save"]]
            + [row["line"] for row in texts["saved"]]
        )
        self.assertEqual([], scan_for_banned_words(joined))


class TestResultsScreenTexts(unittest.TestCase):
    def test_results_lines(self):
        texts = views.results_screen_texts(report())
        self.assertEqual("Results", texts["title"])
        self.assertTrue(texts["headline"])
        self.assertIn("Not finished", texts["chip"])
        self.assertIn("Nothing was run on real hardware", texts["not_checked"])
        self.assertEqual("python3 main.py", texts["run"])

    def test_results_texts_are_clean(self):
        texts = views.results_screen_texts(report())
        joined = " ".join(
            [texts["headline"], texts["chip"], texts["run"], texts["open_folder"]]
            + texts["criteria"] + texts["not_checked"]
        )
        self.assertEqual([], scan_for_banned_words(joined))


class TestWidgetBuildersRequireDisplay(unittest.TestCase):
    def test_widget_builders_refuse_headless(self):
        from studio.ui import views as v

        if v.HAVE_GTK:
            self.skipTest("GTK is available here; the smoke covers widgets")
        for builder, args in (
            (v.build_home_screen, ()),
            (v.build_models_screen, ([model_row()],)),
            (v.build_review_screen, (review(),)),
            (v.build_placeholder_screen, ()),
        ):
            with self.assertRaises(RuntimeError):
                builder(*args)


class TestNoKeyringDialog(unittest.TestCase):
    """The no-keyring message (S18) as its own dialog: the same bound words,
    clean under the writing rules."""

    def test_body_is_the_connect_note(self):
        texts = views.no_keyring_dialog_texts()
        connect = views.connect_screen_texts([])
        self.assertEqual(connect["no_password_manager"], texts["body"])
        self.assertEqual("Close", texts["close"])

    def test_dialog_texts_are_clean(self):
        for text in views.no_keyring_dialog_texts().values():
            self.assertEqual([], scan_for_banned_words(text))

    def test_the_button_label_is_in_the_screen_texts(self):
        connect = views.connect_screen_texts([])
        self.assertIn("no_password_manager_button", connect)


class TestLookForModelsResult(unittest.TestCase):
    """The lines under the Look-for-new-models button (S19)."""

    def test_empty_is_honest(self):
        lines = views.look_for_models_result_texts([])
        self.assertEqual([views.LABELS["look_result_none"]], lines)
        self.assertEqual([], scan_for_banned_words(lines[0]))

    def test_found_lines_carry_name_and_size(self):
        lines = views.look_for_models_result_texts(
            [{"name": "new-model.bin", "size_bytes": 2 * 1024 ** 3}])
        self.assertEqual(["new-model.bin - 2.0 GB"], lines)


if __name__ == "__main__":
    unittest.main()
