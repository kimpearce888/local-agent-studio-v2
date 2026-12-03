"""Time estimates (spec 6.24, ENG-9).

For each piece: reading the packet plus writing the expected words,
multiplied by 1.6 for expected attempts, plus the median check-run time for
the stack. Add 10 percent for assembly. The range is 0.7 to 2.0 times,
rounded to 10 minutes. Estimates are labelled 'estimate'.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class Calibration:
    """The estimator's coefficients (spec 6.24).

    Every field carries a default that is plainly an assumption, and
    ``measured`` names the fields a benchmark run on this computer has
    actually measured. Nothing here claims a number nobody measured.
    """

    reading_wps: float = 200.0
    writing_wps: float = 10.0
    check_seconds: float = 20.0
    attempts_factor: float = 1.6
    expected_words: int = 400
    packet_overhead_tokens: int = 2_000
    source: str = "default"  # 'default', or the benchmark run it came from
    measured: list = field(default_factory=list)  # fields with measured values

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Calibration":
        known = {f for f in cls.__dataclass_fields__ if not f.startswith("_")}
        return cls(**{k: v for k, v in data.items() if k in known})


def default_calibration(shipped_path=None) -> Calibration:
    """The coefficients the app ships with. When a measured calibration
    file exists (written from a real benchmark run), it wins; the plain
    assumptions are the fallback - never the other way round. Callers
    may pass an explicit path (the tests pass one that does not exist to
    prove the fallback)."""
    shipped = shipped_path or (
        Path(__file__).resolve().parent / "data" / "calibration.json")
    try:
        return Calibration.from_dict(json.loads(Path(shipped).read_text()))
    except (OSError, ValueError):
        return Calibration()


def calibrate_from_benchmark(result, piece_count: int = 0) -> Calibration:
    """Derive the coefficients the benchmark actually measures.

    - writing_wps: the measured speed; the fixed load is a writing task.
    - check_seconds: the checks-written stage runs the checks and nothing
      else, so with a piece count its timing divides into a per-piece
      check run.
    Reading speed, the attempts factor and the packet overhead are not
    measured by the benchmark, so they keep their defaults and are not
    listed as measured. ``piece_count`` unknown means check_seconds
    stays a default too.
    """
    cal = Calibration()
    measured = []
    cal.source = f"benchmark {result.date} {result.entry_id} {result.model_file}"
    if result.words_per_second > 0:
        cal.writing_wps = result.words_per_second
        measured.append("writing_wps")
    if piece_count > 0:
        for stage in result.stages:
            if stage.get("stage") == "checks_written" and stage.get("passed"):
                seconds = stage.get("seconds", 0.0)
                if seconds > 0:
                    cal.check_seconds = round(seconds / piece_count, 1)
                    measured.append("check_seconds")
                break
    cal.measured = measured
    return cal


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
