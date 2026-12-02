"""Local Agent Studio - the desktop app that plans and builds software locally.

The engine core (``studio`` minus ``studio.ui``) is standard-library only so
that every build decision can be tested anywhere. The GTK 4 / libadwaita
interface (``studio.ui``) imports PyGObject from the system at runtime, per
PRD section 14 (D3: native GTK 4, no web view, no Electron).
"""

__version__ = "1.13.0"
