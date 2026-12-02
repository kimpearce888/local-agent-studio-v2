"""The request-to-blueprint flow (S2 -> S3 -> S4) as testable view-models
(REQ-2 quick questions, REQ-4 technology choice, CODE-7 explain).

The interface renders these objects; the logic here decides the quick
questions per job type (spec S3), runs the layered planner, checks the
blueprint by code, and builds the review model: summary, parts, pieces
with size words, criteria as a checklist, strategy, and the estimate.
Nothing here imports GTK, so the whole flow is testable headlessly.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..blueprint.checks import check_blueprint
from ..blueprint.planner import PlannerConfig, PlanningError, plan_blueprint
from ..build.engine import BuildDriver
from ..estimation import piece_estimate, plain_range
from ..tokens import TokenCounter, estimate_tokens
from ..words import message as plain_message
from . import screens

JOB_TYPES = screens.JOB_TYPES


def questions_for(job_type: str) -> list:
    """The S3 quick questions for one job type (spec 4, S3).

    The spec's example set: 'Should it work without internet?' with
    'Yes', 'No', 'Doesn't matter'; 'Who will use it?' with 'Just me',
    'My team', 'Customers'. Questions are shown only when the answer
    would change the software; skipped ones become assumptions.
    """
    shared_size = {
        "id": "size",
        "text": "How big should it be?",
        "kind": "choice",
        "options": ("small", "medium", "large"),
    }
    table = {
        "Build something new": [
            {"id": "kind", "text": "What kind of thing is it?", "kind": "choice",
             "options": ("website", "app", "game", "script", "tool")},
            {"id": "users", "text": "Who will use it?", "kind": "choice",
             "options": ("Just me", "My team", "Customers")},
            shared_size,
            {"id": "not_do", "text": "What should it NOT do?", "kind": "text"},
        ],
        "Change a project": [
            {"id": "project", "text": "Which project?", "kind": "project"},
            {"id": "change", "text": "What should change?", "kind": "text"},
        ],
        "Fix a problem": [
            {"id": "project", "text": "Which project?", "kind": "project"},
            {"id": "problem", "text": "What goes wrong, and what should happen instead?", "kind": "text"},
        ],
        "Improve a project": [
            {"id": "project", "text": "Which project?", "kind": "project"},
            {"id": "improve", "text": "What should be better?", "kind": "text"},
        ],
        "Understand code": [
            {"id": "project", "text": "Which project?", "kind": "project"},
            {"id": "part", "text": "Which part should I explain?", "kind": "text"},
        ],
    }
    return table.get(job_type, table["Build something new"])


@dataclass
class FlowResult:
    ok: bool
    blueprint: object = None
    problems: list = field(default_factory=list)
    needs_you: dict = field(default_factory=dict)


class RequestFlow:
    """S2: describe; S3: quick questions; S4: blueprint review."""

    def __init__(self):
        self.request = ""
        self.job_type = "Build something new"
        self.answers: dict = {}
        self.blueprint = None
        self.problems: list = []

    # -- S2 / S3 ---------------------------------------------------------------

    def start(self, request: str, job_type: str = "Build something new") -> None:
        if not request.strip():
            raise ValueError("describe what you want to build first")
        self.request = request.strip()
        self.job_type = job_type if job_type in JOB_TYPES else "Build something new"
        self.answers = {}

    @property
    def questions(self) -> list:
        return questions_for(self.job_type)

    def answer(self, question_id: str, value) -> None:
        self.answers[question_id] = value

    def ready_to_plan(self) -> bool:
        required = [q["id"] for q in self.questions if q["kind"] != "text"]
        return all(q in self.answers for q in required) and bool(self.request)

    # -- S4 ---------------------------------------------------------------------

    def make_blueprint(self, engine, model: str = "mock", window_tokens: int = 24_000,
                       blueprint_id: str = "bp1", name: str = "", created: str = "") -> FlowResult:
        """Run the layered planner, then the code checks (BPR-9)."""
        config = PlannerConfig(model=model, window_tokens=window_tokens)
        try:
            bp = plan_blueprint(
                engine,
                config,
                request=self.request,
                answers=self.answers,
                blueprint_id=blueprint_id,
                name=name or self.request.split(".")[0][:40] or "New project",
                created=created,
            )
        except PlanningError as exc:
            return FlowResult(
                ok=False,
                needs_you=plain_message(
                    "The plan didn't come together.",
                    f"The {exc.layer} part of the plan could not be read after three tries.",
                    "Look at the partial plan, change the description, or try again.",
                    "PLAN-UNREADABLE",
                ),
            )
        self.blueprint = bp
        self.problems = check_blueprint(bp, require_checks=False)
        return FlowResult(ok=not self.problems, blueprint=bp, problems=self.problems)

    def review(self) -> "BlueprintReview":
        if self.blueprint is None:
            raise ValueError("no blueprint yet")
        return BlueprintReview.from_blueprint(self.blueprint, problems=self.problems)

    def start_building(self, folder, engine, model: str = "mock", window_tokens: int = 24_000,
                       project_id: str = "", **driver_kwargs) -> BuildDriver:
        """S4's Start building: a driver over the reviewed blueprint."""
        if self.blueprint is None or self.problems:
            raise ValueError("the blueprint isn't ready to build")
        return BuildDriver(
            self.blueprint,
            folder,
            engine,
            model=model,
            window_tokens=window_tokens,
            project_id=project_id,
            **driver_kwargs,
        )


