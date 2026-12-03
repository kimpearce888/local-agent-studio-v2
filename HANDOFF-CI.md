# Handoff (2026-12-03) - RESOLVED: CI green, v1.15.0 released

All items below were completed in this session: the CI fix chain landed (noarch->x86_64, make_rpm copy path, install-check glob, build-id links, release.yml upload names), run 4449936 went green, tag v1.15.0 released with 4 attested assets. Kept for the record.

Local state: suite 488 green headless, audit 0 misses, traceability
144 implemented / 17 tested / 7 decided / 2 partial (owner gates) /
0 pending / 0 deferred. Commits 10fbdc3 -> e83b3bf pushed.

## What failed on CI (run for e83b3bf)

Every job that runs the suite fails, plus the rpm-package build and
display-smoke. Root cause found and FIXED in e83b3bf for one of them:
rpmbuild's automatic dependency generation treated the bundled engine
libs (libggml/libllama/libmtmd) as external Requires - unresolvable, so
`test_rpm_builds_and_carries_the_version` failed inside the suite, which
takes down every suite job, and the rpm-package job directly. The fix is
`%global __requires_exclude ^lib(llama|ggml|mtmd|tokenizer)` in
packaging/rpm/local-agent-studio.spec (plus License corrected to
Apache-2.0). e83b3bf had NOT been re-tested on CI when this handoff was
written - the next run may already be green for the suite/rpm.

## Still to verify / do

1. Check the next CI run for 21bdae7/e83b3bf (or later):
   `gh run list -R kimpearce888/local-agent-studio-v2 --limit 3`
   - If tests/sandbox-confinement/rpm-package are green, only
     display-smoke needs a look (its failure was not yet diagnosed; the
     suite passes locally under Xvfb-less conditions and the smoke run
     was not reproducible here - no display). Fetch its log:
     job logs via `gh run view <run-id> --log-failed`.
2. When CI is green: `git tag -a v1.15.0 -m "v1.15.0" && git push origin v1.15.0`
   - release.yml builds .deb/.rpm/tarball/SBOM, uploads and attests
     (proven working for v1.14.0).
3. Verify: 4 assets on the release, `gh attestation verify` on two of
   them, anonymous 200 on all four; archive to download/.
4. If the suite still fails on CI: read the 3.12 job log (the failure
   line pattern is the same as this run's: the rpm test inside the
   suite) - local reproduction needs rpmbuild installed:
   `sudo apt-get install -y rpm rpmbuild` then
   `bash scripts/run_tests.sh test_packaging.py`.

## Where the evidence lives

- docs/reviews/2026-12.md + ac02/ac31/ac32 proof JSONs (three PASSes)
- docs/benchmarks/ (real run: blueprint PASS, gate refused the entry,
  measured 2.6 wps) -> studio/data/calibration.json
- docs/licence-report.md, docs/accessibility-statement.md,
  docs/traceability.md (regenerated), BUILD_STATUS session records
