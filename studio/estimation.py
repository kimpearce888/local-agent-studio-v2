"""Time estimates (spec 6.24, ENG-9).

For each piece: reading the packet plus writing the expected words,
multiplied by 1.6 for expected attempts, plus the median check-run time for
the stack. Add 10 percent for assembly. The range is 0.7 to 2.0 times,
rounded to 10 minutes. Estimates are labelled 'estimate'.
"""

from __future__ import annotations

def _round10(minutes: float) -> int:
    return int(round(minutes / 10.0) * 10)


def piece_estimate(
    packet_tokens: int,
    reading_wps: float,
    writing_wps: float,
    check_seconds: float = 20.0,
    expected_words: int = 400,
    attempts_factor: float = 1.6,
) -> tuple:
    """Return (low_minutes, high_minutes) for one piece."""
    if reading_wps <= 0 or writing_wps <= 0:
        reading_wps = writing_wps = max(reading_wps, writing_wps, 1.0)
    words_to_read = packet_tokens / 1.3
    read_minutes = words_to_read / reading_wps / 60.0
    write_minutes = expected_words / writing_wps / 60.0
    check_minutes = check_seconds / 60.0
    total = (read_minutes + write_minutes * attempts_factor + check_minutes) * 60
    low = _round10(total * 0.7)
    high = _round10(total * 2.0)
    return max(low, 10), max(high, 10)


def project_estimate(
    pieces: list,
    reading_wps: float,
    writing_wps: float,
    check_seconds: float = 20.0,
) -> tuple:
    """All pieces plus 10 percent for assembly; corrected as pieces finish."""
    total_low = total_high = 0
    for packet_tokens in pieces:
        low, high = piece_estimate(packet_tokens, reading_wps, writing_wps, check_seconds)
        total_low += low
        total_high += high
    low = _round10(total_low * 1.1)
    high = _round10(total_high * 1.1)
    return low, high


def plain_range(low_minutes: int, high_minutes: int) -> str:
    """'about 2 to 3 hours' style text; estimates always say so."""
    def fmt(m: int) -> str:
        if m < 60:
            return f"{m} minutes"
        hours = m / 60
        if hours == int(hours):
            return f"{int(hours)} hour" + ("s" if hours > 1 else "")
        return f"{hours:.1f} hours".replace(".0 hours", " hours")

    if low_minutes >= 120 and high_minutes >= 120:
        low_h, high_h = round(low_minutes / 60), round(high_minutes / 60)
        low_h = max(low_h, 1)
        return f"about {low_h} to {high_h} hours (estimate)"
    return f"about {fmt(low_minutes)} to {fmt(high_minutes)} (estimate)"
