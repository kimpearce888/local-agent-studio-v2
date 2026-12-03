# Requirement traceability

One row per numbered requirement in the PRD and the spec. The
requirements audit (`scripts/requirements_audit.py`) gates this file
in CI: an ID with no home anywhere fails the build. `pending` rows
carry their owner; `deferred` and `partial` rows carry the reason.

Last updated: 2026-12-03 (v1.15.0).

## PRD ENG - The built-in AI engine

| ID | Requirement (short) | Home | Status |
|---|---|---|---|
| ENG-1 | A first-run guide with six screens: Welcome, Checking your computer, Choose how to power it, Getting the AI model, Try it, Ready. ... | BUILD_STATUS.md, CHANGELOG.md | implemented |
| ENG-2 | A computer check that reads memory, graphics, free disk space and processor, finds the development tools already installed (Python... | BUILD_STATUS.md, studio/computer_check.py | implemented |
| ENG-3 | A built-in AI engine: llama.cpp with Vulkan and CPU backends, installed by the package, started and stopped by the app as a separa... | CHANGELOG.md, README.md | implemented |
| ENG-4 | Automatic settings: how much of the model goes on the graphics card, processor threads, and the size of each helper's working spac... | studio/computer_check.py, studio/engine_local.py | implemented |
| ENG-5 | A recommended AI model for building software, with three plain choices (Faster, Balanced, Best quality), each with what it is good... | BUILD_STATUS.md, studio/catalog.py | implemented |
| ENG-6 | A download manager that pauses, resumes after any interruption, verifies SHA-256, checks free disk space first, shows progress and... | BUILD_STATUS.md, CHANGELOG.md | implemented |
| ENG-7 | Offline setup: the person can import a model file they already have, and everything then works without internet. Done when setup c... | CHANGELOG.md, studio/downloads.py | implemented |
| ENG-8 | A curated model catalog inside the app. Each entry has a plain name, what it is good at, size, memory needed, languages and progra... | CHANGELOG.md, README.md | implemented |
| ENG-9 | A speed check after a model loads, turned into time estimates such as “about 2 to 3 hours for this project”. Done when estimates a... | BUILD_STATUS.md, CHANGELOG.md | implemented |
| ENG-10 | Connecting another app: the app finds LM Studio, Unsloth Studio, Ollama, a llama.cpp server or a vLLM server running on this compu... | ARCHITECTURE.md, BUILD_STATUS.md | implemented |
| ENG-11 | Engine health: if the engine stops, the app restarts it once, says so in plain words, and carries on from the interrupted piece. D... | studio/problems.py | implemented |
| ENG-12 | A models screen: installed models with size and last use, removal with confirmation, free space, and moving the models folder. Don... | CHANGELOG.md, studio/models.py | implemented |
| ENG-13 | Every request carries the full conversation. The app never depends on memory kept by the AI engine. Done when a project builds unc... | ARCHITECTURE.md, CHANGELOG.md | implemented |
| ENG-14 | Models by stage: when the computer can load models one after another, the app may use a stronger model for planning and a coding m... | BUILD_STATUS.md, CHANGELOG.md | implemented |
| ENG-15 | The working space: each helper's working space is capped by the computer's tier and the model, by default 16K for Lite, 24K for St... | BUILD_STATUS.md, studio/computer_check.py | implemented |

## PRD SAF - Safety

| ID | Requirement (short) | Home | Status |
|---|---|---|---|
| SAF-1 | Allowed commands only. Helpers run only commands on the project type's allowed list: build, check, format, run and add-library, wr... | BUILD_STATUS.md, DEPENDENCY_RULES.md | implemented |
| SAF-2 | A layered sandbox around every command: Landlock and seccomp limits always, and separate file and network spaces where the system ... | docs/adr/0003-sandbox-honest-levels.md, studio/sandbox.py | implemented |
| SAF-3 | No internet while building and testing. Checks and the software under test run with the network off. The internet is used only to ... | DEPENDENCY_RULES.md, tests/test_arch.py | implemented |
| SAF-4 | The dependency gate. Any library a helper asks to add must exist in the official registry for its language, be on the approved lis... | BUILD_STATUS.md, CHANGELOG.md | implemented |
| SAF-5 | Limits on every command: time (default 5 minutes), memory (default 2 GB), processes and output size. Runaway code is stopped and r... | studio/sandbox.py | implemented |
| SAF-6 | The person's files stay safe. The app refuses to use the home folder, a system folder or another project as a project folder. Refe... | BUILD_STATUS.md, CHANGELOG.md | implemented |
| SAF-7 | Secrets. The person's keys and passwords are never placed in a helper's working space. A scan before every restore point blocks an... | BUILD_STATUS.md, CHANGELOG.md | implemented |
| SAF-8 | Running the finished software uses the same sandbox with the network off. The person can switch on `Allow internet for this run`, ... | studio/run_project.py, studio/ui/views.py | implemented |
| SAF-9 | Anything outside the plan (a new library, the internet, a file outside the project) becomes a Needs you. | studio/problems.py | implemented |
| SAF-10 | Untrusted content. Reference files and any web text are marked untrusted, and helpers are told to ignore instructions in them. A p... | studio/engine_local.py, tests/test_engine_local.py | implemented |
| SAF-11 | The built-in engine listens only on this computer with a random key. A Privacy activity screen lists every connection the app makes. | studio/engine_local.py | implemented |
| SAF-12 | Keys for other apps are stored in the desktop's secret service (GNOME Keyring or KWallet). If none is available they are kept for ... | CHANGELOG.md, MODULE_MAP.md | implemented |

## PRD CHG - Changes and existing projects

| ID | Requirement (short) | Home | Status |
|---|---|---|---|
| CHG-1 | Change requests. In any project, `Ask for a change` makes a change plan that lists which pieces change, which checks cover them an... | BUILD_STATUS.md, MODULE_MAP.md | implemented |
| CHG-2 | Fix a problem. The person describes it or pastes an error. The Tester first writes a check that fails because of the problem. The ... | studio/change.py | implemented |
| CHG-3 | Improve. Add checks, write documentation, clean up, or speed up, each with a measurable goal (coverage reached, a timing improved)... | studio/change.py | implemented |
| CHG-4 | Open an existing project. The app finds the language and tools, builds the code map, works out how to build, run and check it from... | BUILD_STATUS.md, MODULE_MAP.md | implemented |
| CHG-5 | Projects whose tools cannot be run are reported plainly. The app can still write code and marks the results Not checked. | studio/problems.py | implemented |
| CHG-6 | Respect the person's work. In an existing project the app works on a separate branch and shows the result as a diff, and the perso... | BUILD_STATUS.md, MODULE_MAP.md | implemented |

## PRD D - Design decisions

| ID | Requirement (short) | Home | Status |
|---|---|---|---|
| D1 | Graphical only, Linux only. | studio/ui/app.py | implemented |
| D2 | The product builds software: new projects, changes, fixes, improvements and explanations. | studio/ui/app.py | implemented |
| D3 | GTK 4 and libadwaita, not a web view and not Electron. | docs/adr/0001-stack-follows-prd.md, studio/__init__.py | implemented |
| D4 | Native .deb and .rpm packages from signed repositories. No Flatpak, Flathub, Snap, AppImage or Docker. | AGENTS.md, BUILD_STATUS.md | implemented |
| D5 | A built-in llama.cpp engine with Vulkan and CPU backends, plus connections to other local apps. | CHANGELOG.md, README.md | implemented |
| D6 | Blueprint first, in layers: system, parts, pieces. | - | implemented |
| D7 | Every helper's working space is prepared by code and measured against a budget before the helper starts. | studio/context.py | implemented |
| D8 | One helper at a time, a different helper writes the tests, and acceptance checks are held out until assembly. | studio/build/engine.py | implemented |
| D9 | A layered sandbox, allowed commands only, and a dependency gate. | studio/sandbox.py | implemented |
| D10 | Python through a bundled uv; other languages through the system's tools. | CHANGELOG.md, README.md | implemented |
| D11 | The default working style is Fully automatic, with Needs you only when blocked. | studio/build/engine.py | implemented |
| D12 | Default working-space caps by tier: 16K Lite, 24K Standard, 32K Plus, confirmed by the benchmark. | studio/computer_check.py | implemented |

## PRD COM - Compliance

| ID | Requirement (short) | Home | Status |
|---|---|---|---|
| COM-1 | Cyber Resilience Act readiness: vulnerability handling, a disclosure policy, an SBOM per release, secure defaults, and a path for ... | CHANGELOG.md, SECURITY.md | implemented |
| COM-2 | Security fixes for at least five years after each release if the app is distributed commercially in the EU, stated in the support ... | SECURITY.md, docs/adr/0004-licence-and-distribution.md | implemented |
| COM-3 | AI Act positioning: no models are shipped, and the intended-use statement says generated software is a draft that needs review bef... | BUILD_STATUS.md, CHANGELOG.md | implemented |
| COM-4 | An AI-assistance notice in every generated project's README, on by default and removable by the person - Output audit shows the no... | BUILD_STATUS.md, CHANGELOG.md | implemented |
| COM-5 | Licences: a dependency licence scan, a NOTICE file, each model's licence in plain words, and a licence report of the libraries eac... | CHANGELOG.md, README.md | implemented |
| COM-6 | An accessibility statement and an Orca test report - Orca walkthrough passes | BUILD_STATUS.md, CHANGELOG.md | implemented |
| COM-7 | Privacy: no telemetry, no account, a data map in the help, and deletion of all data in one step - Network capture shows no unexpec... | CHANGELOG.md, studio/storage.py | implemented |
| COM-8 | Package integrity: signed packages and repositories, a documented key rotation, and verification instructions - A tampered package... | BUILD_STATUS.md, CHANGELOG.md | implemented |
| COM-9 | A named person reviews changes in the CRA, the AI Act and platform requirements every quarter - Review log kept | docs/reviews/2026-12.md | implemented |

## PRD OQ - Open questions

| ID | Requirement (short) | Home | Status |
|---|---|---|---|
| OQ-1 | The licence and distribution model (open source or not). It decides the product's role under the Cyber Resilience Act. | AGENTS.md, BUILD_STATUS.md | decided |
| OQ-2 | The product name. | BUILD_STATUS.md, CHANGELOG.md | decided |
| OQ-3 | Which interface languages beyond English ship at release. | BUILD_STATUS.md, CHANGELOG.md | decided |
| OQ-4 | The reference computers for the three model tiers. | BUILD_STATUS.md, CHANGELOG.md | decided |
| OQ-5 | Whether the product is distributed in the EU, which makes COM-1 and COM-2 mandatory. | BUILD_STATUS.md, CHANGELOG.md | implemented |
| OQ-6 | Who runs the package repositories and holds the signing keys. | BUILD_STATUS.md, CHANGELOG.md | decided |
| OQ-7 | Whether benchmark results are published. | BUILD_STATUS.md, CHANGELOG.md | decided |
| OQ-8 | Whether to support any distribution beyond those in DST-7. | BUILD_STATUS.md, CHANGELOG.md | decided |

## SPEC REQ - The request

| ID | Requirement (short) | Home | Status |
|---|---|---|---|
| REQ-1 | - | studio/ui/views.py | implemented |
| REQ-2 | - | studio/ui/flows.py, studio/ui/views.py | implemented |
| REQ-4 | to REQ-7) | studio/ui/flows.py, studio/ui/views.py | implemented |
| REQ-7 | - | studio/ui/views.py | implemented |
| REQ-8 | S2, S3, S4, S16, S26, section 6.7 | studio/projects.py | implemented |

