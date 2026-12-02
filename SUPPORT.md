# Support

Support is free, best-effort, and done in the open - the same honesty
the product shows its users.

## What support means here

- **Bugs**: open a GitHub issue with the redacted problem file the app's
  Report a problem screen (S24) writes - it has the right shape by
  construction and contains nothing personal.
- **Security**: do not open a public issue; follow SECURITY.md's private
  reporting path.
- **Questions and setup help**: GitHub Discussions or a plain issue,
  whichever you prefer.

## What is maintained

- The **latest release line** gets fixes and new work.
- Every release line gets **security fixes for at least 2 years** from
  its release date. This product is distributed free of charge and
  without commercial activity (ADR-0004); the 2-year promise is a
  product decision, not a legal floor, and it holds even when a newer
  line is out.
- The **platform list** follows the packaging (DST-7): Ubuntu 22.04 and
  24.04 LTS and Debian 12 for the .deb, Fedora 40+ for the .rpm. Other
  distributions are best-effort: if the system packages exist, the app
  runs, but they are not tested in CI (ADR-0005).

## What is not offered

- No paid support tiers, no SLAs, no private channels - if a fix
  matters, it lands in the public repository first.
- No help choosing, downloading or using AI models beyond what the app
  itself shows: the catalog stays empty until a model has passed the
  benchmark on a real machine (ENG-8's gate), and that gate does not
  bend for support requests.
