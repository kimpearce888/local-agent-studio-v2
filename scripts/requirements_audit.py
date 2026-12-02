#!/usr/bin/env python3
"""The requirements audit: every numbered requirement in the PRD and the
spec must have a home somewhere in the repository.

Families audited:
- PRD (docs/prd-v4.0.md): ENG-n, SAF-n, CHG-n, COM-n, OQ-n, Dn
- spec (docs/spec-v3.0.md): REQ-n, BPR-n, BLD-n, RES-n, CODE-n, SYS-n,
  T-nn, DST-nn, BP-nn, AC-nn (the screen sections' quoted elements are
  the spec_audit's job; this is the requirement IDs' job)

A requirement 'has a home' when its ID appears outside the two source
documents: in code, tests, scripts, packaging, architecture docs, the
README or the status ledger. A miss means nobody ever tied that
requirement to the work. A deferral is legitimate only when it is
recorded with the ID where the ledger can see it (BUILD_STATUS /
README 'What is not done') - a deferred requirement with its ID in the
ledger has a home, by definition.

Noise families are excluded on purpose: SHA-256, GTK-4 and model names
are not requirement IDs.

Exit 0 when every ID has a home; exit 1 with the miss list otherwise.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRD = ROOT / "docs" / "prd-v4.0.md"
SPEC = ROOT / "docs" / "spec-v3.0.md"
SELF = Path(__file__).resolve()

SKIP_TOP = {"build", ".git", ".github"}  # only as the first path part
SKIP_ANY = {"__pycache__"}  # at any depth
TEXT_SUFFIXES = {".py", ".md", ".sh", ".yml", ".yaml", ".xml", ".toml",
                 ".spec", ".txt", ".desktop"}

PRD_ID = re.compile(r"\b(?:ENG|SAF|CHG|COM|OQ)-\d+\b")
PRD_BARE_D = re.compile(r"\bD\d+\b")
SPEC_ID = re.compile(r"\b(?:REQ|BPR|BLD|RES|CODE|SYS|T|DST|BP|AC)-\d+\b")


def corpus() -> dict:
    """Every text file that can be a requirement's home, keyed by path."""
    files = {}
    for path in sorted(ROOT.rglob("*")):
        rel = path.relative_to(ROOT)
        if path.is_dir():
            continue
        if path == SELF:
            continue
        if rel.parts[0] in SKIP_TOP:
            continue
        if any(part in SKIP_ANY for part in rel.parts):
            continue
        if rel in (PRD.relative_to(ROOT), SPEC.relative_to(ROOT)):
            continue
        if path.suffix in TEXT_SUFFIXES:
            try:
                files[str(rel)] = path.read_text(errors="replace")
            except OSError:
                pass
    return files


def ids_from(text: str, *patterns: re.Pattern) -> set:
    found = set()
    for pattern in patterns:
        found.update(pattern.findall(text))
    return found


def main() -> int:
    files = corpus()
    required = ids_from(PRD.read_text(), PRD_ID, PRD_BARE_D)
    required |= ids_from(SPEC.read_text(), SPEC_ID)

    # one indexed search instead of a full scan per ID
    homes = {}
    for rel, text in files.items():
        for ident in ids_from(text, PRD_ID, PRD_BARE_D, SPEC_ID):
            homes.setdefault(ident, []).append(rel)
    misses = sorted(required - set(homes))
    total = len(required)
    print(f"requirements audit: {total} numbered requirements, "
          f"{total - len(misses)} with a home, {len(misses)} missed")
    for ident in sorted(required & set(homes)):
        where = homes[ident]
        print(f"  ok   {ident:<8} -> {where[0]}"
              + (f" (+{len(where) - 1} more)" if len(where) > 1 else ""))
    if misses:
        print("misses (nobody tied these to the work):")
        for ident in misses:
            print(f"  MISS {ident}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
