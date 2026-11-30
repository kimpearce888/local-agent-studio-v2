import unittest

from studio.words import BANNED_WORDS, format_message, is_clean, message, scan_for_banned_words
from studio.ui import screens


class TestBannedWords(unittest.TestCase):
    def test_scan_finds_standalone_words(self):
        text = "Set the token count and the temperature for the API call."
        found = scan_for_banned_words(text)
        self.assertIn("token", found)
        self.assertIn("temperature", found)
        self.assertIn("api", found)

    def test_scan_ignores_substrings(self):
        # 'tokenize' contains 'token' but the scan matches standalone words.
        self.assertEqual([], scan_for_banned_words("We tokenize nothing here"))

    def test_is_clean(self):
        self.assertTrue(is_clean("Press Start building to begin."))
        self.assertFalse(is_clean("The sandbox blocked the request."))


class TestMessageFormula(unittest.TestCase):
    def test_three_parts(self):
        msg = message(
            "The AI engine stopped.",
            "The computer ran out of memory.",
            "Choose a smaller AI model or close other apps, then press Try again.",
            "ENG-STOP",
        )
        self.assertEqual(msg["details"]["code"], "ENG-STOP")
        text = format_message(msg)
        self.assertIn("stopped", text)
        self.assertIn("memory", text)
        self.assertIn("Try again", text)
        # Codes appear only under Details.
        self.assertNotIn("ENG-STOP", text)


class TestScreensWordRules(unittest.TestCase):
    """AC-33: a scan of every default string finds none of the banned words."""

    def _iter_strings(self):
        for value in screens.MAIN_BUTTONS:
            yield value
        for item in screens.NAVIGATION.values():
            yield item["title"]
        for value in screens.JOB_TYPES:
            yield value
        for value in screens.PIECE_STATUS_WORDS.values():
            yield value
        for value in screens.PROJECT_STATUS_WORDS.values():
            yield value
        for screen in screens.SCREENS.values():
            for key, value in screen.items():
                if isinstance(value, str):
                    yield value
                elif isinstance(value, list):
                    yield from [v for v in value if isinstance(v, str)]
        for title, buttons in screens.NEEDS_YOU_FORMS.values():
            yield title
            yield from buttons
        for triple in screens.MESSAGES.values():
            yield from triple

    def test_no_banned_word_on_default_screens(self):
        offenders = []
        for text in self._iter_strings():
            for word in scan_for_banned_words(text):
                offenders.append((text, word))
        self.assertEqual([], offenders)

    def test_buttons_are_verbs_not_ok(self):
        for value in screens.MAIN_BUTTONS:
            self.assertNotIn("OK", value)
            self.assertNotIn("Submit", value)


if __name__ == "__main__":
    unittest.main()