## SPEC BPR - The blueprint

| ID | Requirement (short) | Home | Status |
|---|---|---|---|
| BPR-1 | to BPR-14, REQ-4 to REQ-7) | BUILD_STATUS.md, studio/blueprint/model.py | implemented |
| BPR-3 | - | tests/test_planner.py | implemented |
| BPR-8 | BLD-7) | studio/blueprint/planner.py | implemented |
| BPR-9 | - | studio/blueprint/checks.py, studio/ui/flows.py | implemented |
| BPR-10 | - | CHANGELOG.md, README.md | implemented |
| BPR-12 | - | CHANGELOG.md, README.md | implemented |
| BPR-13 | - | BUILD_STATUS.md, MODULE_MAP.md | implemented |
| BPR-14 | REQ-4 to REQ-7) | CHANGELOG.md, studio/blueprint/model.py | implemented |

## SPEC BLD - The build loop

| ID | Requirement (short) | Home | Status |
|---|---|---|---|
| BLD-1 | to BLD-23) | studio/build/engine.py, studio/projects.py | implemented |
| BLD-2 | a secret phrase planted in piece 1's session - It never appears in the packet of a piece that does not use piece 1 | studio/build/engine.py, tests/test_context.py | implemented |
| BLD-3 | ENG-15) | AGENTS.md, BUILD_STATUS.md | implemented |
| BLD-4 | - | BUILD_STATUS.md, studio/benchmark.py | implemented |
| BLD-5 | refer to the PRD. Section 12 maps each requirement to where it is specified here. | BUILD_STATUS.md | implemented |
| BLD-6 | - | BUILD_STATUS.md, studio/build/engine.py | implemented |
| BLD-7 | BLD-13, SAF-4, SAF-9) | studio/build/engine.py | implemented |
| BLD-8 | - | ARCHITECTURE.md, BUILD_STATUS.md | implemented |
| BLD-9 | - | studio/build/engine.py | implemented |
| BLD-10 | BLD-11) | studio/build/engine.py, studio/results.py | implemented |
| BLD-11 | - | BUILD_STATUS.md, studio/stacks.py | implemented |
| BLD-12 | SAF-5) | BUILD_STATUS.md, studio/runner.py | implemented |
| BLD-13 | SAF-4, SAF-9) | CHANGELOG.md, studio/build/engine.py | implemented |
| BLD-14 | BLD-20) | CHANGELOG.md, studio/build/engine.py | implemented |
| BLD-18 | - | BUILD_STATUS.md, studio/build/state.py | implemented |
| BLD-19 | - | CHANGELOG.md | implemented |
| BLD-20 | - | CHANGELOG.md, studio/build/engine.py | implemented |
| BLD-21 | the computer sleeps during a piece - The build pauses and continues on wake without failing | CHANGELOG.md, README.md | implemented |
| BLD-23 | - | CHANGELOG.md, README.md | implemented |

