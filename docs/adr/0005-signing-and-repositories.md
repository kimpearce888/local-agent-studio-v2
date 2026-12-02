# ADR-0005: GitHub Releases only, keyless provenance, no repositories

- Status: Accepted (owner-delegated decision; the owner may veto)
- Date: 2026-12-02
- Decides: PRD OQ-6 (who runs repositories and holds signing keys),
  OQ-8 (platforms beyond DST-7's list)

## Context

OQ-6 gates COM-8 (signed packages and repositories, a documented key
rotation) and with it the acceptance scenario AC-32 (a tampered package
is rejected by the system updater). Running an apt or rpm repository
means running server infrastructure and holding long-lived private
signing keys - two standing risks that a single maintainer without a
security team should not carry on day one. The alternative is keyless
signing: GitHub Actions issues a short-lived OIDC identity per run, and
`actions/attest-build-provenance` binds each release artifact to the
run that built it; `gh attestation verify <file> -R <repo>` checks it
without anyone ever holding a key.

## Decision

- **Distribution is GitHub Releases only** at launch: no apt
  repository, no rpm repository, no store. The native packages install
  directly (`apt install ./file.deb`, `dnf install ./file.rpm`).
- **Signing is keyless build provenance**: the release workflow
  (`release.yml`) builds the .deb, the .rpm, the source tarball and the
  SBOM, uploads them, and attests all four. Verification is
  `gh attestation verify <file> -R kimpearce888/local-agent-studio-v2`.
  Because there is no long-lived key, there is no key rotation to
  document - COM-8's rotation requirement is satisfied structurally,
  and the sha256 table in every release's notes stays as the
  second check.
- **OQ-8: the tested platform list is DST-7's list and nothing more** -
  Ubuntu 22.04 and 24.04 LTS, Debian 12 (the .deb, install-proven in
  CI) and Fedora 40+ (the .rpm, install-proven in CI). Other
  distributions are best-effort and never claimed. This matches
  SUPPORT.md and keeps every claim inside what CI actually proves.

## Consequences

- COM-8 moves from pending to partial: provenance attestations and the
  SBOM ship from 1.14.0; what stays open is a repository-signed install
  path and the AC-32 tamper test through a system updater - both need
  the repositories this ADR declines to run for now.
- The release process moves from "maintainer builds locally, uploads by
  API" to "push a tag, CI builds and uploads" - one build path, less
  drift between the tested artifact and the shipped one.
- If repositories come later, they inherit this ADR's key-rotation
  documentation duty; the decision record is the place to reopen.

## References

- Artifact attestations (keyless pattern, verify command):
  https://docs.github.com/en/actions/security-for-github-actions/using-artifact-attestations/using-artifact-attestations-to-establish-provenance-for-builds
