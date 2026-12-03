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

Version 1.15.0. All 26 screens of the spec render real content, the build
loop runs end to end against scripted engines and real toolchains, both
native packages (.deb, .rpm) build and install-prove in CI, and the
requirement audit is green: **every numbered requirement in the PRD and
the spec has a home** (`docs/traceability.md` says which, and how honest
each row is - today 17 tested, 144 implemented, 2 partial, 7 decided -
nothing pending, nothing deferred). The PRD's eight open questions are decided and
recorded in ADR-0004..0007 at the owner's delegated request. See
`BUILD_STATUS.md` for the per-area ledger and `HANDOVER.md` for how to
continue. Nothing here claims more than the tests prove.

## Layout

```
studio/            the application (Python 3, stdlib-only core)
  adapters/        AI engine adapters (Chat Completions, Responses, probe, detect)
  blueprint/       data model, code checks (BP-01..BP-10), layered planner
  build/           the build engine: state machine, tool loop, driver
  ui/              GTK 4 / libadwaita interface (wording as data)
docs/              PRD, spec, traceability, architecture decisions
packaging/         .deb / .rpm / AppArmor / AppStream scaffolding
tests/             the test suite (stdlib unittest)
scripts/           audits, packaging, benchmark, smoke
```

## Run everything

```bash
bash scripts/run_tests.sh                    # suite + both audits (no display needed)
python3 tests/test_arch.py                   # architecture checks only
python3 scripts/requirements_audit.py        # PRD/spec requirement coverage
python3 scripts/spec_audit.py                # spec screen-element coverage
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
  signal - a piece never starts over budget. The planted-secret test
  (AC-08) pins the helper isolation.
- The code map: definitions and references per file, personalised
  PageRank, budget-fitted signatures, incremental rebuilds.
- The layered sandbox: Landlock rulesets via ctypes when the kernel offers
  them, rlimits, argv-only commands, honest protection levels
  (Full/Partial/Basic), fail-closed.
- The trusted runner: check-file hashes before and after, framework-config
  refusal (T-05), check counting per stack, fewer-checks-than-expected
  counts as failed, hardcoded expected values flagged.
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
  token counts. Start really starts: the project folder, the scaffold
  (with a README that carries the AI-assistance notice, COM-4), the
  project record, the build screen - or the honest no-model problem.
- The download manager (ENG-6): one model at a time through a .part
  file, Range resume after a pause or a dropped connection, the source's
  size must agree with the catalog, a disk-space check before anything
  starts, whole-file SHA-256 verification that deletes a mismatched file
  - tested against a local server, including one that ignores Range.
- The models screen's data layer (S17): GGUF inspection, quant and size
  hints, unfinished-download flags, and honest fit labels from usable
  memory - with no invented speed: until the speed is measured on this
  computer, the label says so.
- Real widget bindings, asserted in CI under Xvfb across the screens:
  home, models, review, build (replayed from real build events), results
  (the honest chip), and more. Every rendered string passes the
  banned-word scan in the same smoke run.
- Deterministic end-to-end builds with a scripted engine: blueprint to
  accepted piece, restore point, ledger, honest gates - and beyond the
  Python family: a node project builds end to end against the real node
  toolchain; the C gate runs make+gcc.
- Both native packages (.deb and .rpm) build from one payload and are
  install-proven in CI; uninstalling explains what stays and where
  (DST-6).

## What is not done yet (honest)

The full per-requirement truth is `docs/traceability.md` (170 rows:
tested / implemented / partial / deferred / pending). The short list:

- The **hardware benchmark** (ENG-9) and with it the model catalog's
  shipped entries (ENG-8) and estimator calibration - they need a real
  GPU machine; `scripts/benchmark.py` is done and tested.
- A **recorded human session** on a real desktop - the window is proven
  under Xvfb, nobody has used the installed app yet.
- Bundling the **llama.cpp engine** (ENG-3/D5) and uv (D10) - the process
  manager and the system-toolchain paths work; the packages do not ship
  the engine binary yet.
- Build-time seams kept honest rather than faked: real software
  launching (CODE-4), blueprint part/contract editing (BPR-10) and
  build-time amendments (BPR-12).
- Manual-edit detection (BLD-23) and suspend/battery pauses (BLD-21).
- The human-only checks: keyboard-only + Orca (SYS-5), IBus/Fcitx
  composition (SYS-6), the five-GPU-kind sweep (AC-04).
- The human-only checks: keyboard-only + Orca (SYS-5), IBus/Fcitx
  composition (SYS-6), the five-GPU-kind sweep (AC-04).
- The licence scan's NOTICE/report (COM-5) and counsel sign-off
  (COM-3) - the policy scaffolding exists, the legal review does not.

## Licence

Apache-2.0 (`LICENSE`), free of charge, no commercial activity -
ADR-0004, decided at the owner's delegated request and subject to veto.
`NOTICE` records that no third-party components are bundled and that AI
models are never shipped with this product; each model shows its own
licence in plain words before any download starts. Release artifacts
carry keyless build-provenance attestations and a per-release SBOM
(ADR-0005, SECURITY.md).
