# Changelog

All notable changes to this project are recorded here. The format follows
Keep a Changelog; versions are semver.

## [1.15.1] - 2026-12-03

### Fixed

- The window shows: launching goes through the application's activate
  signal now - the window is attached to the application at
  construction, and the activate handler opens the home screen and
  presents it. Before, the window was presented before the main loop
  started and never appeared; launching printed only GLib's "does not
  implement g_application_activate" warning. The window smoke walks
  the real launch path under Xvfb now, so this cannot come back
  quietly.
- The application id is io.github.kimpearce888.local-agent-studio (was
  io.github.kimpearce888.LocalAgentStudio), matching the .desktop file
  and the AppStream metadata.
- README: the run-from-source instructions start from a machine
  without pip - the desktop libraries come from apt first, the venv
  carries --system-site-packages so the system's PyGObject is used
  instead of compiled, and the local-agent-studio command appears
  after pip install.

## [1.15.0] - 2026-12-03

### Added

- The bundled engine (ENG-3, D5): the pinned llama.cpp CPU build
  (b12774, sha256-pinned) ships in both native packages, installed at
  package-build time; the Vulkan backend is documented not built here.
- Bundled uv (D10): pinned 0.13.12 in the payload; the sandbox PATH
  carries it; the computer check counts it as found.
- Running a project (CODE-4, AC-28): run_project launches the stack
  runbook sandboxed with the internet off by default - enforced on
  Landlock kernels, honestly reported on older ones.
- Sleep watcher (BLD-21, AC-34): logind PrepareForSleep pauses the
  build; waking continues it from the log.
- Hand-edit detection (BLD-23, AC-24): edits made outside the app mark
  the piece "Changed by you"; the builder's own writes never read as
  hand edits.
- Build-time amendments (BPR-12, BLD-13): amend_blueprint validates and
  records a restore point; the stuck question names the amend path.
- Repeated-edit watchdog (BLD-14) and the time-limit extend offer
  (BLD-20).
- Blueprint editing (BPR-10) and version restore (BPR-14): the review
  data layer plus restore_snapshot.
- The models screen data layer (ENG-12): removal, moving the folder,
  last use, free space.
- One-step deletion and the help data map (COM-7); the accessibility
  statement (COM-6); the licence scan and report (COM-5).
- Three acceptance proofs, recorded under docs/reviews/2026-12/:
  offline setup (AC-02, empty network namespace), zero unexpected
  network contact during a full build (AC-31), and apt rejecting a
  tampered package (AC-32).
- The first real benchmark run (ENG-8/ENG-9): llama.cpp b12774 with
  Qwen2.5-Coder-1.5B (Apache-2.0, hash-verified) on the floor probe;
  the blueprint stage passed, the catalog gate refused the entry at
  checks_written, and the results plus machine profile are published.
- The shipped estimator calibration from the measured run
  (studio/data/calibration.json, source named).

### Fixed

- benchmark.py's self-planning path and speed probe (two latent bugs no
  test reached until a real run); the harness now runs inside the
  entry's declared working space.
- The blueprint JSON round-trip dropped contracts - the resume path
  read them back empty; fixed with a round-trip test.
- graphics_report crashed on the engine's textual memory report.

### Changed

- docs/traceability.md regenerated: 144 implemented, 17 tested,
  7 decided, 2 partial (composition and RTL need a real desktop - owner
  gates), 0 pending, 0 deferred; the audit stays at 0 misses. The
  delegated-acceptance substitutions are recorded in
  docs/reviews/2026-12.md.

## [1.14.0] - 2026-12-02

### Added

- The eight open questions (PRD OQ-1..8) are decided, one ADR per
  cluster, at the owner's delegated request and subject to veto:
  - ADR-0004: Apache-2.0, free distribution, EU-reachable (OQ-1, OQ-5)
  - ADR-0005: GitHub Releases only, keyless build-provenance signing,
    DST-7's platform list (OQ-6, OQ-8)
  - ADR-0006: three reference computers, benchmarks published always
    (OQ-4, OQ-7)
  - ADR-0007: the name stays, English ships first (OQ-2, OQ-3)
- Governance files: `LICENSE` (Apache-2.0), `NOTICE`, `SECURITY.md`
  (disclosure policy + CRA posture), `SUPPORT.md` (2-year security-fix
  promise, platform list).
- The SBOM per release (COM-1): `scripts/make_sbom.py` writes a
  deterministic CycloneDX 1.5 inventory of the app and every system
  package the native formats declare; tested.
- The intended-use statement (COM-3 draft) on the About screen: no
  models shipped, output is a draft to review - worded inside the
  banned-word rules; tested.
