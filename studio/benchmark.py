"""The benchmark harness (ENG-9 support, spec 6.3): the build-test stages
and a measured speed per catalog entry, persisted as the results the
catalog gate demands.

Run this on the benchmark machine with a real engine and a real model
file. In tests it runs against the scripted engine, which proves the
harness's structure and pass/fail logic without inventing any number:
every speed and every timing here is measured, never assumed.
"""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field

from .adapters.messages import ChatRequest
from .blueprint.checks import check_blueprint
from .blueprint.planner import PlannerConfig, PlanningError, plan_blueprint
from .build.engine import BuildDriver

# The catalog gate demands these four stages, each with pass/date/version.
REQUIRED_STAGES = ("blueprint", "checks_written", "pieces_built", "edit_format")

# The fixed speed load: the same request every time, so runs are comparable.
SPEED_PROMPT = (
    "Write exactly one short paragraph about a bakery's weekly order "
    "summary, then stop."
)


@dataclass
class StageResult:
    stage: str
    passed: bool
    seconds: float
    note: str = ""


@dataclass
class BenchmarkResult:
    entry_id: str
    model_file: str
    sha256: str
    date: str
    app_version: str
    stages: list = field(default_factory=list)  # StageResult dicts
    words_per_second: float = 0.0
    minutes_taken: float = 0.0

    def catalog_block(self) -> dict:
        """The `build_tests` shape the catalog loader validates (6.3)."""
        return {
            stage["stage"]: {
                "pass": stage["passed"],
                "date": self.date,
                "version": self.app_version,
            }
            for stage in self.stages
        }

    def to_dict(self) -> dict:
        return asdict(self)