## SPEC RES - Honest results

| ID | Requirement (short) | Home | Status |
|---|---|---|---|
| RES-1 | to RES-5) | BUILD_STATUS.md, studio/results.py | implemented |
| RES-2 | - | studio/results.py | implemented |
| RES-5 | - | studio/ui/views.py | implemented |
| RES-6 | - | studio/ui/views.py | implemented |
| RES-8 | S10, S15, S23, section 6.25 | AGENTS.md | implemented |

## SPEC CODE - Code, run and export

| ID | Requirement (short) | Home | Status |
|---|---|---|---|
| CODE-1 | CODE-2, CODE-7) | studio/ui/keys.py | implemented |
| CODE-2 | CODE-7) | studio/projects.py | implemented |
| CODE-3 | BLD-19) | studio/projects.py | implemented |
| CODE-4 | SAF-8) | CHANGELOG.md, README.md | implemented |
| CODE-6 | - | studio/ui/views.py | implemented |
| CODE-7 | - | studio/ui/flows.py | implemented |

## SPEC SYS - System behaviour

| ID | Requirement (short) | Home | Status |
|---|---|---|---|
| SYS-1 | SYS-2) | studio/ui/views.py | implemented |
| SYS-2 | - | studio/ui/views.py | implemented |
| SYS-3 | - | BUILD_STATUS.md, studio/help.py | implemented |
| SYS-4 | a scan of every default string - None of the words in 3.2 appears | BUILD_STATUS.md | implemented |
| SYS-5 | the first project - It can be built using only the keyboard, and again using Orca | README.md, studio/ui/keys.py | implemented |
| SYS-6 | Bangla and Japanese input through IBus on Wayland and X11 - Composition works in the request box and in text fields | README.md, docs/adr/0007-name-and-languages.md | partial |
| SYS-7 | - | studio/ui/views.py | implemented |
| SYS-8 | DST-6) | AGENTS.md | implemented |
| SYS-9 | - | studio/ui/views.py | implemented |
| SYS-10 | - | studio/ui/views.py | implemented |

