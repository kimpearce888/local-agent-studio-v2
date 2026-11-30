import unittest

from studio.ui import screens
from studio.ui.app import HAVE_GTK, require_gtk
from studio.ui.screens import NEEDS_YOU_FORMS, PROJECT_STATUS_WORDS, size_word, sidebar_status


class TestScreenInventory(unittest.TestCase):
    def test_all_26_screens_exist(self):
        """The spec's screen inventory (S1-S26) is complete."""
        expected = {f"S{i}" for i in range(1, 27)}
        self.assertEqual(expected, set(screens.SCREENS))

    def test_navigation_matches_spec(self):
        self.assertEqual(["Home", "Projects", "Starters", "AI models"],
                         [screens.NAVIGATION[k]["title"] for k in ("home", "projects", "starters", "models")])

    def test_needs_you_forms_have_buttons(self):
        for title, buttons in NEEDS_YOU_FORMS.values():
            self.assertTrue(title)
            self.assertTrue(buttons)
            for button in buttons:
                self.assertNotIn("OK", button)

    def test_every_status_has_a_word(self):
        """Status is never shown by colour alone (spec 10.4)."""
        for state, word in PROJECT_STATUS_WORDS.items():
            self.assertTrue(word)


class TestViewLogic(unittest.TestCase):
    def test_sidebar_status_row(self):
        text = sidebar_status("Bakery orders", 4, 11)
        self.assertEqual("Bakery orders · Piece 4 of 11 · Show", text)

    def test_progress_line(self):
        text = screens.progress_line(4, 11, "Saving orders")
        self.assertEqual("Piece 4 of 11: Saving orders", text)

    def test_size_meter_words(self):
        self.assertEqual("Fits comfortably", size_word(100, 1000))
        self.assertEqual("Almost full", size_word(700, 1000))
        self.assertIn("Too big", size_word(900, 1000))


class TestGtkAvailability(unittest.TestCase):
    def test_app_is_honest_without_gtk(self):
        """In a headless environment the interface says so instead of pretending."""
        if HAVE_GTK:
            self.skipTest("GTK is available in this environment")
        with self.assertRaises(RuntimeError) as ctx:
            require_gtk()
        self.assertIn("desktop libraries", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
