"""The keyboard map (spec 10.1) as data, and its window texts."""

from __future__ import annotations

import unittest

from studio.ui import keys


class TestShortcutTable(unittest.TestCase):
    def test_every_row_has_action_and_keys(self):
        for action, key_list in keys.SHORTCUTS:
            assert action and action[0].isupper()
            assert key_list and all(k for k in key_list)

    def test_the_table_lists_every_spec_shortcut(self):
        flat = [k for _a, ks in keys.SHORTCUTS for k in ks]
        for expected in ("Ctrl+Enter", "Ctrl+N", "Ctrl+F", "Ctrl+,", "F1",
                         "Ctrl+?", "Ctrl+R", "Ctrl+.", "Ctrl+Shift+E",
                         "Ctrl+Z", "Ctrl+Shift+Z", "Alt+Up", "Alt+Down",
                         "Ctrl+M", "Ctrl+0", "Ctrl++", "Ctrl+-", "Ctrl+Q"):
            assert expected in flat, expected

    def test_undo_and_redo_share_a_row(self):
        rows = dict(keys.SHORTCUTS)
        assert rows["Undo and redo"] == ("Ctrl+Z", "Ctrl+Shift+Z")

    def test_window_texts_are_honest(self):
        assert keys.WINDOW_TITLE == "Keyboard shortcuts"
        assert "can be changed" in keys.WINDOW_INTRO
        assert "Nothing depends on a shortcut alone" in keys.WINDOW_NOTE


class TestMapA11yLines(unittest.TestCase):
    def test_map_summary_matches_the_spec_example(self):
        line = keys.map_summary(parts=4, pieces=11, n=4)
        assert line == "Map of 4 parts and 11 pieces. Piece 4 of 11."

    def test_piece_line_matches_the_spec_example(self):
        line = keys.piece_line(n=4, total=11, title="Saving orders to the "
                               "database", part="Data", status="Building",
                               uses=2)
        assert line == ("Piece 4 of 11: Saving orders to the database. "
                        "Part: Data. Status: Building. Uses 2 contracts.")

    def test_the_lists_command_exists_next_to_the_map(self):
        assert keys.MAP_LISTS_COMMAND == "Show the blueprint as lists"
        assert keys.LINK_COMMAND == "Link to..."


class TestBindings(unittest.TestCase):
    """10.1: the map is data; the window binds rows from the same table."""

    def test_gtk_accel_translation(self):
        assert keys.gtk_accel("Ctrl+N") == "<Primary>N"
        assert keys.gtk_accel("Ctrl+Shift+E") == "<Primary><Shift>E"
        assert keys.gtk_accel("Alt+Up") == "<Alt>Up"
        assert keys.gtk_accel("F1") == "F1"
        assert keys.gtk_accel("Ctrl++") == "<Primary>plus"
        assert keys.gtk_accel("Ctrl+-") == "<Primary>minus"
        # GTK's parser wants keyval names, not punctuation or 'Enter'.
        assert keys.gtk_accel("Ctrl+Enter") == "<Primary>Return"
        assert keys.gtk_accel("Ctrl+,") == "<Primary>comma"
        assert keys.gtk_accel("Ctrl+?") == "<Primary>question"
        assert keys.gtk_accel("Ctrl+.") == "<Primary>period"

    def test_norm_accel_makes_the_round_trip_compare_equal(self):
        # GTK reads '<Primary>' back as '<Control>' (seen on CI).
        assert keys.norm_accel("<Primary>Return") == "<control>return"
        assert keys.norm_accel("<Control>Return") == "<control>return"

    def test_window_rows_list_every_row_and_mark_the_bound(self):
        rows = keys.window_rows()
        assert len(rows) == len(keys.SHORTCUTS)
        bound = [r for r in rows if r["bound"]]
        assert bound, "the window binds at least the navigation rows"
        for row in bound:
            assert row["bound"] in keys.BOUND_ROWS.values()
        # Ctrl+Q carries Quit; Ctrl+Enter carries the primary action.
        quit_row = [r for r in rows if r["action"] == "Quit"][0]
        assert quit_row["bound"] == "app.quit"
        assert quit_row["keys"] == ["Ctrl+Q"]