- `release.yml`: pushing a tag builds the .deb, the .rpm, the tarball
  and the SBOM in CI, uploads them to the release and attests the
  provenance keylessly (COM-8 partial; no key exists to rotate).

### Changed

- `docs/traceability.md` regenerated: 7 decided, 24 partial, 1 pending;
  the requirements audit stays at 0 misses.

## [1.13.0] - 2026-12-02

### Added

- The requirements audit (`scripts/requirements_audit.py`): every
  numbered requirement in the PRD (ENG/SAF/CHG/COM/OQ/D) and the spec
  (REQ/BPR/BLD/RES/CODE/SYS/T/DST/BP/AC) - 170 IDs - must have a home
  outside the two source documents, or the build is red. It runs inside
  the suite and in CI, next to the spec audit.
- `docs/traceability.md`: one honest row per requirement (17 tested,
  112 implemented, 20 partial, 10 deferred, 11 pending), generated by
  `scripts/gen_traceability.py`. `pending` rows name their owner;
  `deferred` and `partial` rows name the reason.
- The scaffold writes the README skeleton with the AI-assistance notice
  (COM-4, spec 6.10) - on by default, removable by the person; tested.
- The uninstall note (DST-6) ships in both native packages: a .deb
  postrm and an .rpm %postun that say what stays and where; tested.
- The AC-08 planted-secret isolation test: a secret in piece 1's packet
  never reaches piece 2's packet.
- 17 modules carry their requirement IDs in the docstrings; BUILD_STATUS
  gains the "Open questions (OQ-1..8)" section.

### Fixed

- The audit's own skip list matched `studio/build/` and hid honest
  homes - skipping is now top-level-only.
- README's Status and not-done sections had stood still since v0.2.0;
  rewritten to current truth.

## [1.12.1] - 2026-12-02

### Added

- The .rpm ships on the GitHub Release next to the .deb (PRD D4:
  native packages). One payload tree, two native packages: both build
  from scripts/assemble_payload.py output, the .rpm through
  scripts/make_rpm.sh from the spec in packaging/rpm/.
- A CI job (`rpm-package`) builds the .rpm on every push and proves
  the artifact twice (scripts/rpm_install_check.py): the extracted
  payload must match build/payload file for file, and - CI runners
  are root - a real `rpm -i --root` install must land every file
  where %files says. The extract check runs anywhere; the chroot
  install honestly skips when not root, like the Landlock tests do.
- The no-root rpm-build recipe is recorded in BUILD_STATUS (a
  byte-patched librpmio re-points the compiled-in /usr/lib/rpm config
  dir at a user prefix), so the artifact is reproducible outside CI
  on any Debian machine without root.

## [1.12.0] - 2026-12-01

### Added

- The build loop runs beyond the Python family (8.4): a node stack
  builds end to end against the real node toolchain in the tests -
  scaffold in the stack's own language, tester-first checks discovered
  by `node --test`, counted by the new node counting adapter (T-07,
  TAP and spec-reporter output shapes) - and the go/rust/c/cpp stacks'
  `own_build_and_checks` gate runs the stack's own build and checks
  for real instead of reporting not-checked (6.18).
- Scaffold templates for every family (6.10): node-api (package.json,
  index.js), website-static (index.html + main.js), go-tool (go.mod +
  main.go), rust-tool (Cargo.toml + src/main.rs), c-tool and cpp-tool
  (Makefile + src/main.c(pp)); contract stubs in the stack's own
  language that admit they are not implemented - never Python files
  on a Go project.
- The connect screen's no-keyring message (S18) as its own dialog,
  opened by the No-password-manager button under the form.
- The settings' Look-for-new-models button (S19) wired to the tested
  scan; the result lines show each unclaimed file with its size, or
  the honest none-found line.
- S26's Browse button opens the platform's own folder chooser
  (GtkFileChooserNative, select-folder); the chosen path fills the
  folder entry.

### Changed

- The stack runbook test now asserts each stack's check counter is a
  registered counting adapter, so a runbook cannot point at a counter
  the trusted runner cannot read.

## [1.11.0] - 2026-12-01

### Added

- The dependency gate in the build loop (6.20, SAF-4): a builder's
  library asks in the note go through the gate - allow is recorded and
  the build goes on, a refusal reaches the next attempt as its failure
  output, and a question or a likely misspelling stops the piece with
  a Needs you (S8, Library). The default gate is fail-closed offline;
  the app composes a real gate over the registry and passes it in.
