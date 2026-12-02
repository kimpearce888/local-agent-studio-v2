# Security policy

The product's promise is that everything runs on your computer, talks
only to the AI engine you chose, and reports honestly what it does. If
you find a place where the code breaks that promise, this document says
how to tell us and what happens next.

## Reporting a vulnerability

- Use GitHub's **private vulnerability reporting** on this repository
  (Security tab → Report a vulnerability). Reports stay private until a
  fix ships.
- Please include what you did, what you expected, and what happened -
  the app's Report a problem screen (S24) writes a redacted problem
  file with exactly the right shape.
- You will hear back within **7 days**. A fix or a mitigation ships in
  the next release, and you are credited unless you ask not to be.

## What counts

- Anything that lets a generated project escape its protection layers
  or touch files, commands or network access outside its plan.
- Anything that leaks the engine's random key, an app access key, or a
  check file's hash.
- Anything that lets the Builder or a piece edit its own checks and pass.
- Supply-chain: a dependency, download or catalog entry that does not
  match what the app says it is.

## What is shipped to make this checkable

- An **SBOM per release** (CycloneDX, `build/sbom-<version>.json`, made
  by `scripts/make_sbom.py`) listing the application component and every
  system package the native packages declare.
- **Build provenance attestations** on release artifacts (keyless, made
  by the release workflow) - verify with
  `gh attestation verify <file> -R kimpearce888/local-agent-studio-v2`.
- The **honest-level sandbox** (ADR-0003): the protection level shown is
  the level actually enforced, and `escape_probe()` reports what each
  layer really does on your kernel.

## Supported versions

The latest release line gets security fixes. Every release line gets
security fixes for **at least 2 years** from its release date (see
SUPPORT.md).

## Regulatory posture (COM-1, COM-2)

Distribution is free and open source (Apache-2.0, ADR-0004), so the
product falls in the Cyber Resilience Act's open-source regime rather
than the commercial-manufacturer regime; the readiness work is done as
if the stricter regime applied - an SBOM per release, this disclosure
policy, secure defaults and this reporting path - because the honest
thing and the safe thing are the same thing here. Actively exploited
vulnerabilities reported through the path above are handled as the CRA's
reporting obligations describe, well ahead of the 11 December 2027
deadline for the main obligations. This paragraph is a posture
statement, not legal advice; counsel review is tracked as COM-3.
