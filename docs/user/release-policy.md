# Release policy

Status: baseline (v0.1.0). This page states what the release pipeline
will gate on; the scripts that build the artifacts are a recorded next
step in BUILD_STATUS.md and nothing here claims they exist.

## Artifacts

- `.deb` for Debian, Ubuntu and Linux Mint; `.rpm` for Fedora - built
  from this one source, for x86_64 and aarch64 (DST-1). No Flatpak,
  Flathub, Snap, AppImage or Docker (PRD D4).
- The packages depend on the system's GTK 4, libadwaita, GtkSourceView 5,
  VTE, Vulkan loader, libsecret, git, Python 3 and PyGObject; the
  repository bundles nothing from the toolkit (DST-1).
- `packaging/debian/control` and `packaging/rpm/local-agent-studio.spec`
  carry the dependency floors; `packaging/apparmor/local-agent-studio-
  sandbox` is the profile Ubuntu needs for the sandbox's separate spaces
  (DST-3); `packaging/appstream/` carries the software-center data.

## Gates on every release

1. The full test suite passes on the CI matrix (Python 3.10-3.12).
2. The architecture checks pass (declared edges, no cycles, no shell in
   the engine, only adapters speak HTTP).
3. The suite passes on a 5.13+ kernel job so the Landlock confinement
   tests execute - on older kernels the sandbox honestly reports Basic
   (ADR-0003).
4. Versions agree everywhere (`pyproject.toml`, `studio.__version__`,
   packaging files).
5. The changelog records what changed; no capability is announced
   without a test that exercises it.

## Support and security

- Support contact and a security contact are pending the product owner
  decision (PRD OQ-1/OQ-5). The security policy will be published before
  any public distribution (PRD DST-9, COM-1/2).
- The licence is pending (PRD OQ-1); no LICENSE file ships until then.
