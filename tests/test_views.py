"""Tests for the view text builders (headless): the strings the widgets
will show, checked against the writing rules before any display exists."""

import unittest

from studio.ui import screens, views
from studio.words import scan_for_banned_words


def review():
    """A small review view-model built by hand (no engine needed)."""
    from studio.ui.flows import BlueprintReview, PieceView

    return BlueprintReview(
        name="Bakery orders",
        goal="Track orders",
        features=["a customer list", "a weekly summary"],
        non_goals=["no shop front"],
        parts=[{"name": "Records", "purpose": "keep orders", "depends_on": []}],
        pieces=[
            PieceView(
                label="Piece 1", title="Keep orders", purpose="store and list orders",
                size_word="a small piece", estimate="about 10 to 15 minutes",
            ),
            PieceView(
                label="Piece 2", title="Weekly summary", purpose="sum the week",
                size_word="a small piece", estimate="about 5 to 10 minutes",
            ),
        ],
        criteria=["orders survive a restart"],
        assumptions=["one bakery uses it"],
        strategy_word="layer by layer",
        size_class="Small",
        stack_name="Python command-line",
        estimate_text="about 15 to 25 minutes",
    )


def model_row(**overrides):
    row = {
        "id": "m1",
        "name": "Test Model",
        "tier": "Balanced",
        "good_for": "everyday scripts",
        "size_gb": 2.0,
        "licence": "Open licence; keep the notice.",
        "fit": "Works well",
        "needed_gb": 3.7,
        "downloaded": False,
    }
    row.update(overrides)
    return row


class TestWritingRules(unittest.TestCase):
    def test_every_fixed_string_is_clean(self):
        for key, text in views.LABELS.items():
            self.assertEqual([], scan_for_banned_words(text), f"LABELS[{key}]")

    def test_model_row_texts_are_clean(self):
        texts = views.model_row_texts(model_row())
        joined = " ".join(str(value) for value in texts.values())
        self.assertEqual([], scan_for_banned_words(joined))

    def test_review_texts_are_clean(self):
        texts = views.review_screen_texts(review())
        parts = [texts["title"], texts["goal"], texts["strategy"], texts["estimate"]]
        parts += [p["line"] for p in texts["pieces"]]
        self.assertEqual([], scan_for_banned_words(" ".join(parts)))


class TestModelRowTexts(unittest.TestCase):
    def test_row_texts_shape(self):
        texts = views.model_row_texts(model_row())
        self.assertEqual("Test Model", texts["title"])
        self.assertEqual("Balanced, good for everyday scripts", texts["purpose"])
        self.assertEqual(
            "2.0 GB on disk; about 3.7 GB of memory while running", texts["size"]
        )
        self.assertEqual("Download", texts["button"])
        self.assertFalse(texts["downloaded"])

    def test_downloaded_row_button(self):
        texts = views.model_row_texts(model_row(downloaded=True))
        self.assertEqual("On this computer", texts["button"])
        self.assertTrue(texts["downloaded"])

    def test_no_licence_line_when_blank(self):
        texts = views.model_row_texts(model_row(licence=""))
        self.assertEqual("", texts["licence"])


class TestReviewTexts(unittest.TestCase):
    def test_review_lines(self):
        texts = views.review_screen_texts(review())
        self.assertEqual("Goal: Track orders", texts["goal"])
        self.assertEqual(
            "Built layer by layer, as a Small project (Python command-line)",
            texts["strategy"],
        )
        self.assertEqual("The whole job: about 15 to 25 minutes", texts["estimate"])
        self.assertEqual("Piece 1: Keep orders - a small piece, about 10 to 15 minutes",
                         texts["pieces"][0]["line"])
        self.assertTrue(texts["start_enabled"])

    def test_start_disabled_with_problems(self):
        r = review()
        r.problems = ["The plan does not say which technology to use."]
        texts = views.review_screen_texts(r)
        self.assertFalse(texts["start_enabled"])


class TestScreenTexts(unittest.TestCase):
    def test_models_screen_empty_honest(self):
        texts = views.models_screen_texts([], note="1 catalog entries are hidden.")
        self.assertIn("No models", texts["empty"])
        self.assertEqual("1 catalog entries are hidden.", texts["note"])

    def test_home_screen_jobs_match(self):
        texts = views.home_screen_texts()
        self.assertEqual(list(screens.JOB_TYPES), texts["jobs"])

    def test_placeholder_honest(self):
        texts = views.placeholder_texts()
        self.assertIn("isn't built yet", texts["title"])


class TestWidgetBuildersRequireDisplay(unittest.TestCase):
    def test_widget_builders_refuse_headless(self):
        from studio.ui import views as v

        if v.HAVE_GTK:
            self.skipTest("GTK is available here; the smoke covers widgets")
        for builder, args in (
            (v.build_home_screen, ()),
            (v.build_models_screen, ([model_row()],)),
            (v.build_review_screen, (review(),)),
            (v.build_placeholder_screen, ()),
        ):
            with self.assertRaises(RuntimeError):
                builder(*args)


if __name__ == "__main__":
    unittest.main()
