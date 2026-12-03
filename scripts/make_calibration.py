#!/usr/bin/env python3
"""Write the shipped calibration from a real benchmark run's results
(ENG-9): reads docs/benchmarks/bench-*.results.json, derives the
coefficients with estimation.calibrate_from_benchmark, and stores them in
studio/data/calibration.json with the measured fields marked. Run it
after every accepted benchmark run; the estimator prefers measured
numbers over assumptions and says which is which on screen."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from studio import __version__
from studio.benchmark import BenchmarkResult
from studio.estimation import calibrate_from_benchmark

RESULTS = ROOT / "docs" / "benchmarks"
OUT = ROOT / "studio" / "data" / "calibration.json"


def main() -> int:
    files = sorted(RESULTS.glob("bench-*.results.json"))
    if not files:
        raise SystemExit("no benchmark results found")
    latest = files[-1]
    raw = json.loads(latest.read_text())
    result = BenchmarkResult(**raw)
    blueprint_file = RESULTS / latest.name.replace(".results.json", ".blueprint.json")
    piece_count = 0
    if blueprint_file.exists():
        blueprint = json.loads(blueprint_file.read_text())
        piece_count = len(blueprint.get("pieces", []))
    cal = calibrate_from_benchmark(result, piece_count)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(cal.to_dict(), indent=2) + "\n")
    print(f"calibration written from {latest.name}:")
    print(json.dumps(cal.to_dict(), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
