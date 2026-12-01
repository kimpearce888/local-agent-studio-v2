"""What the packaging ships and where it installs (spec 8, DST-1).

packaging/ carries the real control files; this module carries the data
the packaging tests drift-check against, so the files and the code cannot
quietly diverge. The desktop entry's keys and the install paths are the
spec's own words.
"""

from __future__ import annotations

# The desktop entry's keys, in file order (packaging/desktop/*.desktop).
DESKTOP_KEYS = ("Name", "GenericName", "Comment", "Exec", "Icon",
                "Terminal", "Type", "Categories", "Keywords",
                "StartupNotify", "StartupWMClass")

# Where the package installs its files (spec 8's payload tree).
INSTALL_PATHS = (
    "/usr/share/applications",            # the desktop entry
    "/usr/share/metainfo",                # the AppStream metadata
    "/usr/share/mime/packages",           # the MIME type for blueprints
    "/usr/share/doc/local-agent-studio",  # the copyright and readme
)
