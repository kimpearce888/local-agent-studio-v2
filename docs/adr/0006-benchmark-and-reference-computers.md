# ADR-0006: Three reference computers, published benchmarks

- Status: Accepted (owner-delegated decision; the owner may veto)
- Date: 2026-12-02
- Decides: PRD OQ-4 (reference computers per tier), OQ-7 (whether
  benchmark results are published)

## Context

The estimator and the model catalog's honest fit labels hang off three
tiers (Lite 16K, Standard 24K, Plus 32K working-space caps), and ENG-8
ships no catalog entry until `scripts/benchmark.py` has passed it on a
real machine. OQ-4 asks which machines define "passes"; OQ-7 asks
whether anyone else can see the numbers. Publishing is the product's
brand: every claim in this repository is either proven by a test or
recorded as pending - benchmark numbers behind a closed door would be
the first unverifiable claim, and the first nobody-can-reproduce claim.

## Decision

- **Three reference computers**, one per tier, chosen from the 2026
  consumer guidance that at Q4 a model needs roughly 0.6 GB of memory
  per billion parameters plus working space (an 8 GB card runs 7B-class,
  a 12 GB card runs it comfortably, 14B-class wants ~10 GB, 32B-class
  wants 20-24 GB):

  | Tier | Reference computer | Working-space cap | Expected model class |
  |---|---|---|---|
  | Lite | 8 GB RAM, integrated graphics or a 6-8 GB card, 4-core CPU | 16K | 7B-8B Q4 |
  | Standard | 16 GB RAM, 12 GB card (RTX 3060-class), 6-core CPU | 24K | 14B Q4 |
  | Plus | 32 GB RAM, 24 GB card (RTX 4090-class), 8-core CPU | 32K | 32B Q4 |

  A catalog entry names the tier it was benchmarked on; a model that
  passed on Lite is offered to Lite users, a model that only passed on
  Plus is not shown to Lite users at all (ENG-8's gate, already coded).
- **OQ-7: publish, always.** Every benchmark run lands as its raw
  results JSON plus the machine profile in `docs/benchmarks/` (machine
  profile is one JSON: RAM, graphics name and memory, CPU cores,
  kernel, app version). No averaging, no cherry-picking, no "results
  available on request".

## Consequences

- `docs/benchmarks/` gains a README describing the two-file format;
  the first entries arrive with the first real-GPU run.
- The estimator's calibration (ENG-9's remaining half) can now say
  which machine it was calibrated on, and the fit labels can say so on
  screen in the same plain words.
- The `AC-04` five-GPU-kind sweep stays deferred - the reference
  computers define pass marks, not the whole hardware matrix.

## References

- Memory-per-parameter guidance at Q4 (8 GB → 7B, 16 GB → 14B,
  32 GB → 32B): https://modelfit.io/guides/how-much-ram-for-local-llm
- 8 GB VRAM as the 2026 minimum for 7B-class, 12 GB comfortable:
  https://www.promptquorum.com/local-llms/local-llm-hardware-guide
