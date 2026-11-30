# Changelog

All notable changes to this project are recorded here. The format follows
Keep a Changelog; versions are semver.

## [0.1.0] - 2026-11-30

### Added

- Architecture baseline per the Global AI Agent Development Standard:
  AGENTS.md, ARCHITECTURE.md, MODULE_MAP.md, DEPENDENCY_RULES.md, ADR
  0001-0003, and the executable architecture checks (`tests/test_arch.py`).
- AI engine adapters (`studio/adapters`): Chat Completions and Responses
  routes over stdlib HTTP with streaming, the capability probe (at most
  eight small requests), local-app detection for LM Studio / Unsloth
  Studio / Ollama / llama.cpp / vLLM, and the eight error codes with one
  plain message each. Full history travels with every request (ENG-13).
- Blueprint planning in layers (`studio/blueprint`): system, parts,
  contracts per part, pieces per part, code-computed order and
  milestones; format-failure repairs (BP-01) up to three rounds; code
  checks BP-01..BP-10 so an invalid blueprint can never start building.
- The working-space packet builder (`studio/context`): W/R/P/A budget
  math, the eight sections with their shares, trimming from the bottom,
  the split signal, observation masking and the 12-turn cap.
- The code map (`studio/codemap`): definitions and references, undirected
  personalised PageRank (0.85), budget-fitted signature rendering, and
  hash-based incremental rebuilds.
- The layered sandbox (`studio/sandbox`): argv-only commands, rlimits,
  Landlock via ctypes where the kernel offers it, honest Full/Partial/
  Basic levels, fail-closed behavior, timeout tree-kill (ADR-0003).
- The trusted runner (`studio/runner`): check-file hash verification
  before and after runs, per-stack check counting (pytest + unittest),
  fewer-checks-than-expected counts as failed (T-03), hardcoded expected
  values flagged (T-06), trimmed failure output.
- The dependency gate (`studio/depgate`): D-01..D-09 with an injectable
  registry - approved list, misspelling guard (edit distance 2), young /
  low-usage / licence questions, version+hash pinning, local cache.
- The build engine (`studio/build`): event-sourced state machine with
  replay; tester-first checks (red on stubs, vacuous -> rewrite -> drop,
  read-only + hashed); the Builder's five abilities with no shell and no
  network; the repair ladder (split -> different approach -> stronger
  model -> Needs you); acceptance by code; layer assembly; final gates
  recorded honestly, including `not_checked`.
- Project folders (`studio/projects`): SAF-6 refusals, code scaffold,
  contract stubs, `.studio/` layout, git restore points, secret scan
  (SAF-7), the contract ledger.
- Computer check, model catalog + fit labels, stacks/runbooks, honest
  results, time estimates, hash-chained events, SQLite WAL storage with
  a forward-only version guard.
- The GTK 4 / libadwaita interface layer with every default string as
  data (`studio/ui/screens.py`), the S1-S26 inventory, and the banned-
  word enforcement (AC-33).
- The test suite: 184 tests, green headless, stdlib only, including the
  deterministic end-to-end build with a scripted engine.
