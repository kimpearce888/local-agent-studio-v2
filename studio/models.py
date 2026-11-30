"""The AI models screen's data layer (S17, spec 6.3): what is on disk,
what the catalog offers, and what this computer can honestly run.

The catalog carries no untested entries (catalog.load_catalog drops them);
this module pairs what the person has downloaded with what the catalog
offers, labels each one in plain words (Works well / Works but slowly /
Too big for this computer), and reports the state of files in the models
folder - including leftovers a crashed download may have left.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .catalog import CatalogEntry, fit_label, load_catalog, memory_needed_gb
from .words import message as plain_message

GGUF_MAGIC = b"GGUF"

_QUANT = re.compile(r"\b(Q[2-8]_[A-Z0-9_]+|IQ[1-4]_[A-Z0-9_]+)\b")
_PARAMS = re.compile(r"\b(\d+(?:\.\d+)?)[bB]\b")


@dataclass
class ModelFile:
    name: str
    path: Path
    size_bytes: int
    is_gguf: bool
    quant: str = ""
    params: str = ""


def inspect_file(path: Path) -> ModelFile:
    """One file in the models folder, read shallowly (magic bytes only)."""
    name = path.name
    size = path.stat().st_size
    is_gguf = False
    try:
        with open(path, "rb") as handle:
            is_gguf = handle.read(4) == GGUF_MAGIC
    except OSError:
        is_gguf = False
    quant_match = _QUANT.search(name)
    params_match = _PARAMS.search(name)
    return ModelFile(
        name=name,
        path=path,
        size_bytes=size,
        is_gguf=is_gguf,
        quant=quant_match.group(1) if quant_match else "",
        params=params_match.group(1) if params_match else "",
    )


def scan_models(models_dir: Path) -> list:
    """Every model file present, GGUF first by size; .part files flagged."""
    found = []
    directory = Path(models_dir)
    if not directory.exists():
        return []
    for path in sorted(directory.iterdir(), key=lambda p: (-p.stat().st_size, p.name)):
        if not path.is_file():
            continue
        if path.name.endswith(".part"):
            found.append(
                {
                    "kind": "unfinished",
                    "name": path.name,
                    "size_bytes": path.stat().st_size,
                    "note": "A download that didn't finish. Press Download to finish it.",
                }
            )
            continue
        model = inspect_file(path)
        if not model.is_gguf:
            found.append(
                {
                    "kind": "not-a-model",
                    "name": model.name,
                    "size_bytes": model.size_bytes,
                    "note": "This file is not a model file.",
                }
            )
            continue
        found.append(
            {
                "kind": "model",
                "name": model.name,
                "size_bytes": model.size_bytes,
                "size_gb": round(model.size_bytes / 1024**3, 1),
                "quant": model.quant,
                "params": model.params,
            }
        )
    return found


def pair_entries(models_dir: Path, entries: list) -> dict:
    """Catalog entries by file name -> present or missing on disk."""
    present = {p.name for p in Path(models_dir).glob("*") if p.is_file()}
    return {
        entry.id: entry.file_name in present for entry in entries
    }


def model_rows(entries: list, models_dir: Path, usable_gb: float, wps: float,
               working_space: int) -> list:
    """The S17 list: one row per catalog entry, honestly labelled.

    Without a measured speed (wps <= 0) the memory verdict stands alone:
    too-big stays too-big, and everything else says the speed is not
    measured on this computer yet. No speed is ever invented.
    """
    on_disk = pair_entries(models_dir, entries)
    rows = []
    for entry in entries:
        if wps and wps > 0:
            label = fit_label(entry, usable_gb, wps, working_space)
        else:
            needed = memory_needed_gb(entry, working_space)
            label = (
                "Too big for this computer"
                if needed > usable_gb
                else "Fits; speed not measured here yet"
            )
        rows.append(
            {
                "id": entry.id,
                "name": entry.name,
                "tier": entry.tier,
                "good_for": entry.good_for,
                "size_gb": entry.size_gb(),
                "licence": entry.licence_plain,
                "fit": label,
                "needed_gb": memory_needed_gb(entry, working_space),
                "downloaded": on_disk.get(entry.id, False),
            }
        )
    too_big = "Too big for this computer"
    rows.sort(key=lambda r: (not r["downloaded"], r["fit"] == too_big))
    return rows


def load_entries(catalog_path: Path) -> tuple:
    """Entries plus a plain-word note about what was left out."""
    entries = load_catalog(catalog_path)
    raw_count = len(_raw_count(catalog_path))
    dropped = raw_count - len(entries)
    note = ""
    if dropped:
        note = (
            f"{dropped} catalog entries are hidden until their build-test "
            "results pass."
        )
    return entries, note


def _raw_count(catalog_path: Path) -> list:
    import json

    raw = json.loads(Path(catalog_path).read_text())
    return raw.get("models", [])


def missing_file_message(entry: CatalogEntry) -> dict:
    """Pressing Start with the model file not on disk (6.3)."""
    return plain_message(
        "The model file isn't on this computer yet.",
        f"{entry.name} is in the catalog but not in the models folder.",
        "Press Download, or choose a model that is already here.",
        "MODEL-NOT-ON-DISK",
    )