- Rebuild from here (6.23, BLD-19): the pieces from there onward are
  marked Out of date and return to Waiting; their attempts and restore
  points stay in history, and the scheduler restarts at that piece.
- The store actions: Rename moves the folder and follows the record,
  refusing a taken folder (S15); Archive takes the project out of the
  lists without deleting anything; My starters (S16) with add, Rename,
  Duplicate and Remove in the config dir.
- Look for new models (S19): the scan returns the model files no
  catalog entry claims, with sizes; nothing is added by a scan.
- The keyboard map bound to the window (10.1): the bound rows are
  application accelerators, Ctrl+? opens the Keyboard shortcuts window
  over the map's own data, and the unbound rows stay listed - nothing
  depends on a shortcut alone.
- The install test: the built .deb extracted to a root carries the app
  with its version, the executable launcher, the desktop entry with
  all its keys, the metainfo and the AppArmor profile - and ships no
  tests. The .rpm build is tested where rpmbuild exists.

### Measured

- 425 tests green headless (the .rpm test skips where rpmbuild is
  absent); the spec audit stays at 0.

## [1.10.0] - 2026-12-01

### Added

- The keyboard map (spec 10.1) as data: every shortcut row, the
  Keyboard shortcuts window's texts, the map's spoken summary and
  piece lines, the Link to... picker command and the lists view
  command (10.2).
- The S9 catalogue's missing rows: command refused, secret found,
  address in use, keyring missing, blueprint unreadable, and the
  download errors (space before and during, stalled, failed check,
  no internet, unlisted import).
- The S26 findings card's lines: files, checks found, how to run, and
  the version-history found/none pair with Create and Skip, wired from
  the adopt report's own facts.
- The row menus (S15 rename/archive/use-this-request-again with the
  delete confirm; S16 rename/duplicate), the models screen's Fast/Slow
  chips and licence word, the settings' Show advanced settings and
  Look for new models, the run screen's browser line, the change
  card's estimate line, and the privacy screen's library activity
  words.
- The provider setup notes (S18) under Details, where spec 3.2's word
  rules place them.
- The build screen's activity lines as a pure builder over replayed
  facts: time left, assembly, paused, sleep, battery and disk notes.
- The data names the spec fixes: the storage table inventory (7.5),
  backups/, the assumption's origin and affects (7.6), and
  packaging_data.py carrying the desktop keys and install paths,
  drift-checked against the real .desktop file.

### Fixed

- BP-05 and BP-07 now carry the spec's sentences as whole templates;
  several messages were f-strings whose fragments hid the spec's
  words from the audit - templates are whole literals formatted with
  str.format.
- The desktop entry's first three keys used colons; the drift check
  caught it and they are proper `Key=Value` lines now.
- "Who will use it?" is a choice (Just me, My team, Customers) per the
  spec's example, so planning waits for it like the other choices.

### Measured

- The spec audit closes: 97 misses -> 0. 399 tests green headless.

## [1.9.0] - 2026-11-30

### Added

- The first-run guide (S1): six steps over the computer's real check -
  memory, graphics, free space, tools, protection - with the honest
  verdict, the setup choices, and the can/can't summary. The last
  screen in the spec is now bound: all 26 render real content.
- The estimator calibration (spec 6.24): benchmark results derive the
  coefficients they actually measure (writing speed, per-piece check
  time); everything else stays a labelled default. The benchmark CLI
  writes calibration.json beside its results.
- The spec audit script: every quoted element in the spec's screen
  sections is checked against the UI layer; the Tier-1 gaps it found
  are bound this release (the review's size note and permissions, the
  build's activity and pause lines and restore note, the piece's
  packet preview, the results and run notes, the change summary, the
  history and models and connect notes, the first-run download
  states).

### Fixed

- The 1.8.0 release note said all 26 screens were real; S1 was still
  a placeholder then. This release corrects the record and finishes
  the work.

## [1.8.0] - 2026-11-30

### Added

- The contract screen (S6): one promise between the parts in full -
  plain words, inputs and outputs, what can go wrong, an example, the
  part that offers it, the pieces that use it, and the read-only code
  stub - reached from the review screen's contract buttons. With this,
  every screen in the spec renders real content.

## [1.7.0] - 2026-11-30

### Added

- Start (S4) creates the build session: the folder validated against
  the spec's refusals, the blueprint scaffolded, the app's own copy
  made, the project record written, and the build screen shown - or
  the no-model problem, honestly, when nothing is connected. The build
  runs through the caller's runner seam.

## [1.6.0] - 2026-11-30

### Added