@dataclass
class PieceView:
    label: str
    title: str
    purpose: str
    size_word: str
    estimate: str


@dataclass
class BlueprintReview:
    """The S4 review model: everything the person approves, in plain words."""

    name: str
    goal: str
    features: list = field(default_factory=list)
    non_goals: list = field(default_factory=list)
    parts: list = field(default_factory=list)
    pieces: list = field(default_factory=list)
    criteria: list = field(default_factory=list)
    assumptions: list = field(default_factory=list)
    contracts: list = field(default_factory=list)  # the S6 rows
    strategy_word: str = ""
    size_class: str = "Small"
    stack_name: str = ""
    estimate_text: str = ""
    problems: list = field(default_factory=list)

    @classmethod
    def from_blueprint(cls, bp, problems: list | None = None) -> "BlueprintReview":
        from ..estimation import default_calibration

        cal = default_calibration()
        counter = TokenCounter()
        budget = 24_000  # the Standard tier cap by default; the cap comes from the computer check
        pieces = []
        token_estimates = []
        for piece in bp.pieces_in_order():
            packet_tokens = estimate_tokens(piece.purpose) + cal.packet_overhead_tokens
            token_estimates.append(packet_tokens)
            low, high = piece_estimate(packet_tokens, reading_wps=cal.reading_wps,
                                       writing_wps=cal.writing_wps,
                                       check_seconds=cal.check_seconds,
                                       expected_words=cal.expected_words,
                                       attempts_factor=cal.attempts_factor)
            pieces.append(
                PieceView(
                    label=piece.label(),
                    title=piece.title,
                    purpose=piece.purpose,
                    size_word=screens.size_word(packet_tokens, budget),
                    estimate=plain_range(low, high),
                )
            )
        from ..estimation import project_estimate

        total_low, total_high = project_estimate(
            token_estimates, cal.reading_wps, cal.writing_wps,
            check_seconds=cal.check_seconds)
        from ..stacks import stack_for

        try:
            stack_name = stack_for(bp.stack).plain_name
        except KeyError:
            stack_name = bp.stack
        contracts = [
            {"id": c.id, "name": c.name, "plain": c.plain_text}
            for c in bp.contracts
        ]
        strategy_words = {
            "layers": "layer by layer",
            "slices": "one slice at a time",
            "hybrid": "layers with slices inside",
        }
        return cls(
            name=bp.name,
            goal=bp.summary.get("goal", ""),
            features=list(bp.summary.get("features", [])),
            non_goals=list(bp.summary.get("non_goals", [])),
            parts=[{"name": p.name, "purpose": p.purpose, "depends_on": list(p.depends_on)} for p in bp.parts],
            pieces=pieces,
            criteria=[c.text for c in bp.criteria],
            assumptions=[a.text for a in bp.assumptions],
            contracts=contracts,
            strategy_word=strategy_words.get(bp.strategy, bp.strategy),
            size_class=bp.size_class,
            stack_name=stack_name,
            estimate_text=plain_range(total_low, total_high),
            problems=[p.message for p in (problems or [])],
        )

    def can_start(self) -> bool:
        """Start is enabled only when the code checks are clean (BPR-9)."""
        return not self.problems
