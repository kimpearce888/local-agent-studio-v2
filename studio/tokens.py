"""Token counting and the words/pages the interface shows.

The interface only ever shows words and pages (spec 3.4, 6.5): one page is
about 500 words, one word is about 1.3 model tokens. Exact counts come from
the engine's counting call when it has one; otherwise characters/3.5 with a
15 percent margin (spec 6.5).
"""

from __future__ import annotations

WORDS_PER_PAGE = 500
TOKENS_PER_WORD = 1.3
CHARS_PER_TOKEN = 3.5
ESTIMATE_MARGIN = 0.15


def estimate_tokens(text: str) -> int:
    """Estimate the token count of a text: chars/3.5 with a 15 percent margin."""
    if not text:
        return 0
    return max(1, int(len(text) / CHARS_PER_TOKEN * (1.0 + ESTIMATE_MARGIN)) + 1)


def words(text: str) -> int:
    return len(text.split())


def pages(tokens: int) -> int:
    """Pages for a token count: one page is about 700 tokens (500 words)."""
    if tokens <= 0:
        return 0
    return max(1, round(tokens / (WORDS_PER_PAGE * TOKENS_PER_WORD)))


def word_range(tokens: int) -> str:
    """A plain range such as 'about 500 to 800 words' (never a token count)."""
    w = int(tokens / TOKENS_PER_WORD)
    low = max(1, int(w * 0.8))
    high = int(w * 1.2)
    return f"about {low:,} to {high:,} words"


class TokenCounter:
    """Counts tokens for packet measurement.

    ``exact`` is used when the engine exposes a counting call; the estimate
    is the documented fallback. ``demote_to_estimates()`` records that exact
    counts are unavailable so callers can label honestly.
    """

    def __init__(self, exact_fn=None):
        self._exact_fn = exact_fn
        self.exact_available = exact_fn is not None

    def count(self, text: str) -> int:
        if self._exact_fn is not None:
            try:
                value = self._exact_fn(text)
            except Exception:
                self.exact_available = False
                self._exact_fn = None
            else:
                if isinstance(value, int) and value >= 0:
                    return value
                self.exact_available = False
                self._exact_fn = None
        return estimate_tokens(text)