- Welcome back (S22): the interrupted projects, honest about the
  build connection. Save and share (S23): the choices and a Save that
  really writes through the caller's writer. Report a problem (S24):
  the redacted file's contents shown and written on this computer
  only. About (S25): version, note, real licences. The display smoke
  now sweeps every spec screen for honest rendering.

## [1.5.0] - 2026-11-30

### Added

- The help screen (S21) over studio/help.py: sixteen topics in plain
  words, a real search, and the message-code to topic map. The code
  screen (S11): the project's files from the blueprint with a
  you-changed badge, one file with line numbers read back from the
  project folder, and About this file.

## [1.4.0] - 2026-11-30

### Added

- The starters screen (S16) over studio/starters.py: the ten
  ready-made starters, Use this starter opening the request screen
  pre-filled, My starters with an honest empty state. The problem
  screen (S9) over studio/problems.py: the message catalogue's system
  problems as three-part messages, the code under Details, and the
  four actions - two real routes, two honest seams.

## [1.3.0] - 2026-11-30

### Added

- The settings screen (S19): the real folders, the engine page, the
  privacy page, and two preferences that persist through the store.
  The privacy activity screen (S20): the connections on this computer,
  the never-sends line, and an honest disabled Clear. Open a project
  folder (S26): adopt a real folder through the existing-project
  layer, the report in plain words, every failure shown.

## [1.2.0] - 2026-11-30

### Added

- The piece detail screen (S5): one piece with its purpose, files,
  checks, dependencies and contract links, with the status word from
  the build state. The needs-you screen (S8): the questions waiting for
  an answer, with the Answer action recorded into the build's event log
  through a caller-set seam - without the seam the screen says so and
  disables the action. The run screen (S12): the run instructions with
  the result chip and an honest note about the runner seam.

## [1.1.0] - 2026-11-30

### Fixed

- The review screen had a view but no window route: Make a blueprint
  landed on the honest placeholder after the request path (caught by
  the required display smoke under Xvfb). S4 now renders the flow's
  review.

### Added

- The projects screen (S15): the store's projects with status words,
  the spec's three filters (search is in the texts layer), an honest
  empty state, and a footer with the folders' size. The history screen
  (S13): the project's events in plain words, with the event kind as
  the honest fallback. The CI display smoke drives both through a real
  store, filter click included.

## [1.0.0] - 2026-11-30

### Added

- The request path, end to end: a kind of work chosen on Home opens the
  request screen (S2); the request box starts the flow; the quick
  questions screen (S3) renders the questions for that job with Save
  the answers and Make a blueprint, gated on the flow being ready and
  on a model connection - without a connection the screen says so
  honestly; a clean plan lands on the bound review screen (S4). The CI
  display smoke walks the whole loop with the scripted engine.

## [0.9.0] - 2026-11-30

### Added

- The change screen (S14) is bound: the plan card renders in plain
  words with Build enabled only when the plan passes its checks; a plan
  with problems lists them and disables Build. The CI display smoke
  builds the plan through the real change layer with the scripted
  engine and asserts both the clean and the broken paths.

### Fixed

- The connect screen's Save used dicts against Connection objects;
  `ConnectionStore.add()` is now the path (caught by the required
  display smoke under Xvfb).
- The change card's plural grammar ("1 pieces").

## [0.8.0] - 2026-11-30

### Added