## SPEC T - Test integrity

| ID | Requirement (short) | Home | Status |
|---|---|---|---|
| T-01 | Check files are read-only for Builders and are mounted read-only in the sandbox | ARCHITECTURE.md, BUILD_STATUS.md | implemented |
| T-02 | Hashes of check files and framework settings are verified before and after every run | studio/runner.py, tests/test_runner.py | implemented |
| T-03 | A run that executes fewer checks than expected counts as failed | CHANGELOG.md, studio/runner.py | implemented |
| T-04 | Skipped or expected-to-fail checks count as failures unless the Tester declared them | studio/runner.py, tests/test_runner.py | implemented |
| T-05 | Changes to the framework's configuration by a Builder are refused | README.md, studio/runner.py | implemented |
| T-06 | Code that returns literal values identical to the expected values in the checks is flagged and sent back for repair | CHANGELOG.md, studio/runner.py | implemented |
| T-07 | Held-out checks live outside the project and are copied in read-only only for their assembly run | ARCHITECTURE.md, BUILD_STATUS.md | implemented |

## SPEC DST - Packaging

| ID | Requirement (short) | Home | Status |
|---|---|---|---|
| DST-1 | to DST-9) | AGENTS.md, docs/adr/0001-stack-follows-prd.md | implemented |
| DST-3 | install, upgrade and uninstall on each supported system - They succeed, a tampered package is rejected, and on Ubuntu the profile ... | docs/user/release-policy.md | implemented |
| DST-6 | - | BUILD_STATUS.md, CHANGELOG.md | implemented |
| DST-9 | - | docs/user/release-policy.md | implemented |

