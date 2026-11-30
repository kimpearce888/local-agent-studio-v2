# Project Agent Instructions

This file records project-specific facts and commands. It supplements, and
does not silently replace, the user's Global AI Agent Development Standard.

## Required global standard

For software engineering tasks, load `agent-first-software-development` and
the relevant supporting skills. Apply recursive feature independence at
every meaningful capability boundary, adapted to this project's technology
(Python modular monolith with a GTK 4 interface layer). If the agent cannot
access global Skills, read the equivalent project-installed copy or follow
the summarized requirements in this file and report the limitation.

## Project identity

- Product/system: Local Agent Studio (PRD v4.0, spec v3.0 - in `docs/`)
- Project type: Linux desktop application (graphical only)
- Primary language(s): Python 3.10+
- Frameworks/runtime: GTK 4 + libadwaita via PyGObject (system packages);
  the engine core is standard-library only
- Build/package tooling: setuptools (pyproject); native .deb/.rpm (DST-1)
- Supported platforms: Linux desktop, Wayland and X11 (spec 8.5)
- Deployment/distribution model: native packages from signed repositories;
  no Flatpak, Flathub, Snap, AppImage or Docker (PRD D4)

## Architecture entry points

- Overview: `ARCHITECTURE.md`
- Module ownership map: `MODULE_MAP.md`
- Dependency rules: `DEPENDENCY_RULES.md`
- Architecture decisions: `docs/adr/`
- Executable checks: `tests/test_arch.py`

## Commands

- Setup: none (stdlib core); optional `pip install -e .[ui]` for the GUI
- Build: `python3 -m compileall -q studio`
- Format/lint: `python3 -m unittest discover -s tests` doubles as the gate
- Type/static checks: not wired yet (recorded in BUILD_STATUS)
- Focused tests: `bash scripts/run_tests.sh 'test_blueprint.py'`
- Full tests: `bash scripts/run_tests.sh`
- Run application: `python3 -m studio.ui.app` (needs a display + PyGObject)
- Package/release: scaffolding in `packaging/` (scripts pending, recorded)
- Architecture checks: `python3 tests/test_arch.py`

Do not invent commands. Verify them from the repository and update this
section when they change.

## Project-specific constraints

- Data retention/deletion: all app data under the person's data folders
  (`studio/paths.py`); projects are ordinary folders; deleting app data is
  a separate explicit operation (SYS-8/RES-8), never bundled with code
  removal.
- Security/privacy: no telemetry, no account, nothing leaves the computer
  except person-approved model/library downloads (PRD 12). Keys are env-var
  references, never stored values.
- Performance: no helper session may exceed its working-space budget
  (BLD-3); the interface must never block on the main loop.
- Compatibility: the engine core must run on Python 3.10+ with zero
  third-party imports so tests run in any environment.
- Offline/network constraints: only `studio/adapters` may open network
  connections (enforced by `tests/test_arch.py`).
- Licensing/dependency constraints: no third-party runtime dependencies in
  the core; the licence decision is the product owner's (PRD OQ-1) and no
  LICENSE file ships until then.

## Working rules

- Inspect the current architecture and working tree before editing.
- Preserve unrelated user changes.
- Work inside the owning module and use public contracts only.
- Keep dependencies explicit and avoid cycles; `tests/test_arch.py` fails
  the build on undeclared edges, cycles, or shell/network in the engine.
- Run the narrowest relevant tests first, then impacted integration and
  architecture checks.
- Report actual commands and outcomes; distinguish passed, failed, blocked,
  skipped, and not run.
- Never mark a capability complete without a test that exercises it;
  record environment-blocked verifications explicitly instead.
- Words that never appear on default screens (spec 3.2) are enforced by
  `tests/test_words.py`; add new interface strings to `studio/ui/screens.py`
  as data, never inline in widgets.
