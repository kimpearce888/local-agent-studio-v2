# Local Agent Studio

**A privacy-first AI coding agent for Linux: describe the software you want, and it plans, builds, and tests it on your own computer — piece by piece.**

[![CI](https://github.com/kimpearce888/local-agent-studio-v2/actions/workflows/ci.yml/badge.svg)](https://github.com/kimpearce888/local-agent-studio-v2/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/kimpearce888/local-agent-studio-v2)](https://github.com/kimpearce888/local-agent-studio-v2/releases/latest)
[![Licence](https://img.shields.io/github/license/kimpearce888/local-agent-studio-v2)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/platform-Linux%20%C2%B7%20GTK%204-blue)](docs/prd-v4.0.md)

Local Agent Studio is a free, open-source (Apache-2.0) desktop application for Linux that turns a plain-language request into working software **entirely on your machine**. An AI engine you control — the bundled llama.cpp server, or any OpenAI-compatible local app — does the thinking. The app plans the whole project first, cuts it into small pieces sized to the model's working space, builds one piece at a time with a fresh assistant for each, writes the tests before the code with a different assistant, assembles the pieces in layers, and reports in plain words exactly what was verified — and what was not.

No cloud. No account. No telemetry. Your code and your models never leave your computer.

## What is Local Agent Studio?

| | |
| --- | --- |
| **What it is** | A GTK 4 / libadwaita desktop app (26 screens) that plans and builds software locally, piece by piece |
| **What it runs on** | Ubuntu 22.04 / 24.04 LTS and Debian 12 (`.deb`), Fedora 40+ (`.rpm`), any Linux desktop from source |
| **Runtime** | Python 3.10+ (the core is standard-library only), GTK 4 + libadwaita, SQLite (WAL), git |
| **AI engines** | Built-in llama.cpp server (b12774, sha256-pinned, MIT) bundled in the packages — or LM Studio, Unsloth Studio, Ollama, a llama.cpp server, or vLLM on loopback |
| **AI models** | Never shipped. Each model is downloaded at runtime from the source you pick, SHA-256-verified, with its own licence shown in plain words first |
| **Licence** | Apache-2.0 — free of charge, no commercial activity (ADR-0004) |
| **Status** | v1.15.0 — all 170 numbered requirements have a home: 144 implemented, 17 tested, 7 decided, 2 partial; nothing pending, nothing deferred |

## Why run AI builds on your own computer?

- **Privacy by architecture.** The engine, the model files, the project folders, and the SQLite database all live on your disk. There is no server to send them to.
- **Works offline.** Setup with no network at all is a recorded acceptance proof (AC-02): the packages bundle the engine and its dependency manager, so a fresh install needs nothing else. Builds and tests run with the network off by default.
- **You pick the brain.** Use the bundled engine out of the box, or point the app at LM Studio, Ollama, Unsloth Studio, a llama.cpp server, or vLLM already running on your machine.
- **Honest reporting instead of vibes.** Results screens, fit labels, and speed numbers only say what was measured on *your* computer. Until then, they say so.

## How it works

```
you describe it          the app plans it              it builds it
──────────────►  ────────────────────────────►  ─────────────────────────────
 plain language      blueprint in layers            one piece at a time
 (what to build)     system → parts → contracts     fresh assistant per piece
                     → small pieces                 checks written FIRST, by a
                     sized to the model's           different assistant, on stubs
                     working space                  (red) before code exists
                                                    assembler joins the layers
                                                    every command in the sandbox
                             │
                             ▼
                    honest results: what passed, what was checked,
                    what was not — in plain words, never invented
```

1. **Describe** what you want on the request screen — the app asks a few quick questions per project kind.
2. **Blueprint.** The planner produces a layered blueprint (system, parts, contracts, pieces). Ten code checks (BP-01…BP-10) and format-repair rounds gate it: an invalid blueprint can never start building.
3. **Review.** You see the pieces with size words and estimate ranges — never raw token counts — and can edit the blueprint or restore an older version.
4. **Build.** A checks-first tester writes the tests (they must fail on stubs; vacuous tests are rewritten, then dropped), then a builder works through five abilities with **no shell and no network**. Repairs start a fresh session. Stuck pieces escalate a ladder: split → different approach → stronger model → *Needs you*.
5. **Assemble and run.** Pieces are joined in layers, restore points are kept, and the run button launches the project in the sandbox with the internet off by default.
6. **Results.** Every event is hash-chained and replayable; the results screen separates *verified* from *unverified* and names what it could not check.

## Key features

- **Blueprint planning with gates** — layered plans, ten code checks, format repair; a broken plan never reaches the build.
- **Working-space packets** — the context budget (W/R/P/A) is divided across eight sections; pieces are sized to fit, and a piece never starts over budget.
- **Checks-first building** — tests are written before code, must fail on stubs, and are counted per stack; fewer checks than expected fails the build.
- **Trusted runner** — check files are hashed before and after each run; framework configuration files are refused; hardcoded expected values are flagged (T-01…T-07).
- **Layered sandbox** — Landlock file limits, a seccomp filter where the kernel offers one, separated spaces where the system permits, and rlimits on time, memory, processes, and output. Commands are argv arrays only — no free-form shell ever runs.
- **Honest protection levels** — Full / Partial / Basic, reporting exactly what the kernel enforced. On a kernel without Landlock the level is Basic, the network cannot be blocked, and the app asks once per project before continuing. Escape tests prove the breaks fail (`~/.ssh` reads, writes outside the project, network during checks).
- **Dependency gate** — new packages are looked up in the registry, checked against an approved list, guarded against misspellings (edit distance 2), questioned when young or barely used, and pinned by version and hash.
- **The code map** — definitions and references per file, personalised PageRank, budget-fitted signatures, incremental rebuilds.
- **Model management** — GGUF inspection, quantisation and size hints, honest fit labels from usable memory, and a download manager with pause-and-resume (HTTP Range), a disk-space precheck, and whole-file SHA-256 verification that deletes a mismatched file.
- **Build continuity** — a system sleep pauses the build and waking continues it from the log; edits you make outside the app mark the piece *Changed by you*; blueprints can be amended mid-build with a recorded restore point.
- **Connections** — loopback-only addresses for the five known local engine apps; access keys are stored as environment-variable *names*, and the saved file is proven never to contain the key value.
- **Generated projects carry an AI-assistance notice** in their README, and uninstalling explains exactly what stays on disk and where.

## What it can — and cannot — build

| Can build | Cannot (yet, by design) |
| --- | --- |
| Python programs and tools | Android or iPhone apps |
| Command-line tools | Anything that needs the internet while it is being tested |
| Linux desktop apps (GTK) | |
| Websites and web apps (Python or Node.js) | |
| Node.js apps and APIs | |
| 2D games | |
| Libraries | |
| Go, Rust, C, and C++ projects (the stack's own build and check commands run in the gate) | |

## Install

### Native packages (recommended)

Grab the latest release from
[github.com/kimpearce888/local-agent-studio-v2/releases](https://github.com/kimpearce888/local-agent-studio-v2/releases):

- **Debian / Ubuntu:** `local-agent-studio_<version>_all.deb` → `sudo apt install ./local-agent-studio_*_all.deb`
- **Fedora:** `local-agent-studio-<version>-1.x86_64.rpm` → `sudo dnf install ./local-agent-studio-*.rpm`

Both packages bundle the pinned llama.cpp engine and a pinned uv, so **nothing else is needed**. System dependencies (`.deb`): `python3 ≥ 3.10`, `python3-gi`, GTK 4 / libadwaita / GtkSourceView 5 / VTE introspection, `libvulkan1`, `git`, `libsecret-1-0` — apt and dnf resolve these for you. Uninstalling explains what remains and where (project folders and data are yours; deleting the app never deletes them).

### Verify a download

Every release publishes, and CI enforces:

- a **sha256 table** in the release notes,
- **keyless build-provenance attestations** (`gh attestation verify … -R kimpearce888/local-agent-studio-v2`),
- a **CycloneDX SBOM** per release.

### Run from source

The desktop libraries come from your distribution, never from pip. On
Debian, Ubuntu, and Pop!_OS:

```bash
git clone https://github.com/kimpearce888/local-agent-studio-v2.git
cd local-agent-studio-v2

# once: the Python bindings for GTK 4 and libadwaita, from apt
sudo apt install python3-pip python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 git

# the app, in a venv that can see the system's GTK bindings
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
pip install -e .            # installs the local-agent-studio command
local-agent-studio          # the window opens on the home screen
```

`--system-site-packages` lets the venv use the system's PyGObject instead of compiling it. On other distributions, install the equivalent GTK 4 + libadwaita Python bindings, then the same three commands; `pip install -e .[ui]` remains for systems where PyGObject has to come from pip.

The engine core imports and tests headless; the GTK interface fails honestly at startup if the system libraries are missing, and the test suite skips with a recorded reason instead of pretending.

## Quick start

1. Launch **Local Agent Studio** from your application menu (Development category) or run `local-agent-studio`.
2. **Check your computer.** The machine check reports your tier — Lite, Standard, or Plus — with the context caps 16,000 / 24,000 / 32,000 tokens, usable memory, and the sandbox protection level your kernel supports.
3. **Pick an engine.** The bundled engine works immediately. To use an app you already run, open **Connections**:

   | App | Loopback address |
   | --- | --- |
   | LM Studio | `http://localhost:1234` |
   | Unsloth Studio | `http://localhost:8000` |
   | Ollama | `http://localhost:11434` |
   | llama.cpp server | `http://localhost:8080` |
   | vLLM | `http://localhost:8001` |

   Verification goes through the model list; only loopback addresses are accepted.
4. **Download a model** (models screen): inspect the GGUF, see the honest fit label, confirm the licence shown in plain words, and let the download manager handle resume and SHA-256 verification.
5. **Describe a project**, review the blueprint, press start, and watch the build — or walk away: sleep pauses it, waking continues it.

## Hardware requirements and measured performance

The app ships a **published benchmark**, not marketing numbers. The first real run (2026-12-03, app 1.14.0, documented in `docs/benchmarks/`):

| Fact | Value |
| --- | --- |
| Machine | floor probe — CPU only, no graphics card, 3.9 GB RAM (1.2 GB available), 2 threads, x86_64, kernel 5.10 |
| Engine | llama.cpp server, official CPU build b12774 (sha256-pinned) |
| Model | Qwen2.5-Coder-1.5B-Instruct, Q4_K_M GGUF (sha256 published in the results file) |
| Measured speed | **2.6 words per second** on that machine |
| Outcome | blueprint stage passed (≈ 344 s, clean); later stages failed honestly ("tester reply unreadable") and were published as failed |

That is the floor. The same run on a stronger machine does better, and the app refuses to guess speeds it has not measured: until the benchmark has run on *your* computer, fit labels say exactly that.

**Tiers** (from the machine check): **Lite** ≤ 16,000-token caps, **Standard** ≤ 24,000, **Plus** ≤ 32,000 — derived from real usable memory, not hopes.

## Security and privacy architecture

- **Every generated command is sandboxed.** Landlock (file access limited to the project), seccomp (syscalls filtered where offered), separated spaces (namespace profiles, detected at runtime), and rlimits (time, memory, processes, output size) — as many layers as the system allows, reported honestly.
- **No shell, ever.** Commands are argv arrays chosen from the project's stack runbook. There is no string interpolation into a shell.
- **Network off by default.** Building, checking, and running happen with the internet blocked on Landlock kernels; on older kernels the app says so and asks before continuing.
- **The ledger is tamper-evident.** Every build event is hash-chained; verification detects edits. Restore points let you step back.
- **Dependencies are gated**, not fetched blindly: approved list, registry lookup, misspelling guard, licence and age questions, version-and-hash pinning.
- **Reporting stays safe.** The *Report a problem* screen writes a redacted file shaped by construction to contain nothing personal; attach it to an issue instead of logs or screenshots.

## Troubleshooting

The app solves most issues itself, and says so in plain words:

| Situation | What the app does |
| --- | --- |
| Unsure whether the machine can run a model | The **computer check** (first-run and always available) reports the tier, memory, and sandbox level — before you download anything |
| A download was interrupted | The download manager resumes from the `.part` file over HTTP Range; a source whose size disagrees with the catalogue is rejected; disk space is checked before anything starts |
| A downloaded model does not match | Whole-file SHA-256 verification runs automatically; a mismatched file is deleted, never used |
| The engine will not start | The engine process waits for health within the start budget and surfaces the failure as one plain message from the eight `ProviderError` codes |
| A check or build fails | Results name the piece, the stage, and the reason; stuck builds offer split, a different approach, a stronger model, or *Needs you* — plus the amend-blueprint path |
| You edited files yourself | The piece is marked **Changed by you**; the builder's own writes never read as hand edits |
| Your computer slept mid-build | The build paused at sleep and continues from the log on wake |
| Something broke and you need a human | Open a GitHub issue with the redacted problem file from *Report a problem*; follow [SECURITY.md](SECURITY.md) privately for vulnerabilities |

More: the in-app help screen covers 17 topics, including restoring from a restore point. [SUPPORT.md](SUPPORT.md) records the platform list and the support promise (latest line gets fixes; every line gets security fixes for at least two years).

## FAQ

**What is Local Agent Studio?**
A free, open-source Linux desktop app where an AI engine you control plans and builds software on your own computer, piece by piece, with tests written before the code and honest results.

**Does it send my code to the cloud?**
No. There is no cloud component, no account, and no telemetry. The engine, models, projects, and database are all local; builds run with the network off by default.

**Does it work offline?**
Yes. Installing needs no network (the packages bundle the engine and uv — recorded acceptance proof AC-02), and building does not need one either. Only downloading a model file needs the internet, once, from the source you choose.

**Which AI models and engines work?**
Any OpenAI-compatible local engine: the bundled llama.cpp server, LM Studio, Unsloth Studio, Ollama, a llama.cpp server, or vLLM on loopback. Models are GGUF files, verified by SHA-256 after download; each model's own licence is shown in plain words before downloading.

**Is it free? What is the licence?**
Apache-2.0, free of charge, no commercial activity (ADR-0004). The bundled llama.cpp engine is MIT. AI models are never shipped with the product and carry their own licences.

**How is this different from Ollama or LM Studio?**
Those serve models; Local Agent Studio builds software with them. It plans a layered blueprint, cuts work to fit the model's context, enforces checks-first building, sandboxes every command, and reports what was verified. You can point it at Ollama or LM Studio as the engine.

**Can it build mobile apps?**
No — Android and iOS are out of scope, and nothing that needs the internet while being tested can be built. It builds Python, Node.js, web, GTK desktop, 2D-game, library, and Go/Rust/C/C++ projects.

**What happens when the AI gets stuck?**
The ladder escalates: split the piece, try a different approach, switch to a stronger model — and finally it stops and tells you *Needs you*, with the amend-blueprint path one click away. It never silently fakes a success.

## For developers

```bash
bash scripts/run_tests.sh                 # full suite + both audits (headless)
python3 tests/test_arch.py                # architecture fitness: dependency table, cycles, network/shell exclusivity
python3 scripts/requirements_audit.py     # every numbered requirement must have a home
python3 scripts/spec_audit.py             # every quoted spec element must have a home
xvfb-run python3 scripts/window_smoke.py  # real widget bindings + banned-word scan (needs GTK)
python3 scripts/make_deb.sh build         # .deb from one payload
python3 scripts/make_rpm.sh build         # .rpm from the same payload
python3 scripts/make_calibration.py       # benchmark calibration
```

- **497 tests** across 40 test files run on CPython 3.10, 3.11, and 3.12 in CI, next to a sandbox-confinement suite on a modern kernel (Landlock ABI probe), an Xvfb window smoke, and install-proofs of both native packages.
- **Architecture:** modular monolith, ports-and-adapters for engines, event-sourced builds, contract-driven pieces. `ARCHITECTURE.md` and `MODULE_MAP.md` are kept synchronized with the implementation; `tests/test_arch.py` enforces it on every run.
- **Traceability:** `docs/traceability.md` gives all 170 numbered PRD/spec requirements a home — 144 implemented, 17 tested, 7 decided, 2 partial (two human-only desktop checks: IME composition and RTL, kept honest as partial with a named owner gate). Nothing is pending or deferred, and the audit is a red build if a row disappears.

## Documentation

| Document | Contents |
| --- | --- |
| [docs/prd-v4.0.md](docs/prd-v4.0.md) | The product requirements this repo implements |
| [docs/spec-v3.0.md](docs/spec-v3.0.md) | The product specification: 26 screens, element by element |
| [ARCHITECTURE.md](ARCHITECTURE.md) | System summary, module hierarchy, dependency rules |
| [MODULE_MAP.md](MODULE_MAP.md) / [DEPENDENCY_RULES.md](DEPENDENCY_RULES.md) | Ownership table and import rules |
| [docs/traceability.md](docs/traceability.md) | Requirement-by-requirement honesty ledger |
| [docs/adr/](docs/adr/) | Architecture decisions (stack, stdlib core, sandbox honesty, licence, releases, benchmark, name) |
| [docs/benchmarks/](docs/benchmarks/) | The published benchmark methodology and raw results |
| [SECURITY.md](SECURITY.md) / [SUPPORT.md](SUPPORT.md) | Private security reporting; support scope and promises |
| [CHANGELOG.md](CHANGELOG.md) | Every notable change, release by release |

## Licence

Local Agent Studio is licensed under the [Apache License 2.0](LICENSE) — free of charge, no commercial activity (ADR-0004). The bundled llama.cpp engine is MIT; a pinned uv is bundled in the packages. AI models are **not** shipped with this product: each model is downloaded at runtime from its own source under its own licence, shown in plain words before any download starts. Software the app generates carries an AI-assistance notice and is yours — review it before relying on it.
