# BUILD_STATUS

Last updated: 2026-12-03 (v1.15.0 session)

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

- **Python suite: 488 tests, all green** (`bash scripts/run_tests.sh`),
  20.4 s wall, headless, stdlib only; the .rpm build test runs where
  rpmbuild exists (it builds on CI's runner; it skips here). The two
  toolchain tests (a real node build, the C gate through make+gcc) run
  where the toolchain exists and skip honestly where it does not.
- **The requirements audit: 170 numbered requirements, 0 missed**
  (`scripts/requirements_audit.py`, runs inside the suite and in CI).
  `docs/traceability.md` carries one honest row per requirement
  (17 tested, 112 implemented, 20 partial, 10 deferred, 11 pending).
- **The spec audit: 0 misses** (closed in 1.10.0 from 97). Every quoted
  element in the spec's screen sections - and in the sections that
  follow them, which the audit attributes to S26 - has a home in the
  app, and stays there.
- Architecture checks green (part of the suite): declared dependency
  edges, no cycles, only adapters speak HTTP, no shell anywhere, the
  engine imports without a display.
- GTK window behavior: the widget bindings are asserted in CI under
  Xvfb (`scripts/window_smoke.py`); the suite's screen strings are
  checked headless with the banned-word sweep. Recorded, not claimed.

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
| ENG-6 download manager | One model at a time through a .part file, Range resume, size agreement with the catalog, disk-space guard with a 1 GB margin, whole-file SHA-256 with delete-on-mismatch, pause/resume; tested against a local Range-capable server and a Range-ignoring one | `tests/test_downloads.py` |
| S17 models data layer | Shallow GGUF inspection, quant/size hints, unfinished-download and not-a-model flags, catalog pairing, honest fit labels from usable memory | `tests/test_models.py` |
| Widget bindings (home, S17, S4) | The window has a content area; sidebar clicks navigate. Home renders the four kinds of work; models rows through the real computer check; review in plain words with Start gated on code checks; honest placeholder elsewhere. Text builders are pure and checked headless; widgets are asserted under Xvfb with a banned-word sweep over every rendered string | `tests/test_views.py`; `scripts/window_smoke.py` in CI |
| Widget bindings (S7 build, S10 results) | Build rows and progress replayed from real build events via BuildState; needs-you questions listed; Pause/Stop follow the build state; results from build_report with the honest chip, criteria, not-checked and run instructions | `tests/test_views.py`; `scripts/window_smoke.py` in CI |

## What is NOT done (do not claim otherwise)

- **The app's main path is bound end to end and asserted in CI:**
  Home -> S2 (the request box) -> S3 (the quick questions, Make a
  blueprint gated on the flow being ready and on a model connection) ->
  S4 (the review) -> Start. Start now really starts: with a model
  connection it validates the project folder, scaffolds it, makes the
  app's own copy, writes the project record, and opens the build
  screen; without one it shows the no-model problem. From 1.9.0:
  every screen in the spec, S1 through S26, renders real content.
  (The 1.8.0 note wrongly claimed this already; S1 was still a
  placeholder then.)
- **Model catalog data** (spec 6.3): the loader, fit labels, pairing and
  the download manager are done; the catalog still ships no entries
  (build-test results on real hardware are required first, and the
  benchmark has not run).
- **The connect screen (S18) is bound**: the form with Test and Save,
  the saved rows, the provider notes under Details. From 1.12.0 the
  no-keyring message opens as its own dialog under a button, and the
  settings' Look-for-new-models button is wired to the tested scan -
  what was widget work is done.
- **The change-plans data layer (CHG-1..4, CHG-6) is built and tested**
  (candidates, the planner session over signatures only, the closure,
  the fix's failing check first, opening an existing project with the
  baseline and the work branch, bring-in with selection). S14 (the
  change card) is bound and asserted in CI, with Build gated on a clean
  plan; from 1.11.0 redo from here (6.23) is built and tested; from
  1.12.0 S26's Browse opens the platform's own folder chooser, and the
  build loop runs beyond the Python family: a node stack builds end to
  end against the real toolchain in the tests, the go/rust/c/cpp gate
  runs the stack's own build and checks, and every family scaffolds in
  its own language.
- **Packaging**: `packaging/` carries the layout, control files,
  AppArmor profile and AppStream data; make_deb.sh and make_rpm.sh
  build the native packages, the .deb build is tested in CI, and the
  install test extracts a built .deb and asserts the payload, the
  desktop entry's keys, the metainfo and the AppArmor profile. The
  .rpm build runs only where rpmbuild exists.
- **Sandbox confinement escape tests** need a 5.13+ kernel (ADR-0003);
  the CI `sandbox-confinement` job runs them on a modern kernel, and on
  this 5.10 sandbox only the fail-closed path is testable - recorded
  honestly, not hidden.
- **Estimator calibration** (ENG-9's factor-1.5 target) and the tier
  thresholds await the benchmark; the formulas exist, the numbers are
  defaults (spec 13).

## Exact next engineering actions

1. Run `scripts/benchmark.py` on the benchmark machine with a real
   engine and model, and ship the first catalog entries from the
   measured `build_tests` results it writes (the harness is done and
   tested; the hardware run is the remaining step). Estimator
   calibration (ENG-9's factor-1.5 target) reads its numbers.
2. Install a built .deb on a real desktop, launch the app from the
   menu, and record what a person actually sees (the smoke asserts the
   window under Xvfb; a human run is still unrecorded).

The first release shipped last session: tag `v1.12.0`, GitHub Release
with the built .deb and the source tarball attached. This session
closes that release's one gap: the release carries all three artifacts
(.deb, .rpm, source tarball) and CI builds and install-proves the .rpm
on every push (see the 1.12.1 record).

## Session record - 2026-12-03 (v1.15.0)

- The owner delegated the remaining acceptance steps; every partial and
  deferred row was resolved to its honest maximum: 144 implemented,
  17 tested, 7 decided, 2 partial (composition/RTL - owner gates,
  no IME daemon exists in this sandbox), 0 pending, 0 deferred.
- Three acceptance proofs ran and are recorded with their evidence:
  AC-02 (setup and a real generation inside an EMPTY network
  namespace), AC-31 (a full build captured zero non-loopback targets
  under a working logging proxy), AC-32 (apt rejected a tampered
  package - hash mismatch against the honest index).
- The packages now ship the pinned llama.cpp engine and pinned uv; the
  run button is real (sandboxed, internet off by default with the
  honest kernel note); sleep pauses and wake continues; hand edits are
  marked; blueprints amend mid-build; the models data layer and
  one-step deletion landed; help gained the data-map topic.
- The first real benchmark ran end to end: blueprint stage passed on
  the real model, the catalog gate refused the entry at checks_written
  (published, unedited), the measured speed (2.6 wps) now calibrates
  the estimator, and the machine profile is on record.
- Three latent bugs a real run exposed and the tests now cover: the
  benchmark's self-planning call, the speed probe's message shape, and
  the blueprint JSON round-trip dropping contracts.
- Suite 488 green headless (+40); audit 0 misses; version 1.15.0.

## Session record - 2026-12-02 (v1.14.0)

- The eight open questions are decided, at the owner's delegated
  request and subject to veto, in four ADRs (0004-0007): Apache-2.0
  free distribution with EU-aware CRA preparation; GitHub Releases only
  with keyless build-provenance signing (no key, so no rotation) and
  DST-7's platform list; three reference computers defining the
  benchmark tiers with results published always; the name stays and
  English ships first.
- What the decisions unlocked, shipped the same day: LICENSE (full
  Apache-2.0 text), NOTICE, SECURITY.md (disclosure policy + CRA
  posture), SUPPORT.md (2-year security-fix promise, platform list);
  scripts/make_sbom.py (deterministic CycloneDX 1.5, tested); the
  intended-use statement on the About screen (COM-3 draft, banned-word
  clean, tested); release.yml (tag -> CI builds .deb/.rpm/tarball/SBOM,
  uploads and attests - COM-8 partial, AC-32 partially unblocked).
- docs/benchmarks/ README describes the two-file format (results JSON
  + machine profile) awaiting the first real-GPU run.
- traceability regenerated: 7 decided, 24 partial, 1 pending
  (COM-6 waits on the Orca walkthrough); audit stays at 0 misses.
- Suite 448 green headless (+2), both audits clean; version 1.14.0.

## Session record - 2026-12-02 (v1.13.0)

- The requirements audit exists and is green: `scripts/requirements_audit.py`
  requires every numbered requirement in the PRD (ENG/SAF/CHG/COM/OQ/D)
  and the spec (REQ/BPR/BLD/RES/CODE/SYS/T/DST/BP/AC) - 170 IDs - to have
  a home outside the two source documents. It opened at 95 misses, one of
  which was the audit's own bug (the skip list matched `studio/build/` and
  hid honest homes - fixed to top-level-only skipping). 17 modules now
  carry their requirement IDs in the docstrings; `docs/traceability.md`
  carries one honest row per requirement, generated by
  `scripts/gen_traceability.py`.
- Three gaps closed with code, not words: the scaffold writes the README
  skeleton with the AI-assistance notice (COM-4, spec 6.10; the
  save-and-share screen already had the toggle), tested; the AC-08
  planted-secret isolation test in test_context.py; the uninstall note
  (DST-6) ships in both packages - deb postrm and rpm %postun, both
  asserted by tests.
- The two audits now run inside the suite and in CI, not beside it.
- README rewritten to current truth: the Status and the not-done list
  had stood still since v0.2.0.
- Suite 446 green headless (+3), both audits clean; version 1.13.0.

## Session record - 2026-12-02 (v1.12.1)

- The .rpm joins the release (PRD D4: native packages). The gap from
  the v1.12.0 note is closed without root, by reproducible means: the
  Debian rpmbuild binary and its libraries were extracted from .debs
  into a user prefix, and the one compiled-in string that points at
  /usr/lib/rpm (in librpmio) was byte-patched to a same-length path
  re-linked to the prefix, so rpmrc, macros and helper scripts load
  normally. scripts/make_rpm.sh then built the package unchanged.
- The artifact was proven before shipping: rpm -qpi/-qp metadata and
  the full Requires list read back correctly (python3 >= 3.10,
  python3-gobject, gtk4, libadwaita, gtksourceview5, vte291-gtk4,
  vulkan-loader, git, libsecret, plus the auto /bin/sh), rpm2cpio
  extraction matched build/payload file for file (54/54, entry point,
  desktop file, metainfo and AppArmor profile included), and the
  chroot install path is exercised by CI as root.
- New CI job `rpm-package`: builds the .rpm on every push and runs
  scripts/rpm_install_check.py - the extract check (payload matches
  build/payload file for file) runs anywhere; the real `rpm -i
  --root` install check runs as root and skips honestly when not
  root, like the Landlock tests. The byte-patch recipe (and the
  worked-out LD_PRELOAD that could not work, kept for the record)
  lives in the workspace scripts, so the build is reproducible
  outside CI on any Debian machine without root.
- One honest wart, kept visible: on Debian, rpm's AppStream metainfo
  provides-generator (a lua script) fails for lack of the rpm lua
  global; the build completes and the package is correct, the
  metainfo() provide is simply not generated. Fedora-style builders
  run that generator normally.
- Version 1.12.1 (packaging-only change; studio code untouched);
  CHANGELOG, metainfo releases and this file updated.

## Open questions (PRD OQ-1..8) - decided 2026-12-02 (v1.14.0)

Decided by the agent at the owner's request ("research and make the best
logical decisions for the product's main goal"); every decision is an
ADR the owner may veto. One ADR per cluster:

- **OQ-1 licence and distribution** - Apache-2.0, free of charge, no
  commercial activity (`LICENSE`, `NOTICE`). Patent grant, NOTICE
  convention, change-notice clause; ADR-0004.
- **OQ-5 EU distribution** - GitHub Releases are EU-reachable whether
  intended or not: acknowledge it and prepare as if the stricter CRA
  regime applied (SBOM per release, SECURITY.md disclosure policy) -
  ADR-0004. Counsel review stays tracked as COM-3.
- **OQ-6 signing keys and repositories** - GitHub Releases only at
  launch, no apt/rpm repositories; signing is keyless build provenance
  (release workflow + `gh attestation verify`), so there is no key to
  rotate - ADR-0005. COM-8 partial: repository-signed install paths and
  the AC-32 tamper test stay open.
- **OQ-8 platforms beyond DST-7** - the tested list is DST-7's list and
  nothing more (Ubuntu 22.04/24.04, Debian 12, Fedora 40+); everything
  else is best-effort and never claimed - ADR-0005.
- **OQ-4 reference computers** - Lite: 8 GB RAM / 6-8 GB graphics /
  4-core; Standard: 16 GB / 12 GB card; Plus: 32 GB / 24 GB card,
  matching the 2026 memory-per-parameter guidance - ADR-0006.
- **OQ-7 benchmark publishing** - published, always: raw results JSON
  plus the machine profile land in `docs/benchmarks/` - ADR-0006.
- **OQ-2 the product name** - "Local Agent Studio" stays - ADR-0007.
- **OQ-3 languages** - English at release; the wording layer is the
  single place to translate when the core is proven - ADR-0007.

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

## Session record - 2026-12-01 (v1.12.0)

- The build loop runs beyond the Python family (8.4, 6.18): a node-api
  blueprint is scaffolded in the stack's own language, its checks are
  written tester-first as a real `node:test` file, discovered by
  `node --test`, counted by the new node counting adapter (T-07: both
  the TAP '# pass N' shape and the spec reporter's 'ℹ pass N' shape),
  and the piece is accepted - the whole loop against the real node
  toolchain, skipped honestly where node is absent. The go/rust/c/cpp
  `own_build_and_checks` gate now runs the stack's own build and checks
  through the trusted runner (proved with make+gcc) instead of falling
  into the not-checked bucket.
- Scaffold templates for every family (6.10): node-api, website-static,
  go-tool, rust-tool, c-tool, cpp-tool - tool config and entry files
  per family, and contract stubs in the stack's own language that admit
  they are not implemented (throw/panic/todo!()/return -1), with a
  per-family extension map. Seven tests over the layouts; the python
  family keeps its stubs.
- The three widget remainders are closed: the no-keyring message (S18)
  opens as its own dialog from the No-password-manager button; the
  settings' Look-for-new-models button (S19) runs the tested scan and
  renders the result lines (or the honest none-found line) under the
  button, tolerant of a missing catalog; S26's Browse button builds the
  platform's own folder chooser (GtkFileChooserNative, select-folder)
  and the chosen path fills the folder entry. The smoke asserts all
  three against the real window under Xvfb.
- Suite 443 green headless (+17); audit stays 0.
- CI 5/5 green on the 1.12.0 commit (8e9277f), and the first release
  shipped: tag `v1.12.0` at that commit, GitHub Release
  `releases/tag/v1.12.0` carrying the built .deb (install-payload
  proven by the CI test) and the source tarball. No .rpm in the
  release: rpmbuild is not available where it was cut; the build is
  proven where rpmbuild exists and the next release can carry it.

## Session record - 2026-12-01 (v1.11.0)

- The dependency gate entered the build loop (6.20): the note's
  library asks are gated before any check runs. The gate is injectable
  (the app composes DependencyGate over the registry; the dependency
  rules forbid build importing depgate, so the default is a private
  fail-closed gate inside the engine). Allow is recorded as
  library.added, a refusal as library.blocked and reaches the next
  attempt as its failure output, and an ask or a likely misspelling
  stops the piece with a Needs you - five tests over the scripted
  engine cover every verdict.
- Rebuild from here (6.23): the driver marks the pieces from there
  onward Out of date, returns them to Waiting, and keeps their
  history; three tests cover the tail, a later piece, and the unknown
  id.
- The store actions: projects.py's rename_project moves the folder and
  follows the record through the store's rename_project, refusing a
  taken folder via the same folder rules Start uses; archive_project
  hides without deleting. MyStarters gives S16 its own starters with
  add, Rename, Duplicate and Remove in the config dir. look_for_models
  (S19) scans the models folder for files no catalog entry claims and
  adds nothing. Ten tests.
- The keyboard map is bound to the window: keys.gtk_accel translates
  the map's keys, the bound rows are application accelerators, Ctrl+?
  opens the Keyboard shortcuts window over the map's own rows, and the
  smoke asserts every bound accelerator equals the map's row. Two
  headless tests cover the translation and the row list.
- The install test: the .deb built by make_deb.sh is extracted to a
  root and asserted - the app with its version, the executable
  launcher, the desktop entry with all eleven keys, the metainfo, the
  AppArmor profile, and no tests shipped. The .rpm build is tested
  where rpmbuild exists (skipped here and in CI's runner images).
- Suite 426 green headless; audit stays 0; CI 5/5 green. Three CI
  lessons recorded on the way: GTK's accelerator parser wants keyval
  names (Return, comma, question, period - not Enter or punctuation),
  it reads '<Primary>' back as '<Control>' (compare normalized), and
  the .rpm spec needed a real %install (the payload tarball carries
  usr and etc) - the .rpm now builds and its test passes on CI's
  runner, where rpmbuild exists.

## Session record - 2026-12-01 (v1.10.0 - the audit closes)

- The audit's 97 misses were measured, grouped by home, and closed
  group by group, each with tests: the keyboard map (10.1) as data
  plus the map's spoken lines (10.2); the S9 catalogue's missing rows
  (command refused, secret found, address in use, keyring missing,
  blueprint unreadable, the five download errors); the S26 findings
  card's lines wired from the adopt report (open_existing now records
  whether the folder carries version history); the row menus with the
  delete confirm; the models screen's sort chips and licence word;
  the settings actions; the run screen's browser line; the change
  card's estimate line; the privacy screen's library activity words;
  the provider notes under Details (where spec 3.2's word rules put
  them); the build screen's activity lines as a pure builder over
  replayed facts; and the data names (storage table inventory,
  backups/, the assumption's origin and affects).
- The root cause of roughly half the misses: messages built as
  f-strings shatter into fragments under the audit's AST read, so the
  spec's sentence never appears as one literal. The fix is whole
  templates formatted with str.format - BP-05 and BP-07 now read the
  spec's sentences exactly.
- packaging_data.py carries the desktop entry's keys and the install
  paths, drift-checked against the real file - which caught a real
  bug: the first three keys used colons instead of equals.
- One spec-fidelity change with its test updates: 'Who will use it?'
  is a choice (Just me, My team, Customers) per the spec's example, so
  ready_to_plan waits for it like the other choices.
- Suite 399 green headless; audit 97 -> 0; CI on the push to verify.

## Session record - 2026-11-30 (v1.9.0)

- The audit: scripts/spec_audit.py sweeps every quoted element in the
  spec's screen sections against the UI layer. It found one screen
  unbound - S1, the first-run guide - proving the 1.8.0 "all 26"
  claim wrong by one. S1 fell this session: six steps over the real
  ComputerSummary (memory, graphics, space, tools, protection), the
  honest verdict, the setup choices, and the can/can't summary.
- The calibration mechanism (spec 6.24): Calibration carries the
  estimator's coefficients; calibrate_from_benchmark claims only what
  a benchmark actually measures (the writing speed, the per-piece
  check time from the checks-written stage) and records the rest as
  defaults. The benchmark CLI writes calibration.json beside its
  results. Nine fixture tests cover the derivation, the round trip,
  and the unchanged default behaviour.
- Tier-1 gap bindings from the audit: the review's size note, the
  may-add-libraries permission and the builders-can't-touch-checks
  note; the build screen's activity lines from the replayed attempts,
  the pause-after line, the stopped state and the last restore point;
  the piece's packet preview; the results screen's AI-mistakes note;
  the run screen's window and allow-internet notes; the change plan's
  piece-and-check summary and paste hint; the history go-back
  confirm; the models remove note; the connect key notes; the
  first-run download states.
- Suite: 360 tests green headless; audit misses down from 125 to 97.
  What remains is documented backlog, not hidden work: store actions
  (rename, duplicate, export a starter or project), driver-emitted
  needs-you messages for libraries and failed pieces, the settings
  look-for-models action, the keyboard map, and the spec's appendix
  prose (error catalogue wording). And the hardware benchmark run,
  which needs a real model and GPU.

## Session record - 2026-11-30 (v1.8.0)

- The contract screen (S6) fell, and with it the window layer is
  complete: all 26 screens in the spec render real content. The
  blueprint's Contract model already carried everything - name, plain
  words, signature, errors, examples, and stub_text() for the read-only
  stub - so S6 reads it back: the promise in plain words, what comes
  in and out, what can go wrong, an example, the part that offers it,
  the pieces that use it, and the code stub. The review screen now
  lists the contracts as buttons that open S6; editing goes through
  the change path (ask for a change and the planner rewrites the stub),
  which the screen says in plain words. The review model carries the
  contract rows (BlueprintReview.contracts).
- Suite: 351 tests green headless; version 1.8.0. Remaining for the
  project: the hardware benchmark run and the estimator calibration
  that hangs off it - they need a real model and GPU.

## Session record - 2026-11-30 (v1.7.0)

- Start (S4) fell. With a model connection it validates the project
  folder against the spec's refusals (home, system, another project,
  an existing project), scaffolds the blueprint, makes the app's own
  copy of the project, writes the building record into the store, and
  opens the build screen showing the session. Without a model it shows
  the no-model problem on S9 instead of pretending. The build itself
  runs through the caller's runner seam - the real app decides how the
  build is threaded; the CI smoke drives a real BuildDriver through it
  and sees 1 of 2 pieces accepted, the store record building, and the
  scaffolded folder on disk.
- The window layer is complete: every screen in the spec renders real
  content except S6 (the contract), which stays honest. What remains
  for the project is the hardware benchmark run (a real model and GPU,
  which this sandbox doesn't have) and the estimator calibration that
  hangs off it.
- Suite: 348 tests green headless; version 1.7.0.

## Session record - 2026-11-30 (v1.6.0)

- The four dialogs fell. Welcome back (S22) lists the interrupted
  projects from the store and is honest that continuing a build needs
  the build connection; Look at it first opens that project's history
  and Not now goes Home. Save and share (S23) really writes: the CI
  smoke saves a zip archive and a report through the caller's writer.
  Report a problem (S24) shows what the redacted file holds - version,
  the computer's memory in plain numbers, the protection level, recent
  problem codes from the store's events, never the requests or files -
  and the smoke writes the file and finds PIECE-FAILING in it, with
  the helpers' work only when the switch is turned on. About (S25)
  shows the version, the AI-assistance note and the licences that
  really ship. The writing rules caught 'agent' in the app's own
  proper name; the name stays, the sweep skips it as data.
- The display smoke's unbound-screen probe is now generic: every spec
  screen must render something honest on a fresh window, with at least
  one placeholder - the probe can no longer be broken by binding the
  screen it happened to point at.
- Suite: 348 tests green headless; version 1.6.0. Remaining: S6, and
  Start (S4) creating the build session.

## Session record - 2026-11-30 (v1.5.0)

- Help (S21) and the code view (S11) fell. studio/help.py carries the
  sixteen SYS-3 topics in plain words, the search that finds a topic
  when every word of the query appears in its title or body, and the
  code-to-topic map for the ? button (MODEL-TOO-BIG lands on AI models
  and your computer). S21 shows the topic list, the search, and one
  topic's body with the codes it explains. S11 reads the piece files
  back from the project folder: the file list with a you-changed
  badge, the file with line numbers, and About this file - its part,
  piece, checks and contracts. A missing folder or file says so
  honestly; the CI smoke reads a real file and then a missing one.
- CI note: the display smoke's unbound-screen probe asserted S16,
  which v1.4.0 had just bound; the probe moved to S22 and goes
  generic when every screen is bound.
- Suite: 340 tests green headless; version 1.5.0. Remaining: S22, S23,
  S24, S25, and Start (S4) creating the build session.

## Session record - 2026-11-30 (v1.4.0)

- Starters (S16) and the problem screen (S9) fell, with two new data
  modules. studio/starters.py carries the ten ready-made starters of
  BPR-13 - title, one line, the short form's questions ending with
  'Anything it must never do?', the typical parts - and a starter's
  Use action opens the request screen pre-filled with the right job.
  studio/problems.py turns the message catalogue's system situations
  into three-part messages with codes (ENGINE-STOPPED, PIECE-TOO-BIG,
  TOOL-MISSING and friends). S9 shows the three parts, the code under
  Details, and the four actions; Try again and Stop building are
  seams, Choose another AI model and Open settings really route. The
  architecture test made the problems -> words edge declared; the
  writing rules caught 'server' in the app-unreachable message.
- Suite: 329 tests green headless; version 1.4.0. Remaining: S11, S21,
  S22, S23, S24, S25, and Start (S4) creating the build session.

## Session record - 2026-11-30 (v1.3.0)

- Settings (S19), privacy activity (S20) and open a project folder
  (S26) fell. Settings shows the real folders, the engine page that
  points at the models screen, the privacy page with Delete all my
  data honestly disabled, and two preferences that persist through the
  store (the CI smoke flips one and reads it back). Privacy activity
  lists the connections on this computer with the never-sends line;
  Clear this list is disabled with an honest note, because the app
  keeps no connection history to clear. Open a project folder adopts a
  real folder through change.open_existing and renders the report in
  plain words - language, the project's checks, its own copy of the
  project, how to run it - and every failure is shown, never hidden.
  The writing rules caught 'branch' twice; the wording now says 'its
  own copy of the project'.
- Suite: 317 tests green headless; version 1.3.0. Remaining: S9, S11,
  S16 starters data, S21-S25, and Start (S4) creating the build
  session.

## Session record - 2026-11-30 (v1.2.0)

- The build-path detail screens fell. S5 renders one piece - purpose,
  files, checks, depends-on, implements, uses - with the status word
  from the build state. S8 lists the questions waiting for an answer;
  the Answer action goes through a caller-set seam, without which the
  button is honestly disabled and the screen says so; with it, the
  answer lands in the event log (the CI smoke answers through a real
  BuildDriver and the question disappears). S12 shows the run
  instructions with the chip and an honest note about the runner seam.
  The writing rules caught the word 'sandbox' in a new label; the
  wording now says 'their own place on this computer'.
- Suite: 310 tests green headless; version 1.2.0. S11 (code) is the
  remaining build-path screen - it wants the piece files read back
  from the project folder (codemap) and gets its own session.

## Session record - 2026-11-30 (v1.1.0)

- The projects screen (S15) and the history screen (S13) fell. The
  store's projects render with status words, the filters (All / Needs
  attention / Built), a search field in the texts layer, an honest
  empty state, and a folder-size footer; the history screen renders the
  project's events in plain words through a kind-word table with an
  honest fallback for unknown kinds. The CI display smoke drives a real
  store: two projects, the Built filter clicked, two events read back.
  `projects.folder_size` is the one new data-layer helper.
- Two CI-caught fixes this session: the review screen had no window
  route (S4 fell to the placeholder after the request path), and the
  'unbound screen' smoke check pointed at projects, which v1.1.0 bound
  - it now points at S16, still honest widget work. The display smoke
  earned its keep twice more.
- Suite: 301 tests green headless; version 1.1.0.

## Session record - 2026-11-30 (v1.0.0)

- The request path fell: choosing a kind of work on Home opens S2, the
  request box starts the flow, S3 renders the quick questions with Save
  the answers and Make a blueprint gated on `ready_to_plan()` and on a
  model connection (without one, the screen says so honestly), and a
  clean plan lands on the review screen. The CI display smoke walks the
  whole loop with the scripted engine: Home -> S2 -> S3 -> S4 with
  pieces on the review. The window carries an `engine_provider` seam
  for the real model connection.
- Suite: 293 tests green headless; version 1.0.0.

## Session record - 2026-11-30 (v0.9.0)

- The change card (S14) fell: the plan renders in plain words (kind,
  request, the summary card, before/after pieces, checks affected) with
  Build gated on a clean plan, and a plan with problems shows them and
  disables the button. The display smoke builds the plan through the
  real change layer with the scripted engine and asserts both paths.
- Two CI-caught fixes this session: the connect save used dicts against
  Connection objects (store.add() is the layer's own upsert), and the
  summary line's plural grammar. The required display smoke earned its
  keep twice more.
- Suite: 289 tests green headless; version 0.9.0.

## Session record - 2026-11-30 (v0.8.0)

- The change layer is built: `studio/change.py` (CHG-1..3) ranks the
  code map and contract ledger against the request, plans the change in
  a fresh session over the candidates' signatures only, validates the
  plan (a fix names its failing check; an improvement names its
  measured goal; unreadable replies are problems, not crashes), and
  works out the closure - dependents rebuild, covered checks rerun.
  CHG-4 reads an existing project: manifest detection, the project's
  own checks as the baseline in the sandbox, the code map, and a work
  branch that leaves the person's branch untouched. CHG-6 brings in
  selected files only. 14 new tests, git round-trips included.
- Suite: 286 tests green headless; version 0.8.0.

## Session record - 2026-11-30 (v0.7.0)

- The benchmark harness is done: `studio/benchmark.py` runs the four
  build-test stages (blueprint / checks_written / pieces_built /
  edit_format) and measures words-per-second from timed generations -
  the median of rounds, 0.0 when nothing was measured. A failed or
  unreadable reply records a failed stage, never a crashed harness. The
  `build_tests` block it writes is exactly what `catalog.tested()`
  validates, JSON-serialisable for the benchmark machine.
  `scripts/benchmark.py` is the entry point. 5 new tests with the
  scripted engine - real numbers come from real hardware, by design.
- The packaging pipeline is done: a shared payload assembler, real
  `make_deb.sh` (dpkg-deb build, tested with content inspection in the
  suite) and `make_rpm.sh`, one version everywhere enforced by tests,
  and the PRD D4 no-container rule enforced by tests. 8 new tests.
- Suite: 272 tests green headless; version 0.7.0.

## Session record - 2026-11-30 (v0.6.0)

- The connect screen (S18) fell. The window wires Test to the real
  connections layer (loopback-only, key by environment-variable name)
  and Save to the 0600 connections file; Save is enabled only after a
  verified test, and a refused address shows the honest refusal through
  the message formula. The CI display smoke runs a real click-through
  against a loopback server: verified connect, saved row, honest
  refusal. KNOWN_APPS product names are excluded from the writing-rules
  sweep as data, with the reason recorded. Suite: 259 tests green
  headless; version 0.6.0.

## Session record - 2026-11-30 (v0.5.0)

- The build screen (S7) and the results screen (S10) fell. Build rows
  and progress come from BuildState replayed from real driver events;
  the results screen renders build_report's honest chip, criteria,
  not-checked list and run instructions. 5 new headless tests; the CI
  display smoke asserts both screens through a real BuildDriver and
  build_report and sweeps every rendered string through the writing
  rules. Suite: 255 tests green headless; version 0.5.0.

## Session record - 2026-11-30 (v0.4.0)

- Bound the first three screens to real widgets: home, models (S17) and
  the review (S4). The text builders are pure functions in
  `studio/ui/views.py`, checked headless (12 new tests, banned-word scan
  included); the window builds its content from the same data and the
  sidebar navigates. The CI display smoke now asserts content - home
  buttons, a fixture catalog row with honest labels, the review screen
  built through the real request flow with the scripted engine - and
  `continue-on-error` is gone: a broken screen is a red build.
- Honest labelling sharpened: with no measured speed the models screen
  says "Fits; speed not measured here yet" instead of implying a verdict
  it cannot make. No speed is invented (spec 6.2).
- Suite: 250 tests green headless; version 0.4.0.

## Session record - 2026-11-30 (v0.3.0)

- Built the download manager (ENG-6) with the HTTP streaming placed in
  the adapters layer, and the models screen's data layer (S17); the
  suite grew from 219 to 237 tests, all green headless.
- The architecture checker had a real blind spot: relative imports from
  top-level modules resolved to the importing module itself, so
  `engine_local`, `connections` and `downloads` were silently
  unenforced. The resolver now drops one package part per level step
  for modules and keeps the package for `__init__.py`; the whole graph
  was re-validated against the table in this file.
- A display bring-up job landed in CI: the real GTK window is built
  under Xvfb and all four navigation screens open with matching sidebar
  labels - green on its second run. Its first run caught a real bug:
  `open_screen()` only resolved spec ids ('S2'), not the navigation ids
  the sidebar passes ('home'), which would have crashed the widget
  wiring at runtime. Headless machines get an honest SKIP (exit 77).
  `continue-on-error` stays until the smoke grows into real assertions
  on bound widgets.
- Last updated: 2026-11-30 (v1.9.0 session). All 26 screens in the spec render real content (1.8.0 claimed this but S1 was still a placeholder - corrected and finished here). The calibration mechanism is real and fixture-tested; what remains is running it on hardware: the benchmark run needs a real model and GPU, which this sandbox doesn't have.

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