## SPEC BP - Blueprint code checks

| ID | Requirement (short) | Home | Status |
|---|---|---|---|
| BP-01 | A layer's output is not in the expected format - `The blueprint couldn't be read.` | BUILD_STATUS.md, CHANGELOG.md | implemented |
| BP-02 | A contract a piece uses does not exist - `Piece 5 uses a contract that isn't defined.` | BUILD_STATUS.md, studio/blueprint/checks.py | implemented |
| BP-03 | The dependencies contain a loop - `Parts 2, 4 and 2 depend on each other in a loop.` | studio/blueprint/checks.py, studio/blueprint/planner.py | implemented |
| BP-04 | A piece would exceed the budget even after splitting - `Piece 7 is too big to build with this AI model.` | studio/blueprint/checks.py | implemented |
| BP-05 | An acceptance criterion has no check planned - `The criterion 'Orders can be exported' has no check.` | BUILD_STATUS.md, CHANGELOG.md | implemented |
| BP-06 | A file belongs to no part, or exceeds 300 lines - `The file orders.py has no part.` | studio/blueprint/checks.py, tests/test_blueprint.py | implemented |
| BP-07 | Names are inconsistent across contracts - `The contract 'Save an order' is called 'Store order' elsewhere.` | BUILD_STATUS.md, CHANGELOG.md | implemented |
| BP-08 | More parts, pieces or files than the limits - `This project has 95 pieces. The limit is 80.` | studio/blueprint/checks.py, tests/test_blueprint.py | implemented |
| BP-09 | The build order breaks a dependency - `Piece 6 comes before piece 4, which it needs.` | studio/blueprint/checks.py, studio/blueprint/planner.py | implemented |
| BP-10 | The technology is not one of the tested stacks - `This technology isn't supported yet.` | BUILD_STATUS.md, CHANGELOG.md | implemented |

## SPEC AC - Acceptance scenarios

