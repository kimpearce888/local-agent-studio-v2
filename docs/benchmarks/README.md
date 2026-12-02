# Published benchmarks (ADR-0006)

Every benchmark run lands here as two files, unedited:

- `bench-<model>-<tier>.results.json` - the raw output of
  `scripts/benchmark.py` (the four build-test stages, the measured
  speed, the pass or fail per stage).
- `bench-<model>-<tier>.machine.json` - the machine profile: total and
  free RAM, graphics name and memory, CPU cores, kernel version and the
  app version. The profile is what makes a number checkable.

No averages, no cherry-picking: if a run failed, the failed run ships.
A catalog entry may only cite results that sit in this folder, and only
for the tier its machine profile covers (ENG-8's gate).
