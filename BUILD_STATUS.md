# BUILD_STATUS

Last updated: 2026-11-30 (v0.2.0 session; repository public)

## What this repository is

The implementation of **PRD v4.0** (`docs/prd-v4.0.md`) + **Product
Specification v3.0** (`docs/spec-v3.0.md`): a Linux desktop app that
plans and builds software locally - blueprint first, small pieces, a
fresh helper per piece, checks written by a different helper, layered
assembly, honest results. Built under the Global AI Agent Development
Standard (Agent-First Recursive Modular Architecture), with the
architecture baseline (AGENTS/ARCHITECTURE/MODULE_MAP/DEPENDENCY_RULES +
ADR 0001-0003) established before broad implementation.

## Test results (this session, measured)

- **Python suite: 184 tests, all green** (`bash scripts/run_tests.sh`),
  8.5 s wall, headless, stdlib only.
- **CI green on GitHub Actions** (commit 3388a7f): the matrix on Python
  3.10/3.11/3.12 plus the `sandbox-confinement` job on a modern kernel
  (where the Landlock path is exercised) - all four jobs passed. Two CI
  failures were found and fixed on the way: the blanket `build/` ignore
  rule had excluded `studio/build/` from the pushed tree, and mock-
  patching a name that a package attribute shadows turned out to be
  version-fragile (the preset table is now an argument).
- Architecture checks green (part of the suite): declared dependency
  edges, no cycles, only adapters speak HTTP, no shell anywhere, the
  engine imports without a display.
- Deterministic end-to-end build green: blueprint -> scaffold -> tester
  (red-on-stub, hashes, read-only) -> builder tool loop -> trusted runner
  -> acceptance -> restore point -> ledger -> honest gates.
- GTK window behavior: NOT RUN here (no display, no PyGObject in this
  environment). The interface is covered by data-level tests (screen
  inventory S1-S26, banned-word scan AC-33, view logic) and the honest
  `HAVE_GTK` guard. Recorded, not claimed.

## What is implemented and tested

| Area (PRD) | What exists | Evidence |
|---|---|---|
| ENG-10/13 adapters | Chat Completions + Responses adapters over stdlib HTTP; full history every call; 8 error codes -> one plain message each; capability probe (<= 8 requests); local app detection | `tests/test_adapters.py` (13 tests, real loopback server) |
| ENG-2/4/15 computer check | Memory/graphics/disk/cpu/tools/safety reads (injectable), tiers Lite/Standard/Plus, caps 16/24/32K, 16/8-bit cache rule (never 4-bit), protection mapping | `tests/test_computer_check.py` |
| ENG-5/8 catalog | Entries with build-test gating (untested entries never shown), fit labels per 6.2, three-tier recommendation | `tests/test_computer_check.py::TestCatalog` |
| BPR-1..9 planner | Layered planning (system -> parts -> contracts per part -> pieces per part), strategy, code order + milestones; BP-01 format repairs (<= 3); BP-02..BP-10 checks; an invalid blueprint can never start | `tests/test_planner.py`, `tests/test_blueprint.py` |
| BLD-3/ENG-15 context | Packet builder: W/R/P/A budget math, 8 sections with shares, bottom-up trimming, split signal, observation masking, 12-turn cap | `tests/test_context.py` |
| BLD-4 code map | ast-based extraction, undirected personalised PageRank (0.85), budget-fitted signatures, hash-based incremental rebuild | `tests/test_codemap.py` |
| SAF-1/2/5 sandbox | argv-only runbooks per stack; rlimits + Landlock via ctypes where offered; honest Full/Partial/Basic; fail-closed; timeout tree-kill | `tests/test_sandbox.py`, ADR-0003 |
| BLD-12/T-01..07 runner | Check-file hashes before/after; per-stack counting (pytest + unittest); fewer-checks-than-expected = failed; hardcoded expected values flagged; output trimming | `tests/test_runner.py` |
| SAF-4 depgate | D-01..D-09: approved list, registry facts, edit-distance-2 misspelling guard, young/low-usage/licence questions, version+hash pinning, local cache | `tests/test_depgate.py` |
| BLD-5 tester-first | Checks written from contracts alone, red on stubs, vacuous -> rewrite <= 2 -> drop (criterion Not checked), files chmod 0444 + hashed | `tests/test_build.py` |
| BLD-6/7 piece loop + ladder | Fresh-session repairs, same-failure watchdog, split -> approach -> stronger model -> Needs you; <= 10 attempts | `tests/test_build.py`, `studio/build/engine.py` |
| BLD-8 acceptance | 300-line rule, secret scan (SAF-7), git restore point `Built: {title}`, ledger written, code map refresh | `tests/test_build.py`, `tests/test_projects.py` |
| BLD-11 gates | builds-and-starts gate runs; gates that cannot run here are recorded `not_checked`, never passed | `tests/test_build.py::test_final_gates_recorded_honestly` |
| BLD-18 events/resume | Hash-chained event log, tamper detection, replay to `BuildState`, aborted-attempt marking, resume skips accepted pieces | `tests/test_events.py`, `tests/test_storage.py`, `tests/test_build.py` |
| RES-1/2 results | Passed only with full-count passing runs; Failed first; Not checked always with a reason; chip logic; no all-green banner | `tests/test_results.py` |
| SYS-4/16 words | Banned-word scan over every default string (AC-33); three-part message formula | `tests/test_words.py` |
| SAF-6/6.10 projects | Folder refusals (home/system/existing project), scaffold by code, stubs, `.studio/`, git history from the first minute | `tests/test_projects.py` |
| 8.4 stacks | 12 runbooks, template-only commands, no shell operators, gates by kind, Not-checked items per kind | `tests/test_stacks.py` |
| ENG-1 built-in engine | The engine process managed by code: loopback, fresh random key per start (never persisted), health wait within the start budget, stop politely-then-firmly, honest idle unload (= stop); missing binary/model and start-timeout messages | `tests/test_engine_local.py` with a fake engine server subprocess |
| S18/ENG-14 connections | Loopback-only addresses; the key stored as an environment-variable NAME only, resolved at use; verification through the model list; 0600 connections file proven free of the key value | `tests/test_connections.py` |
| S2→S3→S4 flow | Quick questions per job type, planner behind the flow, code checks gate Start, review model with size words and estimate ranges in plain words | `tests/test_flows.py` |