def measure_speed(engine, model: str, rounds: int = 3) -> float:
    """Words per second from timed generations of the fixed load.

    The median of the rounds is returned; 0.0 means nothing was measured.
    """
    from .adapters.messages import Message

    rates = []
    for _ in range(max(1, rounds)):
        started = time.monotonic()
        words = 0
        done = False
        for chunk in engine.chat(ChatRequest(model=model, messages=[
            Message(role="user", content=SPEED_PROMPT),
        ])):
            if chunk.kind == "word" and chunk.text:
                words += len(chunk.text.split())
            elif chunk.kind == "done":
                done = True
        seconds = time.monotonic() - started
        if done and words and seconds > 0:
            rates.append(words / seconds)
    if not rates:
        return 0.0
    rates.sort()
    return round(rates[len(rates) // 2], 1)


def _plan_benchmark_blueprint(engine, model: str) -> tuple:
    """Layer the benchmark blueprint; the blueprint stage passes if it is clean."""
    config = PlannerConfig(model=model)
    import datetime

    created = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    bp = plan_blueprint(
        engine, config,
        request="Track orders for a small bakery: a customer list and a weekly "
                "summary, run from the command line.",
        answers={"kind": "app", "size": "small"},
        blueprint_id="bp-benchmark",
        name="Bakery orders benchmark",
        created=created,
    )
    return bp, check_blueprint(bp, require_checks=False)


def run_build_stages(engine, model: str, folder, blueprint=None,
                     checks_command=None, check_counter=None,
                     build_command=None, window_tokens: int = 24_000) -> list:
    """Run the four build-test stages against the engine.

    - blueprint: a clean blueprint (planned here when none is given);
    - checks_written: the driver writes the first piece's checks first;
    - pieces_built: every piece is accepted end to end;
    - edit_format: the engine answers the piece tasks in the expected
      format (whole files that pass the checks).
    The commands follow the stack's runbook (spec 8.4: templates, never
    free-form shell); the caller can pass the stack's exact commands.
    """
    stages = []
    started = time.monotonic()
    if blueprint is None:
        try:
            blueprint, problems = _plan_benchmark_blueprint(engine, model)
        except PlanningError as exc:
            stages.append(StageResult("blueprint", False, 0.0,
                                      f"unreadable plan: {exc.layer}"))
            return stages
    else:
        problems = check_blueprint(blueprint, require_checks=False)
    stages.append(StageResult("blueprint", not problems, time.monotonic() - started,
                              f"{len(problems)} problems" if problems else "clean"))

    driver = BuildDriver(
        blueprint, folder, engine, model=model, window_tokens=window_tokens,
        project_id="bench", checks_command=checks_command,
        check_counter=check_counter, build_command=build_command,
    )
    driver.scaffold()

    started = time.monotonic()
    pieces = blueprint.pieces_in_order()
    # Checks are written before any code (BLD-4): the tester runs for every
    # piece first, then the build loop. The registry is the evidence. A
    # reply the driver cannot read is a failed stage, not a crashed harness.
    try:
        for piece in pieces:
            driver.run_tester(piece)
    except Exception as exc:  # noqa: BLE001 - the stage fails, recorded honestly
        note = f"tester reply unreadable: {exc.__class__.__name__}"
        stages.append(StageResult("checks_written", False,
                                  time.monotonic() - started, note))
        stages.append(StageResult("pieces_built", False, 0.0, "not attempted"))
        stages.append(StageResult("edit_format", False, 0.0, "not attempted"))
        return stages
    checks_ok = bool(driver.check_registry)
    stages.append(StageResult("checks_written", checks_ok,
                              time.monotonic() - started,
                              "checks registered first" if checks_ok
                              else "no checks were written"))

    started = time.monotonic()
    try:
        outcome = driver.run_all()  # the pieces are checked; build and assemble
    except Exception as exc:  # noqa: BLE001 - recorded, never swallowed
        stages.append(StageResult("pieces_built", False, time.monotonic() - started,
                                  f"build stopped: {exc.__class__.__name__}"))
        stages.append(StageResult("edit_format", False, 0.0, "not attempted"))
        return stages
    accepted = len(driver.state.accepted)
    total = len(pieces)
    built = accepted == total and not outcome["needs_you"]
    stages.append(StageResult("pieces_built", built, time.monotonic() - started,
                              f"{accepted} of {total} pieces accepted"))

    # The edit-format stage: the same engine formatted the piece tasks as
    # whole files the trusted runner accepted - recorded, not assumed.
    started = time.monotonic()
    stages.append(StageResult("edit_format", built, time.monotonic() - started,
                              "whole files accepted" if built else "pieces rejected"))
    return stages


def run_benchmark(entry: dict, engine, folder, model: str = "",
                  rounds: int = 3, date: str = "", blueprint=None,
                  app_version: str = "", **driver_kwargs) -> BenchmarkResult:
    """The whole harness for one catalog entry; nothing is invented.

    Pass a prepared blueprint (and the stack's commands) to test the
    build stages against a known plan; without one, the planner builds
    the benchmark blueprint from the engine itself. The app version
    comes from the entry point (scripts/benchmark.py) - the package
    never imports its own root.
    """
    model = model or entry.get("id", "bench-model")
    started = time.monotonic()
    # The entry's declared working space bounds the packet budget: the
    # benchmark runs the model inside the window it declares, never a
    # bigger one (spec 6.3: the run must reflect the entry as shipped).
    window_tokens = int(entry.get("window_tokens") or 24_000)
    stages = run_build_stages(engine, model, folder, blueprint=blueprint,
                              window_tokens=window_tokens, **driver_kwargs)
    wps = measure_speed(engine, model, rounds=rounds)
    import datetime

    stamp = date or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    return BenchmarkResult(
        entry_id=entry.get("id", ""),
        model_file=entry.get("file_name", ""),
        sha256=entry.get("sha256", ""),
        date=stamp,
        app_version=app_version,
        stages=[asdict(s) for s in stages],
        words_per_second=wps,
        minutes_taken=round((time.monotonic() - started) / 60.0, 1),
    )


def benchmark_blueprint(engine, model: str = "mock"):
    """The benchmark blueprint, for callers that want the plan itself."""
    bp, _problems = _plan_benchmark_blueprint(engine, model)
    return bp
