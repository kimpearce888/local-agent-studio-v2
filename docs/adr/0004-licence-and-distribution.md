# ADR-0004: Apache-2.0, free distribution, EU-reachable

- Status: Accepted (owner-delegated decision; the owner may veto)
- Date: 2026-12-02
- Decides: PRD OQ-1 (licence and distribution model), OQ-5 (EU
  distribution)

## Context

The PRD withheld the licence file until the owner decided (OQ-1). The
decision belongs to the product's main goal: a local-first desktop app
for non-technical people whose whole brand is honesty - what runs, what
is checked, what stays on the computer. Everything the product claims
is testable; a licence the user cannot read before installing would be
the one closed door. Distribution is GitHub Releases, which is
reachable from the EU whether it is intended or not, so OQ-5 is really
"acknowledge EU reach and prepare", not "geo-fence".

## Decision

- **Apache-2.0** (`LICENSE`), free of charge, no commercial activity.
  The patent grant matters when AI-written code is in the tree; the
  NOTICE convention matches COM-5's NOTICE requirement; the explicit
  change-notice clause matches the product's traceability habit
  (`docs/traceability.md`). MIT would be shorter but loses the patent
  grant and the NOTICE convention; GPL family would fight the
  generated-projects-have-no-licence-obligations property the product
  wants.
- A `NOTICE` file ships: no bundled components, models are not covered
  by this licence and each shows its own licence in plain words before
  download.
- **OQ-5: treat the product as EU-reachable and prepare, without
  pretending to be a commercial manufacturer.** Free, genuine
  open-source distribution keeps the product in the Cyber Resilience
  Act's open-source regime (lighter steward duties); the readiness work
  is done as if the stricter regime applied anyway - SBOM per release
  (COM-1), SECURITY.md disclosure policy, secure defaults - because the
  deadlines (reporting from 11 September 2026, main obligations from 11
  December 2027) reward being early. COM-2's five-year commercial
  security-fix duty does not bite, and SUPPORT.md promises 2 years per
  release line as a product decision.

## Consequences

- The licence file ships from 1.14.0; BUILD_STATUS's OQ-1 note and the
  README licence paragraph change accordingly.
- Counsel review stays tracked as COM-3 (the intended-use statement)
  and now also covers this ADR's posture paragraph in SECURITY.md; a
  lawyer has not reviewed anything here, and the ADR says so.
- If the owner later chooses commercial distribution, COM-1 and COM-2
  become mandatory in full and SBOM/attestation work is already done.

## References

- Cyber Resilience Act overview, obligations timeline (reporting from
  2026-09-11, main obligations from 2027-12-11):
  https://digital-strategy.ec.europa.eu/en/policies/cyber-resilience-act
- Apache-2.0 vs MIT trade-offs (patent grant, NOTICE):
  https://fossap.in/blog/open-source-licenses-explained-mit-apache-gpl
