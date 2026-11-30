# ADR-0001: The stack follows the PRD's decided architecture

- Status: Accepted
- Date: 2026-11-30
- Deciders: engineering (this session), per PRD section 14

## Context

The product definition is PRD v4.0 ("Rewritten for autonomous software
building; replaces version 3.0"), with the matching Product Specification
v3.0. Section 14 lists the toolkit as decided, not proposed: GTK 4 and
libadwaita, written in Python 3 with PyGObject; GtkSourceView 5 for the
code viewer; VTE for run output; llama.cpp as the built-in engine; native
.deb/.rpm packages.

A sibling repository (`kimpearce888/local-agent-studio`) holds an earlier
product line (a multi-agent desktop environment, Rust-first, per a
delivery mandate). It is a different product definition and remains
untouched; this repository implements the PRD v4.0 product.

## Decision

- Python 3.10+ for the whole product, GTK 4/libadwaita for the interface
  (PRD D3), with the interface layer isolated behind `studio.ui`.
- The engine core (`studio` minus `studio.ui`) imports no third-party
  packages, so every build decision is testable anywhere (see ADR-0002).
- No web view, no Electron, no Rust core in this repository.

## Consequences

- The GTK code cannot run in a headless build sandbox; the interface is
  verified by data-level tests (wording, inventory, view logic) plus the
  honest `HAVE_GTK` guard. On-display verification stays a recorded gap
  until a display is available.
- PyGObject comes from the system at runtime (DST-1 packaging), never pip.

## Compliance with the standard

Modular monolith, ports/adapters for engines, contract-driven blueprint
work, executable fitness functions (`tests/test_arch.py`).
