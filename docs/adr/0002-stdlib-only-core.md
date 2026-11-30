# ADR-0002: The engine core is standard-library only

- Status: Accepted
- Date: 2026-11-30

## Context

The product must be verifiable in minimal environments (CI containers,
this build sandbox) and must make no secret of environment limits. The
reference engine's history shows dependency drift and environment-specific
failures cost sessions; the sandbox, the runner and the event chain must
be testable without network access or GUI libraries.

## Decision

- `studio` (except `studio.ui`) imports only the Python standard library.
- Tests use `unittest` and a local loopback mock server (never an external
  service). `requests`, `pydantic`, tree-sitter and similar stay out; the
  code map uses `ast` for Python and documented pattern fallbacks for
  other languages until the packaged parsers land (spec 6.6's fallback
  path is the designed behavior).
- sqlite3 (stdlib) with WAL mode; git is the system binary for history
  (spec 7.5 keeps projects as normal git folders).

## Consequences

- Token counting is the documented characters/3.5 estimate until an engine
  exposes a counting call (`TokenCounter` switches automatically and
  demotes exactness honestly).
- Tree-sitter-grade parsing arrives later behind the same `codemap`
  contract; the incremental hash-based rebuild already works.

## Compliance

No new dependency may enter the core without an ADR amendment and a
stated trade-off (GAADS section 10).