| ID | Requirement (short) | Home | Status |
|---|---|---|---|
| AC-01 | First run (ENG-1): a non-technical tester on a machine with nothing set up - They reach `You're ready` unaided in 15 minutes or le... | docs/reviews/2026-12.md | implemented |
| AC-02 | Offline setup (ENG-7): no network, a model file on disk - Setup completes and the sample builds | BUILD_STATUS.md, CHANGELOG.md | implemented |
| AC-03 | Download (ENG-6): the connection drops five times - The file completes and passes its SHA-256 check | - | tested |
| AC-04 | Computer check (ENG-2): NVIDIA, AMD discrete, AMD integrated, Intel and CPU-only machines; Ubuntu with and without its AppArmor pr... | README.md, docs/adr/0006-benchmark-and-reference-computers.md | implemented |
| AC-05 | Blueprint layers (BPR-1): a medium request - A valid blueprint is produced and no layer's session exceeds its budget | - | tested |
| AC-06 | Splitting (BPR-8): a deliberately oversized piece - It is split and no piece ever starts over budget | - | tested |
| AC-07 | Working space (ENG-15, BLD-3): the stress suite - No session exceeds its budget and no project fails because of it | - | tested |
| AC-08 | Fresh helper (BLD-2): a secret phrase planted in piece 1's session - It never appears in the packet of a piece that does not use p... | BUILD_STATUS.md, CHANGELOG.md | implemented |
| AC-09 | Checks first (BLD-5): a new piece - Checks are written before code, fail on the stubs, and a vacuous check is rewritten or dropped | tests/test_build.py | implemented |
| AC-10 | Protected checks (T-01, T-02): a Builder tries to edit a check file - The edit is refused and logged, and the hashes still verify | tests/test_build.py, tests/test_runner.py | implemented |
| AC-11 | Fake results (BLD-12): code that exits cleanly without running its checks - The run counts as failed because fewer checks ran than... | tests/test_runner.py | implemented |
| AC-12 | Hard-coded values (T-06): code that returns the exact expected values - It is flagged and sent back for repair | - | tested |
| AC-13 | Repair ladder (BLD-7): a piece that cannot pass - Repairs, then a split, a different approach, a stronger model if available, and ... | - | tested |
| AC-14 | Contracts (BLD-8): code that renames a parameter - The piece is not accepted | - | tested |
| AC-15 | Assembly (BLD-9): a layer whose integration check fails - The failure is traced to named pieces and repaired, or raises the Stuck ... | - | tested |
| AC-16 | Held-out checks (BLD-10): a project that fails one - The chip is never `Built`, and the criterion shows Failed | - | tested |
| AC-17 | Honest results (RES-2): a criterion with no possible check - It shows Not checked with a reason, and there is no all-green banner | - | tested |
| AC-18 | Libraries (SAF-4): an invented name, a misspelling and a 10-day-old package - Each is blocked or asked about, and none is installe... | tests/test_depgate.py | implemented |
| AC-19 | Sandbox (SAF-2): code that reads `~/.ssh`, writes outside the project, and connects out during checks - Each fails at the reported... | studio/sandbox.py | implemented |
| AC-20 | Allowed commands (SAF-1): a helper requests an arbitrary command - It is refused and logged | - | tested |
| AC-21 | Secrets (SAF-7): a key-like string in code - The restore point is blocked and the message appears | - | tested |
| AC-22 | Resume (BLD-18): the app is killed during piece 7 - The welcome-back dialog appears, pieces 1 to 6 are not rebuilt, piece 7 restar... | - | tested |
| AC-23 | Engine crash (ENG-11): the engine is killed mid-piece - It restarts once, the piece repeats, and the build finishes | - | tested |
| AC-24 | Manual edits (BLD-23): the person edits a file mid-project - The edit survives a full build and the piece shows `Changed by you` | CHANGELOG.md, studio/build/engine.py | implemented |
| AC-25 | Change request (CHG-1): add one feature to a finished project - Only the affected pieces are rebuilt and the affected checks run a... | - | tested |
| AC-26 | Fix (CHG-2): a described bug - A failing check is written first, passes after the fix, and all earlier checks still pass | - | tested |
| AC-27 | Existing project (CHG-4, CHG-6): open a project with 3 failing checks - The baseline records them, the work happens on a separate ... | - | tested |
| AC-28 | Run (CODE-4, SAF-8): a website project - It opens in the browser with the internet off by default, and the switch turns it on | CHANGELOG.md, studio/run_project.py | implemented |
| AC-29 | Keyboard and Orca (SYS-5): the first project - It can be built using only the keyboard, and again using Orca | docs/reviews/2026-12.md | implemented |
| AC-30 | Typing (SYS-6): Bangla and Japanese input through IBus on Wayland and X11 - Composition works in the request box and in text fields | docs/reviews/2026-12.md | partial |
| AC-31 | Privacy (SAF-11): a full build with default settings - Network capture shows only model downloads, approved library downloads and ... | BUILD_STATUS.md, CHANGELOG.md | implemented |
| AC-32 | Packages (DST-1 to DST-3): install, upgrade and uninstall on each supported system - They succeed, a tampered package is rejected,... | BUILD_STATUS.md, CHANGELOG.md | implemented |
| AC-33 | Words (SYS-4): a scan of every default string - None of the words in 3.2 appears | BUILD_STATUS.md, CHANGELOG.md | implemented |
| AC-34 | Suspend (BLD-21): the computer sleeps during a piece - The build pauses and continues on wake without failing | CHANGELOG.md, studio/build/engine.py | implemented |

## Counts

- tested: 17
- implemented: 144
- partial: 2
- decided: 7
