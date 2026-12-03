"""Where the app's data lives (spec 7.5).

Everything stays under the person's own data folders; no other location is
written. The layout mirrors the spec exactly so later migrations have one
place to reason about.
"""

from __future__ import annotations

import json
import os
from pathlib import Path


def data_dir() -> Path:
    """The main data folder: studio.db, models/, held_out/, codemaps/, logs/."""
    override = os.environ.get("LAS_DATA_DIR")
    if override:
        return Path(override)
    return Path.home() / ".local" / "share" / "local-agent-studio"


BACKUPS_DIR = "backups"  # copies made before each upgrade (spec 7.5)


def config_dir() -> Path:
    """Settings and the person's starters."""
    override = os.environ.get("LAS_CONFIG_DIR")
    if override:
        return Path(override)
    return Path.home() / ".config" / "local-agent-studio"


def cache_dir() -> Path:
    """The library cache."""
    override = os.environ.get("LAS_CACHE_DIR")
    if override:
        return Path(override)
    xdg = os.environ.get("XDG_CACHE_HOME")
    base = Path(xdg) if xdg else Path.home() / ".cache"
    return base / "local-agent-studio"


def _settings_path() -> Path:
    return config_dir() / "settings.json"


def read_models_dir_override() -> "Path | None":
    """The person's chosen models folder (ENG-12's move), if set."""
    try:
        value = json.loads(_settings_path().read_text()).get("models_dir")
        return Path(value) if value else None
    except (OSError, ValueError):
        return None


def set_models_dir_override(path) -> None:
    """Persist (or clear, with None) the chosen models folder."""
    settings = _settings_path()
    settings.parent.mkdir(parents=True, exist_ok=True)
    try:
        data = json.loads(settings.read_text())
    except (OSError, ValueError):
        data = {}
    if path:
        data["models_dir"] = str(path)
    else:
        data.pop("models_dir", None)
    settings.write_text(json.dumps(data))


def models_dir() -> Path:
    override = read_models_dir_override()
    if override:
        return override
    return data_dir() / "models"


def held_out_dir(project_id: str) -> Path:
    """Held-out acceptance checks live outside the project until assembly (T-07)."""
    return data_dir() / "held_out" / project_id


def codemap_dir(project_id: str) -> Path:
    return data_dir() / "codemaps" / project_id


def default_projects_root() -> Path:
    return Path.home() / "Projects"


def ensure_layout() -> None:
    for path in (data_dir(), config_dir(), cache_dir(), models_dir()):
        path.mkdir(parents=True, exist_ok=True)
