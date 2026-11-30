"""The GTK 4 / libadwaita interface layer.

Import ``studio.ui.app`` only when a display exists; the wording lives in
``screens`` as plain data so it is checkable everywhere.
"""

from . import screens  # noqa: F401  (always importable)

__all__ = ["screens"]
