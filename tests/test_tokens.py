import unittest

from studio.tokens import TokenCounter, estimate_tokens, pages, word_range


class TestEstimates(unittest.TestCase):
    def test_estimate_positive_and_margin(self):
        text = "a" * 350  # 350/3.5 = 100 tokens; with margin > 100
        self.assertGreater(estimate_tokens(text), 100)

    def test_empty(self):
        self.assertEqual(0, estimate_tokens(""))

    def test_pages(self):
        # 700 tokens is about one page (500 words).
        self.assertEqual(1, pages(700))
        self.assertEqual(0, pages(0))

    def test_word_range_never_shows_tokens(self):
        text = word_range(2000)
        self.assertNotIn("token", text)
        self.assertTrue(text.startswith("about "))


class TestCounter(unittest.TestCase):
    def test_fallback_is_estimate(self):
        counter = TokenCounter()
        self.assertFalse(counter.exact_available)
        self.assertGreater(counter.count("hello world"), 0)

    def test_exact_then_fallback_on_error(self):
        class Boom:
            def __call__(self, text):
                raise RuntimeError("no counting call here")

        counter = TokenCounter(Boom())
        self.assertTrue(counter.exact_available)
        value = counter.count("hello")
        self.assertFalse(counter.exact_available)
        self.assertGreater(value, 0)

    def test_exact_used_when_available(self):
        counter = TokenCounter(lambda text: 42)
        self.assertEqual(42, counter.count("anything"))


if __name__ == "__main__":
    unittest.main()
