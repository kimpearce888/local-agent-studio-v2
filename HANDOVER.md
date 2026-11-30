# HANDOVER

Last updated: 2026-11-30 (v0.2.0 session; repository public)

## What this project is

Local Agent Studio per **PRD v4.0** and **spec v3.0** (both in `docs/`):
a Linux desktop app that plans and builds software on the user's
computer. The blueprint comes first (three layers), pieces are sized to
the model's working space, every piece gets a fresh helper, a different
helper writes the checks before any code exists, assembly is layered,
and results are honest about what was and was not verified.

Note: `kimpearce888/local-agent-studio` (without `-v2`) is a DIFFERENT,
earlier product line (a multi-agent desktop environment from a delivery
mandate). This repository intentionally does not touch it.

## Where things stand

- **v0.2.0**: the architecture baseline is established and PROVEN by the
  pilot: the build engine runs end to end with a scripted engine
  (blueprint -> scaffold -> tester-first checks -> builder tool loop ->
  trusted runner -> acceptance -> restore point -> ledger -> gates), and
  219 tests are green headless, including the executable architecture
  checks. See BUILD_STATUS.md for the area-by-area table with evidence.
- The engine core is stdlib-only and runs anywhere; the GTK interface is
  data-first (`studio/ui/screens.py`) with an honest guard when the
  system libraries are missing.

## How to run everything

```bash
bash scripts/run_tests.sh                # full suite, 219 tests, headless
bash scripts/run_tests.sh 'test_build.py'  # one file
python3 tests/test_arch.py               # architecture checks only
python3 -c "import studio; print(studio.__version__)"
```

No virtualenv, no pip installs, no display needed for the suite.

## How to continue

- Read `BUILD_STATUS.md` first (the table maps each PRD area to code and
  tests, and lists the exact next actions), then `MODULE_MAP.md` and
  `DEPENDENCY_RULES.md`.
- Work in the repository, commit reviewable increments, update
  BUILD_STATUS.md after each meaningful task.
- New module => add its row to MODULE_MAP.md and its ALLOWED entry in
  `tests/test_arch.py` in the same change; the arch tests fail otherwise.
- New interface wording goes into `studio/ui/screens.py` as data; the
  banned-word scan (`tests/test_words.py`) enforces spec 3.2.
- Never mark a capability complete without a test that exercises it;
  record environment-blocked verifications explicitly instead.
- Python 3.10+ compatibility is a hard rule (CI matrix).

## Key paths

- `studio/` the product (see MODULE_MAP.md for ownership per module).
- `studio/ui/` the GTK layer; wording as data; guarded import.
- `docs/adr/` decision records; `docs/prd-v4.0.md`, `docs/spec-v3.0.md`.
- `packaging/` .deb/.rpm/AppArmor/AppStream scaffolding.
- `tests/test_arch.py` the executable dependency law.
