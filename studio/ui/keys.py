"""The keyboard map (spec 10.1, SYS-5 partial): every shortcut, listed
and changeable, plus CODE-1's Open-in-my-editor action.

The map is data so the Keyboard shortcuts window can render it and the
window can bind the same table. Nothing depends on a shortcut alone -
every action also exists as a button, a menu item or a context command,
so a keyboard-only person and a screen-reader user reach the same place.

Templates are whole-string literals formatted with ``str.format`` so the
app carries the spec's sentence in one piece; the spec's example values
live in the docstrings of the builders that render them.
"""

from __future__ import annotations

# spec 10.1 - the action and its keys, in the window's order.
SHORTCUTS = (
    ("Make a blueprint (Home), Start building (Blueprint)", ("Ctrl+Enter",)),
    ("New request", ("Ctrl+N",)),
    ("Search", ("Ctrl+F",)),
    ("Settings", ("Ctrl+,",)),
    ("Help", ("F1",)),
    ("Keyboard shortcuts", ("Ctrl+?",)),
    ("Run the software", ("Ctrl+R",)),
    ("Pause after this piece", ("Ctrl+.",)),
    ("Open in my editor", ("Ctrl+Shift+E",)),
    ("Undo and redo", ("Ctrl+Z", "Ctrl+Shift+Z")),
    ("Move the selected piece earlier or later", ("Alt+Up", "Alt+Down")),
    ("Switch between Map and the lists", ("Ctrl+M",)),
    ("Fit the Map to the window", ("Ctrl+0",)),
    ("Zoom the Map", ("Ctrl++", "Ctrl+-")),
    ("Next region", ("F6",)),
    ("Quit", ("Ctrl+Q",)),
)

WINDOW_TITLE = "Keyboard shortcuts"
WINDOW_INTRO = (
    "All shortcuts are listed in the Keyboard shortcuts window and can "
    "be changed."
)
WINDOW_NOTE = "Nothing depends on a shortcut alone."

# spec 10.2 - linking pieces from the keyboard opens a picker.
LINK_COMMAND = "Link to..."

# spec 10.2 - the Map also exists as lists, for keyboard and screen readers.
MAP_LISTS_COMMAND = "Show the blueprint as lists"

MAP_SUMMARY_TMPL = "Map of {parts} parts and {pieces} pieces. Piece {n} of {pieces}."


def map_summary(parts: int, pieces: int, n: int) -> str:
    """The Map's spoken summary, e.g. 'Map of 4 parts and 11 pieces.
    Piece 4 of 11.'"""
    return MAP_SUMMARY_TMPL.format(parts=parts, pieces=pieces, n=n)


PIECE_LINE_TMPL = (
    "Piece {n} of {total}: {title}. Part: {part}. Status: {status}. "
    "Uses {uses} contracts."
)


def piece_line(n: int, total: int, title: str, part: str, status: str,
               uses: int) -> str:
    """One piece's spoken line, e.g. 'Piece 4 of 11: Saving orders to the
    database. Part: Data. Status: Building. Uses 2 contracts.'"""
    return PIECE_LINE_TMPL.format(n=n, total=total, title=title, part=part,
                                  status=status, uses=uses)


# The bound rows: action name on the application, and the map row it
# carries. Unbound rows stay in the table (nothing depends on a shortcut
# alone - every action also exists as a button or menu item).
BOUND_ROWS = {
    "New request": "app.new-request",
    "Search": "app.search",
    "Settings": "app.settings",
    "Help": "app.help",
    "Keyboard shortcuts": "app.shortcuts",
    "Run the software": "app.run",
    "Switch between Map and the lists": "app.map",
    "Quit": "app.quit",
    "Make a blueprint (Home), Start building (Blueprint)": "app.primary",
}


def gtk_accel(key: str) -> str:
    """The GTK accel string for a map key, e.g. 'Ctrl+N' -> '<Primary>N'.

    GTK's accelerator parser wants keyval names, not punctuation: the
    main Enter key is 'Return' (not 'Enter'), and ',', '.', '?' are
    'comma', 'period' and 'question'.
    """
    if key.endswith("++"):
        return "<Primary>plus"
    if key.endswith("+-"):
        return "<Primary>minus"
    *mods, k = key.split("+")
    if k.lower() in ("enter", "return"):
        k = "Return"
    punct = {",": "comma", ".": "period", "?": "question"}
    k = punct.get(k, k)
    names = {"CTRL": "<Primary>", "SHIFT": "<Shift>", "ALT": "<Alt>"}
    return "".join(names[m.upper()] for m in mods) + k


def norm_accel(accel: str) -> str:
    """One canonical form for a GTK accel, so a round trip compares equal:
    GTK reads '<Primary>' back as '<Control>' and keeps case loosely."""
    return accel.lower().replace("<primary>", "<control>")


def window_rows() -> list:
    """The Keyboard shortcuts window's rows: every map row, bound or not."""
    return [{"action": action, "keys": list(accels),
             "bound": BOUND_ROWS.get(action, "")}
            for action, accels in SHORTCUTS]
