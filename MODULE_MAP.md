# Module Map

> Maintain one row per independently meaningful module. This map describes
> implemented reality, not only the intended design.

| Module ID | Parent | Responsibility | Public contract | Owned data | Required dependencies | Optional dependencies | Owner/path | Test command |
|---|---|---|---|---|---|---|---|---|
| adapters | studio | Engine adapters: Chat Completions + Responses routes, capability probe, local-app detection, health waiting, download streaming, error codes | `EngineAdapter`, `ChatRequest`, `Chunk`, `ProviderError`, `probe`, `detect`, `wait_until_healthy`, `free_port`, `download.stream_to_file` | none | tokens, words | none | `studio/adapters/` | `bash scripts/run_tests.sh 'test_adapters.py'` |
| benchmark | studio | The benchmark harness (ENG-9 support, spec 6.3): the four build-test stages and a measured speed per catalog entry, persisted as the `build_tests` results the catalog gate demands | `run_benchmark`, `run_build_stages`, `measure_speed`, `BenchmarkResult` | catalog `build_tests` shape | adapters, blueprint, build | none | none | `studio/benchmark.py` | `bash scripts/run_tests.sh 'test_benchmark.py'` |
| blueprint | studio | Blueprint data model (spec 7.1), BP code checks, layered planner | `Blueprint`, `check_blueprint`, `plan_blueprint`, `order_and_milestones` | blueprint JSON shape | adapters, jsonio, tokens | none | `studio/blueprint/` | `bash scripts/run_tests.sh 'test_blueprint.py'` |
| build | studio | The autonomous build: state machine, tool loop, tester-first flow, repair ladder, assembly, gates | `BuildDriver`, `BuildState`, `BuilderTools`, `ToolLoop` | build events (via events) | adapters, blueprint, codemap, context, events, jsonio, projects, runner, sandbox, stacks, words, tokens | none | `studio/build/` | `bash scripts/run_tests.sh 'test_build.py'` |
| catalog | studio | Model catalog entries, fit labels, recommendations | `load_catalog`, `fit_label`, `recommend` | catalog JSON shape | none | none | `studio/catalog.py` | `bash scripts/run_tests.sh 'test_computer_check.py'` |
| change | studio | Change plans (CHG-1..3): ranked candidates, a fresh planner session over signatures only, the closure (dependents rebuild, covered checks run), the fix's failing check first; opening an existing project (CHG-4): manifest detection, baseline checks, work branch; the bring-in flow (CHG-6) | `candidates`, `plan_change`, `closure`, `open_existing`, `bring_in`, `ChangePlan` | ledger reads, `.studio/existing_project.json` | adapters, codemap, jsonio, projects, runner, sandbox, stacks | none | `studio/change.py` | `bash scripts/run_tests.sh 'test_change.py'` |
| codemap | studio | Code map: extraction, graph, PageRank, budget rendering, incremental rebuild | `build_map`, `rank`, `render` | codemap cache files | tokens | none | `studio/codemap.py` | `bash scripts/run_tests.sh 'test_codemap.py'` |
| computer_check | studio | Machine check: memory/graphics/disk/cpu/tools/safety, tiers, caps | `run_check`, `ComputerSummary`, `detect_landlock` | none | none | ctypes (always present) | `studio/computer_check.py` | `bash scripts/run_tests.sh 'test_computer_check.py'` |
| connections | studio | Connections to other local apps (S18): loopback-only addresses, keys as env-var names (ENG-14/SAF-12), verify + store | `connect`, `verify`, `Connection`, `ConnectionStore`, `KNOWN_APPS` | `connections.json` (0600, config dir) | adapters, words | none | `studio/connections.py` | `bash scripts/run_tests.sh 'test_connections.py'` |
| context | studio | The working-space packet: budget math, 8 sections, trimming, split signal | `build_packet`, `Budget`, `Packet` | none | blueprint, tokens | none | `studio/context.py` | `bash scripts/run_tests.sh 'test_context.py'` |
| depgate | studio | Dependency gate D-01..D-09 with injectable registry | `DependencyGate`, `Decision`, `LocalCache` | library cache | none | none | `studio/depgate.py` | `bash scripts/run_tests.sh 'test_depgate.py'` |
| downloads | studio | The download manager (ENG-6): one model at a time through a .part file, Range resume, size agreement with the catalog, disk-space guard, whole-file hash verification with delete-on-mismatch, pause/resume | `DownloadManager`, `DownloadTask`, `pause`, `clear_part` | none (part/dest files live in the models folder) | adapters, words | none | `studio/downloads.py` | `bash scripts/run_tests.sh 'test_downloads.py'` |
| engine_local | studio | The built-in engine process (ENG-1): loopback, fresh key per start, health wait, honest stop/unload | `BuiltInEngine`, `server_command`, `find_engine_binary`, `new_api_key` | none (the key is never persisted) | adapters, words | none | `studio/engine_local.py` | `bash scripts/run_tests.sh 'test_engine_local.py'` |
| estimation | studio | Time estimates per piece and project | `piece_estimate`, `plain_range` | none | none | none | `studio/estimation.py` | `bash scripts/run_tests.sh 'test_results.py'` |
| events | studio | Hash-chained, tamper-evident event log | `EventLog`, `Event` | event chain semantics | none | none | `studio/events.py` | `bash scripts/run_tests.sh 'test_events.py'` |
| jsonio | studio | Loose JSON parsing for helper replies | `parse_json_loose`, `strip_code_fences` | none | none | none | `studio/jsonio.py` | (via planner tests) |
| models | studio | The models screen's data layer (S17): GGUF inspection, quant/size hints, unfinished-download flags, catalog pairing with honest fit labels | `scan_models`, `model_rows`, `pair_entries`, `load_entries`, `missing_file_message` | none | catalog, words | none | `studio/models.py` | `bash scripts/run_tests.sh 'test_models.py'` |
| paths | studio | Where data lives (spec 7.5) | `data_dir`, `models_dir`, `held_out_dir` | none | none | none | `studio/paths.py` | (via storage tests) |
| projects | studio | Project folders: rules, scaffold, git restore points, ledger, secret scan | `scaffold`, `validate_project_folder`, `restore_point`, `secret_scan` | `.studio/` layout | blueprint, stacks | git binary | `studio/projects.py` | `bash scripts/run_tests.sh 'test_projects.py'` |
| results | studio | Honest statuses, chip, report assembly | `build_report`, `chip_for`, `criterion_status` | none | none | none | `studio/results.py` | `bash scripts/run_tests.sh 'test_results.py'` |
| runner | studio | Trusted runner: hashes, counting, T-01..T-07 | `TrustedRunner`, `CheckOutcome`, counting adapters | none | sandbox | none | `studio/runner.py` | `bash scripts/run_tests.sh 'test_runner.py'` |
| sandbox | studio | Layered sandbox: Landlock, rlimits, argv-only, protection honesty | `Sandbox`, `SandboxPaths`, `CommandSpec`, `escape_probe` | none | none | none | `studio/sandbox.py` | `bash scripts/run_tests.sh 'test_sandbox.py'` |
| packaging_data | studio | What the packaging ships: desktop keys, install paths (spec 8); drift-checked by tests | `DESKTOP_KEYS`, `INSTALL_PATHS` | none | none | none | `studio/packaging_data.py` | `bash scripts/run_tests.sh 'test_spec_words.py'` |
| stacks | studio | Project kinds and runbooks (spec 8.4) | `STACKS`, `stack_for`, `not_checked_items` | none | none | none | `studio/stacks.py` | `bash scripts/run_tests.sh 'test_stacks.py'` |
| storage | studio | SQLite WAL store, settings, projects, events; version guard | `Store`, `StoreIncompatible` | database schema | events | none | `studio/storage.py` | `bash scripts/run_tests.sh 'test_storage.py'` |
| tokens | studio | Token estimates, pages, counter fallback | `estimate_tokens`, `TokenCounter`, `pages` | none | none | none | `studio/tokens.py` | `bash scripts/run_tests.sh 'test_tokens.py'` |
| words | studio | Writing rules enforcement + message formula | `scan_for_banned_words`, `message` | none | none | none | `studio/words.py` | `bash scripts/run_tests.sh 'test_words.py'` |
| ui | studio | GTK 4 / libadwaita shell; wording as data; flow view-models (S2→S3→S4); widget bindings for home, S17 and S4 with pure text builders | `screens` (data), `keys` (keyboard map, 10.1), `flows` (view-models), `views` (text + widget builders), `main` (guarded) | none | (composes any) | PyGObject (system) | `studio/ui/` | `bash scripts/run_tests.sh 'test_ui.py'`; `bash scripts/run_tests.sh 'test_flows.py'`; `bash scripts/run_tests.sh 'test_views.py'`; `bash scripts/run_tests.sh 'test_keys.py'` |

## Rules

- Identify modules by capability and ownership, not arbitrary file count.
- Apply the same independence test recursively to meaningful subfeatures.
- Parent modules compose children; child implementation remains private.
- Do not split trivial helpers solely to create more modules.
- The interface composes the engine; the engine never imports `studio.ui`.
- Every new module gets a row here and an `ALLOWED` entry in
  `tests/test_arch.py` in the same change.