## What is NOT done (do not claim otherwise)

- **The GTK screens render from the data, and the flows are tested at the
  view-model level; the window itself still has no display test.**
  `app.py` builds a real Adw window and sidebar - no display test has
  driven it (no PyGObject, no X display in this environment). Next UI
  increment: bind the flows to real widgets behind a display-capable
  machine or an Xvfb-based test pass.
- **Model catalog data, the models screen and the download manager**
  (ENG-6, spec 6.3): the engine process manager is done; the catalog is
  a loader with no shipped entries (build-test results required), the
  downloader is not started.
- **The connect dialog and the keyring prompt** (S18 UI): the connection
  data layer is done; the widget flow is not.
- **Change plans (CHG-1..6)**, existing-project adoption (S26), redo
  from here (6.23), milestones/runbook execution beyond the Python
  family: not started.
- **Packaging**: `packaging/` carries the layout, control files,
  AppArmor profile and AppStream data as scaffolding; the build scripts
  (make_deb/make_rpm) and install tests are pending.
- **Sandbox confinement escape tests** need a 5.13+ kernel (ADR-0003);
  the CI `sandbox-confinement` job runs them on a modern kernel, and on
  this 5.10 sandbox only the fail-closed path is testable - recorded
  honestly, not hidden.
- **Estimator calibration** (ENG-9's factor-1.5 target) and the tier
  thresholds await the benchmark; the formulas exist, the numbers are
  defaults (spec 13).

## Exact next engineering actions

1. Wire S4's review model into real GTK widgets and drive one screen
   with egui-kittest-style headless tooling for GTK (or Xvfb in CI), so
   the window itself earns a test.
2. Ship the first catalog entries with build-test results and wire the
   models screen (S17) to `catalog.recommend` + the computer check.
3. The download manager (ENG-6) with range resume and hash verification,
   behind the catalog.

## Session record - 2026-11-30 (v0.1.0 baseline)

- Read the two source documents and the development standard zip; the
  standard's skills were read directly (no Skills host in this sandbox).
- Created `kimpearce888/local-agent-studio-v2` after finding
  `kimpearce888/local-agent-studio` already occupied by the earlier
  mandate-era product line; its HANDOVER/BUILD_STATUS were respected -
  nothing there was modified.
- Architecture baseline per the bootstrap skill: capability map, module
  boundaries, dependency table, ADRs, and the pilot (the build engine
  end-to-end with a scripted engine) proved before broad implementation.
- Implemented the modules in MODULE_MAP.md and the full suite; every
  failure above was fixed to green (11 failures + 7 errors -> 184 OK).
- CI made green (matrix 3.10-3.12 + modern-kernel job); two lessons
  recorded: a blanket `build/` ignore rule had hidden `studio/build/`
  from the push, and mock-patching a name that a package attribute
  shadows is version-fragile.

## Session record - 2026-11-30 (v0.2.0, repository made public)

- Scanned the entire pushed history for credentials before publishing
  (clean; the only `ghp_` hits are the SAF-7 detector pattern and its
  synthetic test fixture), then flipped the repository to public.
- Built the three next actions from this file: the built-in engine
  process manager (with a fake engine server subprocess in tests), the
  S18 connections layer (key as an env-var name only), and the S2->S3->S4
  flow view-models. Two law violations found by the suite and fixed:
  `engine_local` imported socket directly (port selection moved into the
  adapters layer) and `detect.list_models` leaked raw HTTP errors.
- Suite: 219 tests green headless; docs updated; version 0.2.0.
- Credentials for the account remain stored locally at
  `/home/z/my-project/.github-credentials` (user-provided, gitignored)
  and used only for pushes to the user's own repositories.