- The change layer (`studio/change.py`): ranked candidates from the code
  map and the contract ledger, a fresh planner session that sees only
  the candidates' signatures, plan validation in the project's words, the
  closure (dependents rebuild, covered checks rerun), the fix's failing
  check written first, opening an existing project (manifest detection,
  baseline checks in the sandbox, a work branch that never touches the
  person's branch), and bring-in with per-file selection.

## [0.7.0] - 2026-11-30

### Added

- The benchmark harness (`studio/benchmark.py`, ENG-9 support): the four
  build-test stages the catalog gate demands plus a measured speed
  (median of timed rounds; 0.0 when nothing was measured). Unreadable or
  failed replies become failed stages, honestly recorded.
  `scripts/benchmark.py` runs it on the benchmark machine against a
  loopback engine and writes the results JSON.
- The packaging pipeline: `scripts/assemble_payload.py` (one payload for
  both formats), `scripts/make_deb.sh` and `scripts/make_rpm.sh`, and
  tests that enforce one version across pyproject / control / spec /
  AppStream / the python package, build a real .deb and inspect it, and
  forbid Flatpak/Snap/AppImage/Docker artifacts (PRD D4).

## [0.6.0] - 2026-11-30

### Added

- The connect screen (S18) is bound: Name / Address / key-variable
  entries, Test wired to the real connections layer (loopback-only,
  keys by name, never values), Save enabled only after a verified test,
  and the saved connections listed. A refused address renders the
  honest refusal through the message formula; an unexpected failure
  never crashes the window.
- The CI display smoke click-throughs the whole flow against a real
  loopback server: verified connect, saved row, honest refusal.

## [0.5.0] - 2026-11-30

### Added

- The build screen (S7) and the results screen (S10) are bound: piece
  rows and the progress line come from `BuildState` replayed from real
  build events (the single source of truth); unanswered questions are
  listed under "The build needs you"; Pause/Stop follow the build state
  (a needs-you question pauses but the build stays alive). The results
  screen shows the honest chip, the criteria, what was not checked, and
  how to run it - all from `results.build_report`.
- The window holds a build session (`build_bp`/`build_state`/
  `build_report`); S7 and S10 render real content when one is set and
  fall back to the placeholder otherwise.

## [0.4.0] - 2026-11-30

### Added

- Real widget bindings (`studio/ui/views.py`, `studio/ui/app.py`): the
  window now has a content area and the sidebar navigates. The home
  screen renders the four kinds of work; the models screen (S17) renders
  catalog rows through the real computer check; the review screen (S4)
  renders the plan in plain words with Start enabled only when the code
  checks are clean; every other screen shows an honest placeholder. The
  text builders are pure functions checked headless (12 new tests); the
  widgets are asserted in CI under Xvfb, including a banned-word sweep
  over every rendered string.
- The display smoke is no longer `continue-on-error`: it now asserts
  content, so a broken screen is a red build.
- Honest fit labels without a measurement: with no measured speed, the
  memory verdict stands alone ("Fits; speed not measured here yet" /
  "Too big for this computer") - no speed is ever invented (spec 6.2).

### Fixed

- A wrong relative import in `views.py` (`studio.ui.words` instead of
  `studio.words`) caught by the headless tests before any push.

## [0.3.0] - 2026-11-30

### Added

- The download manager (`studio/downloads.py`, ENG-6) with the HTTP
  streaming in the adapters layer: one model at a time through a .part
  file, Range resume after a pause or a dropped connection, the source's
  size must agree with the catalog, a disk-space check with a one-GB
  margin before anything starts, whole-file SHA-256 verification that
  deletes a mismatched file, and plain-word messages for every stop.
  Tested against a local Range-capable server, including a server that
  ignores Range.
- The models screen's data layer (`studio/models.py`, S17): shallow GGUF
  inspection (magic bytes, quant and size hints from the file name),
  unfinished-download and not-a-model flags, catalog pairing, and honest
  fit labels from the computer check's usable memory.
- A CI display bring-up job: the real GTK window built under Xvfb
  (GTK 4 + libadwaita installed from the system), every navigation
  screen opened, sidebar labels checked against the screen data. Marked
  continue-on-error while the widget work is young; headless runs exit
  77 (skipped), not green theatre.

### Fixed

- The architecture checker resolved relative imports from top-level
  modules (e.g. `studio/downloads.py`) to the importing module itself,
  so those modules' dependencies were silently unenforced. The resolver
  now drops one package part per level step for modules and keeps the
  package for `__init__.py` files; the whole graph was re-validated.

## [0.2.0] - 2026-11-30

### Added

- The built-in engine process manager (`studio/engine_local.py`, ENG-1):
  starts the llama.cpp server as a separate process on loopback with a
  fresh random key per start, waits for health within the start budget,
  stops politely then firmly, and reports honest statuses. `unload when
  idle` is the process stop, stated as such (ENG-7). Tested against a
  fake engine server run as a subprocess.
- Health polling and ephemeral-port selection moved into the adapters
  layer (`studio/adapters/health.py`), keeping the "only adapters touch
  sockets" law true; `detect.list_models` now maps HTTP failures to
  ProviderError codes like every other engine call.
- The connections layer (`studio/connections.py`, S18): loopback-only
  addresses for the five known local apps, the access key remembered as
  an environment-variable NAME and resolved at use time (ENG-14/SAF-12),
  verification through the model list, and a 0600 connections file that
  provably never contains the key value.
- The request-to-blueprint flow (`studio/ui/flows.py`, S2→S3→S4): quick
  questions per job type, the layered planner behind the flow, the code
  checks gating Start, and the review model - goal, parts, pieces with
  size words and estimate ranges, criteria as a checklist, strategy and
  time estimate in plain words, all word-rule clean.
- CI hardened: the suite runs on the Python 3.10-3.12 matrix plus a
  modern-kernel job; the repository went public after a credential scan
  of the whole history (clean).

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
