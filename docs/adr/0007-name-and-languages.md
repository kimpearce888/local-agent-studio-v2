# ADR-0007: Keep the name, ship English first

- Status: Accepted (owner-delegated decision; the owner may veto)
- Date: 2026-12-02
- Decides: PRD OQ-2 (the product name), OQ-3 (languages at release)

## Context

OQ-2 and OQ-3 are cheap to flip-flop and expensive to flip-flop late:
the name appears in the desktop file (`io.github.kimpearce888.local-
agent-studio`), the AppStream metadata, the package names, the data
folders (`~/.local/share/local-agent-studio/`) and every document; the
language list decides how much of the wording layer must be hardened
before release. The spec's wording-as-data design (every screen string
is a data row, banned-word-scanned) means translations have a real
home once someone decides to make them - and means nothing blocks on
that decision.

## Decision

- **OQ-2: the product name is "Local Agent Studio" and stays.** It is
  accurate (a local studio where small software gets built), plain,
  and already woven through every artifact; renaming buys nothing the
  goal needs and costs a data-migration story no user asked for.
- **OQ-3: English ships; nothing else, yet.** Requests in any language
  are accepted and answered in kind (SYS-6's partial), but the
  interface ships in English only until after the model catalog has
  its first entries and a recorded human session exists - the two
  gates that prove the core goal. The wording layer (views.py LABELS,
  screens.SCREENS) is the single place to translate when that happens.

## Consequences

- No desktop-file, metainfo or data-path churn; the domain stays
  `io.github.kimpearce888.local-agent-studio`.
- SYS-6 stays partial and honest in `docs/traceability.md` until a
  translation pass plus IBus/Fcitx testing happens.
- If the owner later renames the product, this ADR is where the
  migration scope (data folders, desktop ids, package names) is
  already written down.
