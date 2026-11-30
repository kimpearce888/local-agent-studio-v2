# Local Agent Studio

A Linux desktop app that plans and builds software on your own computer.
You describe what you want; the app plans the whole project, cuts it into
small pieces sized to fit the AI model's working space, builds one piece at
a time with a fresh helper for each, writes the checks with a different
helper, assembles the pieces in layers, and reports honestly what was and
was not verified.

This repository implements the **PRD v4.0** (`docs/prd-v4.0.md`) and its
**Product Specification v3.0** (`docs/spec-v3.0.md`), following the Global
AI Agent Development Standard (Agent-First Recursive Modular Architecture).

## Status

Version 0.1.0 - architecture baseline + working engine core. See
`BUILD_STATUS.md` for the honest per-area state and `HANDOVER.md` for how
to continue. Nothing in this README claims more than the tests prove.

## Layout

```
studio/            the application (Python 3, stdlib-only core)
  adapters/        AI engine adapters (Chat Completions, Responses, probe, detect)
  blueprint/       data model, code checks (BP-01..BP-10), layered planner
  build/           the build engine: state machine, tool loop, driver
  ui/              GTK 4 / libadwaita interface (wording as data)
docs/              PRD, spec, architecture decisions
packaging/         .deb / .rpm / AppArmor / AppStream scaffolding
tests/             the test suite (360 tests, stdlib unittest)
```

## Run everything

```bash
python3 -m unittest discover -s tests        # full suite (no display needed)
bash scripts/run_tests.sh                    # the same, from any directory
python3 tests/test_arch.py                   # architecture checks only
```

The engine core imports with no GUI libraries installed; the GTK interface
imports honestly fail at startup when the system libraries are absent, and
the tests skip with a recorded reason instead of pretending.

## What works today (tested, not claimed)

- Blueprint planning in layers (system, parts, contracts, pieces) against
  any OpenAI-compatible engine, with format-repair rounds and code checks
  BP-01..BP-10; an invalid blueprint can never start building.
- The working-space packet builder: budget math (W/R/P/A), the eight
  sections with their shares, trimming from the bottom, and the split
  signal - a piece never starts over budget.
- The code map: definitions and references per file, personalised
  PageRank, budget-fitted signatures, incremental rebuilds.
- The layered sandbox: Landlock rulesets via ctypes when the kernel offers
  them, rlimits, argv-only commands, honest protection levels
  (Full/Partial/Basic), fail-closed.
- The trusted runner: check-file hashes before and after, check counting
  per stack, fewer-checks-than-expected counts as failed, hardcoded
  expected values flagged.
- The dependency gate: registry lookup, approved list, misspelling guard
  (edit distance 2), young/low-usage and licence questions, version+hash
  pinning.
- The build driver: tester writes checks first (red on stubs, vacuous
  checks rewritten then dropped, files made read-only and hashed), the
  builder works through five abilities with no shell and no network,
  repairs fresh-session, and the ladder escalates split - approach -
  stronger model - Needs you. Events are hash-chained and replay.
- The built-in engine process (ENG-1): loopback, a fresh random key per
  start (never written down), a health wait within the start budget,
  stop politely then firmly - verified against a fake engine server run
  as a subprocess.
- Connections to other local apps (S18): loopback-only addresses for the
  five known apps, the access key remembered as an environment-variable
  NAME only (the saved file is proven to never contain the key value),
  verification through the model list.
- The request-to-blueprint flow (S2 → S3 → S4): quick questions per job
  type, the planner behind it, code checks gating Start, and a review
  model that shows pieces with size words and estimate ranges - never
  token counts.
- The download manager (ENG-6): one model at a time through a .part
  file, Range resume after a pause or a dropped connection, the source's
  size must agree with the catalog, a disk-space check before anything
  starts, whole-file SHA-256 verification that deletes a mismatched file
  - tested against a local server, including one that ignores Range.
- The models screen's data layer (S17): GGUF inspection, quant and size
  hints, unfinished-download flags, and honest fit labels from usable
  memory - with no invented speed: until the speed is measured on this
  computer, the label says so.
- Real widget bindings, asserted in CI under Xvfb: the home screen (the
  four kinds of work), the models screen (catalog rows through the
  computer check), the review screen (the plan in plain words with Start
  gated on the code checks), the build screen (piece rows and progress
  replayed from real build events, with the build's questions listed),
  the results screen (the honest chip, the criteria, how to run it), and
  an honest placeholder for the screens
  whose widgets aren't built yet. Every rendered string passes the
  banned-word scan in the same smoke run. The suite's 360 tests run
  headless everywhere.
- Deterministic end-to-end build with a scripted engine: blueprint to
  accepted piece, restore point, ledger, honest gates.

## What is not done yet (honest)

- The connect screen (S18): a real click-through in CI - Test runs the
  connections layer against a loopback server, Save writes the 0600
  connections file, and an outside address is refused honestly.
- The benchmark harness and the packaging pipeline: the build-test
  stages, a measured speed, and real .deb/.rpm builds with one version
  everywhere (the .deb build is tested in the suite).
- The request path, end to end, asserted in CI: Home -> the request
  box (S2) -> the quick questions (S3) -> the review (S4), with Make a
  blueprint gated on the flow and on a model connection.
- The projects screen (S15) with the spec's filters and a size footer,
  and the history screen (S13) with the events in plain words - both
  driven through a real store in the CI display smoke.
- The build-path detail screens: one piece's details (S5), the
  questions that need an answer with a real answer path (S8), and the
  run instructions (S12) - the answer and run actions are honest about
  the seams that are not set up yet.
- Settings (S19) with two preferences that persist, the privacy
  activity screen (S20), and opening an existing project folder (S26)
  with the report in plain words.
- Starters (S16): the ten ready-made shortcuts, each opening the
  request screen pre-filled. The problem screen (S9) with the message
  catalogue's system problems in plain words.
- Help (S21) with sixteen real topics and a search that works, and
  the code view (S11) reading the built files back from the project
  folder with line numbers.
- The dialogs: welcome back (S22), save and share (S23) with a real
  writer, the redacted problem report (S24) with its included and
  not-included lists, and about (S25) with the licences.
- Start (S4) creates the build session: the folder, the scaffold, the
  project record, and the build screen - or the honest no-model
  problem.
- The contract screen (S6) from the review's contract buttons: the
  promise in plain words and its read-only code stub. Every screen in
  the spec renders real content, including the first-run guide (S1)
  over the computer's real check.
- The estimator calibration: benchmark results become the coefficients
  they actually measure; everything else stays a labelled default
  (scripts/benchmark.py writes calibration.json beside its results).
- The change layer and its screen (S14): candidates ranked against the
  request, a plan over signatures only, the closure computed in code,
  the fix's failing check first, and the plan card rendered with Build
  gated on a clean plan. The existing-project flow never touches the
  person's branch until they bring changes in.
- Most screens still show the placeholder; their data layers are all
  built and tested.
- The model catalog has no shipped entries yet (build-test results from
  real hardware are required first).
- Milestones/runbook execution per stack beyond the Python family,
  change plans (CHG), the results screen, packaging install scripts.

## Licence

Proprietary pending the product owner's decision (PRD OQ-1). No licence
file is shipped until that decision is made.
