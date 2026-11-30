#!/usr/bin/env python3
"""The benchmark machine's entry point for the harness (ENG-9, spec 6.3).

Point it at a running local engine (loopback only) and the catalog entry
to test; it runs the four build-test stages, measures the speed, and
writes the results JSON the catalog gate demands. Every number in the
output is measured on this machine; the harness invents nothing.

Example:
    python3 scripts/benchmark.py --entry entry.json \
        --base-url http://localhost:8080 --model bench-q4 \
        --out build/bench-q4-results.json
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from studio import __version__
from studio.benchmark import run_benchmark


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entry", required=True,
                        help="a JSON file with one catalog entry")
    parser.add_argument("--base-url", required=True,
                        help="the engine's address on this computer")
    parser.add_argument("--model", required=True, help="the model's name")
    parser.add_argument("--rounds", type=int, default=3,
                        help="speed rounds (default 3)")
    parser.add_argument("--out", required=True, help="where the results JSON goes")
    parser.add_argument("--pieces", type=int, default=0,
                        help="piece count, for a per-piece check-run estimate")
    args = parser.parse_args()

    from studio.adapters.chat import ChatCompletionsAdapter

    entry = json.loads(Path(args.entry).read_text())
    engine = ChatCompletionsAdapter(base_url=args.base_url, api_key="")
    with __import__("tempfile").TemporaryDirectory() as tmp:
        result = run_benchmark(entry, engine, Path(tmp), model=args.model,
                               rounds=args.rounds, app_version=__version__)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result.to_dict(), indent=2))
    from studio.estimation import calibrate_from_benchmark

    calibration = out.with_name("calibration.json")
    calibration.write_text(json.dumps(
        calibrate_from_benchmark(result, piece_count=args.pieces).to_dict(),
        indent=2))
    passed = {s["stage"]: s["passed"] for s in result.stages}
    print(f"speed: {result.words_per_second} words per second (measured)")
    for stage, ok in passed.items():
        print(f"  {stage}: {'pass' if ok else 'FAIL'}")
    print(f"results: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
