# Architecture Overview

> Keep this document factual and synchronized with the implementation. Do
> not describe planned architecture as implemented.

## 1. System summary

- Purpose: a Linux desktop app that plans and builds software locally,
  piece by piece, with honest verification (PRD v4.0).
- Project type: desktop application, graphical only.
- Runtime/deployment shape: a modular monolith - one Python process for
  the interface and services; the AI engine is always a separate process
  (built-in llama.cpp or a connected local app); every generated command
  runs in the sandbox.
- Primary technologies: Python 3.10+, GTK 4 + libadwaita (PyGObject) for
  the interface, sqlite3 for saved data, git for project history.
- Supported environments: Linux desktop, Wayland and X11; the engine core
  also runs headless (the tests prove it).

## 2. Architectural approach

Agent-First Recursive Modular Architecture (the Global AI Agent
Development Standard), adapted to the PRD's decided stack:

- **Modular monolith**: one deployable app; no microservices, no plugins
  (the PRD explicitly refuses plug-ins and MCP servers in the product).
- **Ports and adapters**: every AI engine sits behind the adapter contract
  (`studio/adapters`), so the built-in engine and any OpenAI-compatible
  local app are interchangeable (ENG-10/13).
- **Contract-driven development**: blueprint contracts are typed stubs;
  the ledger is extracted from code, not from helper descriptions (BLD-8).
- **Event sourcing**: a build is an event-sourced state machine; recovery,
  history and screens read the same record (PRD 15).
- **Architecture fitness functions**: `tests/test_arch.py` enforces the
  dependency table, cycle freedom, and the network/shell exclusivity rules
  on every run.

Patterns deliberately not used: microservices (one machine, one app),
runtime-loadable plugins (attack surface), a `utils` dumping ground
(every module owns its code; leaves are `tokens`, `words`, `jsonio`,
`events`, `paths`).

## 3. Runtime and build overview

- Entry point: `studio.ui.app:main` (GTK). The interface composes the
  engine; the engine never imports the interface.
- Discovery/registration: none needed - ordinary Python packages; module
  boundaries are import boundaries enforced by the arch checks.
- Data: SQLite in WAL mode in the person's data folder; the `events`
  table is the source of truth for builds (spec 7.5). Projects are normal
  git folders with a hidden `.studio/` (blueprint, ledger, conventions).
- The sandbox: every generated command is an argv array from the stack's
  runbook, launched under rlimits + Landlock where the kernel offers it,
  with an honest protection level (Full/Partial/Basic, spec 6.19).
- Build/registration: `pip install -e .` for development; native .deb/.rpm
  packages for distribution (scaffolding in `packaging/`).

## 4. Module hierarchy

See `MODULE_MAP.md` for the full ownership table.

```
studio (host)
├── ui            GTK 4 interface; wording as data (screens.py)
├── build         scheduler, driver, tool loop, state machine
├── blueprint     model, BP checks, layered planner
├── context       working-space packet builder
├── codemap       definitions/references graph + PageRank
├── adapters      engine adapters, capability probe, detection
├── runner        trusted runner and test integrity (T-01..T-07)
├── sandbox       layered sandbox, protection levels
├── depgate       dependency gate (D-01..D-09)
├── projects      folders, scaffold, restore points, secret scan
├── catalog       model catalog + fit labels
├── computer_check machine check: tiers, caps, protection
├── stacks        project kinds and runbooks
├── results       honest statuses and the report
├── estimation    time estimates
├── events        hash-chained event log
├── storage       SQLite WAL store + version guard
└── leaves: tokens, words, jsonio, paths
```

## 5. Dependency rules

See `DEPENDENCY_RULES.md`; enforced by `tests/test_arch.py`.

## 6. Contracts and communication

- `adapters.EngineAdapter`: probe / list_models / chat / cancel /
  count_tokens. Requests carry the full conversation always (ENG-13);
  failures map to the eight `ProviderError` codes, one plain message each.
- `build.BuildDriver`: scaffold / run_tester / run_piece / assemble_layer /
  final_assembly / run_all. Piece outcomes are `PieceOutcome`.
- `events.EventLog.append(project_id, kind, details)`: the single way to
  record a build change; `verify` detects tampering.
- `runner.TrustedRunner.run_checks(...)`: the only path that executes
  checks, owning T-01..T-07.
- `sandbox.Sandbox.run(spec, cwd)`: the only path that spawns processes,
  argv arrays only, no shell ever.

## 7. Data ownership and lifecycle

- `storage` owns the database and its schema version; an older app refuses
  newer data (`StoreIncompatible`).
- `projects` owns the project folder layout, the ledger and restore
  points; deleting source code never deletes user data (GAADS section 8).
- `events` owns the event chain; `build.state` derives views from it.
- The sandbox owns nothing persistent: temporary folders only, cleaned by
  the command's exit.

## 8. Module lifecycle

- Enable/disable: modules are enabled by import; there is no runtime
  disable yet, and none is claimed.
- Removal: a module is removed by deleting its package and its rows in
  `MODULE_MAP.md` + `ALLOWED` in `tests/test_arch.py`; the arch tests then
  fail on any stale importer, which is the removal test.
- Restart requirements: the interface requires the GTK libraries at start;
  the engine never does.

## 9. Verification

| Check | Command | Status |
| --- | --- | --- |
| Full test suite (360 tests) | `bash scripts/run_tests.sh` | green locally |
| Architecture checks | `python3 tests/test_arch.py` | green locally |
| Interface wording (banned words) | inside the suite | green locally |
| Deterministic e2e build | inside the suite (`test_build.py`) | green locally |
| GTK window behavior | needs a display + PyGObject | NOT RUN here; recorded honestly |

## 10. Key decisions

See `docs/adr/`: ADR-0001 (PRD stack), ADR-0002 (stdlib-only core),
ADR-0003 (sandbox honesty on kernel 5.10).
