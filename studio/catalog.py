"""The curated model catalog (spec 7.6, ENG-5, ENG-8) and fit labels
(spec 6.2). Entries ship only once the hardware benchmark has run -
ENG-8's build_tests gate keeps untested models out of the catalog.

An entry without passing build-test results is never shown. No model names
live in code: the catalog is data (shipped as JSON), loaded here.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

CACHE_BITS_GB = {"16": 0.0, "8": 0.0}  # sizing helper; the rule lives in fit()


@dataclass
class CatalogEntry:
    id: str
    name: str  # plain name
    tier: str  # Faster | Balanced | Best quality
    good_for: str
    programming_languages: list
    languages: list
    file_name: str
    size_bytes: int
    sha256: str
    source_url: str
    window_tokens: int
    licence_name: str
    licence_plain: str
    build_tests: dict = field(default_factory=dict)  # stage -> {pass, date, version}

    def size_gb(self) -> float:
        return round(self.size_bytes / 1024**3, 1)

    def tested(self) -> bool:
        required = ("blueprint", "checks_written", "pieces_built", "edit_format")
        return all(self.build_tests.get(stage, {}).get("pass") for stage in required)


def load_catalog(path: Path) -> list:
    """Load entries from a catalog JSON file; untested entries are dropped."""
    raw = json.loads(Path(path).read_text())
    entries = []
    for item in raw.get("models", []):
        entry = CatalogEntry(
            id=item["id"],
            name=item["name"],
            tier=item["tier"],
            good_for=item["good_for"],
            programming_languages=item.get("programming_languages", []),
            languages=item.get("languages", []),
            file_name=item["file_name"],
            size_bytes=int(item["size_bytes"]),
            sha256=item["sha256"],
            source_url=item["source_url"],
            window_tokens=int(item["window_tokens"]),
            licence_name=item.get("licence_name", ""),
            licence_plain=item.get("licence_plain", ""),
            build_tests=item.get("build_tests", {}),
        )
        if entry.tested():
            entries.append(entry)
    return entries


def look_for_models(models_root, entries: list) -> list:
    """S19's 'Look for new models' (off by default): files in the models
    folder that no catalog entry claims. Returns what was found, with
    sizes; nothing is added to the catalog by a scan."""
    known = {entry.file_name for entry in entries}
    found = []
    root = Path(models_root)
    if not root.exists():
        return found
    for path in sorted(root.iterdir()):
        if path.is_file() and path.name not in known:
            found.append({"name": path.name,
                          "size_bytes": path.stat().st_size})
    return found


def cache_gb(window_tokens: int, bits: int = 16) -> float:
    """Rough cache cost of a working space (the 6.1 note, not an invoice)."""
    # Empirically the KV cache for a modest window is a few hundred MB;
    # the rule that matters is: never 4-bit (spec 6.1).
    per_1k_tokens_gb = 0.03 if bits == 16 else 0.017
    return round(window_tokens / 1000 * per_1k_tokens_gb, 2)


def memory_needed_gb(entry: CatalogEntry, working_space: int, bits: int = 16) -> float:
    """File size plus the cache for the working space plus 1 GB (spec 6.2)."""
    return round(entry.size_gb() + cache_gb(working_space, bits) + 1.0, 1)


def predicted_wps(test_wps: float, test_size_gb: float, model_size_gb: float) -> float:
    """Measured speed scaled by model size (spec 6.2)."""
    if test_wps <= 0 or test_size_gb <= 0 or model_size_gb <= 0:
        return 0.0
    return test_wps * test_size_gb / model_size_gb


def fit_label(entry: CatalogEntry, usable_gb: float, wps: float, working_space: int) -> str:
    """Works well / Works but slowly / Too big for this computer (spec 6.2)."""
    needed = memory_needed_gb(entry, working_space)
    if needed <= usable_gb * 0.8 and wps >= 8:
        return "Works well"
    if needed <= usable_gb and wps >= 2:
        return "Works but slowly"
    return "Too big for this computer"


def recommend(entries: list, usable_gb: float, wps: float, working_space: int) -> dict:
    """Balanced/Faster/Best quality picks per spec 6.2."""
    scored = []
    for entry in entries:
        label = fit_label(entry, usable_gb, wps, working_space)
        scored.append((entry, label))

    def working(item):
        return item[1] in ("Works well", "Works but slowly")

    balanced_ok = [e for e, l in scored if l == "Works well" and e.tier == "Balanced"]
    if not balanced_ok:
        balanced_ok = [e for e, l in scored if l == "Works but slowly" and e.tier == "Balanced"]
    faster_ok = [e for e, l in scored if l == "Works well" and e.tier == "Faster"] or [
        e for e, l in scored if working((e, l)) and e.tier == "Faster"
    ]
    best_ok = [e for e, l in scored if l != "Too big for this computer" and e.tier == "Best quality"]
    return {
        "Balanced": balanced_ok[0] if balanced_ok else None,
        "Faster": faster_ok[0] if faster_ok else None,
        "Best quality": max(best_ok, key=lambda e: e.size_bytes) if best_ok else None,
    }
