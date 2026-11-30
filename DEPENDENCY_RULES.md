# Dependency Rules

## 1. Allowed dependency direction

The graph is acyclic. The interface composes the engine; the engine never
imports the interface. Leaf utilities (`tokens`, `words`, `jsonio`,
`events`, `paths`) depend on nothing inside the package.

```
studio.ui ──▶ any studio module (composition only)
studio.build ──▶ adapters, blueprint, codemap, context, events, jsonio,
                 projects, runner, sandbox, stacks, tokens, words
studio.blueprint ──▶ adapters, jsonio, tokens
studio.connections ──▶ adapters, words
studio.context ──▶ blueprint, tokens
studio.codemap ──▶ tokens
studio.downloads ──▶ adapters, words
studio.engine_local ──▶ adapters, words
studio.models ──▶ catalog, words
studio.projects ──▶ blueprint, stacks
studio.runner ──▶ sandbox
studio.storage ──▶ events
everything else ──▶ leaves only
```

Enforced by `tests/test_arch.py::test_import_edges_are_declared` (every
relative or absolute import must be declared) and
`test_no_cycles_between_core_modules`.

## 2. Public versus private access

- Cross-module calls use the public names listed in `MODULE_MAP.md`.
- Private helpers (leading underscore) and module internals are not
  imported by other modules.
- Data access follows ownership: only `projects` writes `.studio/`; only
  `storage` touches the database; only `events` mutates the event chain.

## 3. Shared/platform code

- `tokens`, `words`, `jsonio`, `events`, `paths` are the shared
  foundation; each holds one stable concept (measurement, writing rules,
  parsing, the event chain, locations). No feature logic is parked there.
- `sandbox` is the platform boundary for process execution;
  `adapters` is the platform boundary for HTTP. Both are owned and
  intentionally narrow.

## 4. Forbidden dependencies

| Source | Forbidden target | Reason | Automated check |
|---|---|---|---|
| any core module | `studio.ui` | the engine must run headless (tests prove it) | `test_no_module_imports_the_interface` |
| any module except `studio.adapters` | urllib.request / http.client / socket | only the adapter layer speaks HTTP (SAF-3 design side) | `test_only_adapters_speak_http` |
| any module | `shell=True`, `os.system`, `popen` | argv arrays only; no free-form shell (SAF-1) | `test_no_free_form_shell_anywhere` |
| `studio.adapters` | build/blueprint/projects/... | adapters stay leaflike; engines never drive the product | `test_adapters_stay_leaflike` |

## 5. Circular dependency policy

Circular module dependencies are prohibited. `tests/test_arch.py` walks
the import graph and fails on any cycle. If two modules need each other,
extract the shared concept into the narrowest leaf.

## 6. Exceptions

| Exception | Scope | Rationale | Risk/mitigation | Owner | Review condition |
|---|---|---|---|---|---|
| (none recorded) | | | | | |
