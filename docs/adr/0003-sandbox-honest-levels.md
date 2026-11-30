# ADR-0003: The sandbox reports the level it actually enforces

- Status: Accepted
- Date: 2026-11-30

## Context

PRD SAF-2 and spec 6.19 define three protection levels (Full, Partial,
Basic) and require that "the protection level shown is the level actually
enforced". The build environment runs kernel 5.10, which predates
Landlock (5.13): file-limit rulesets cannot be created here, separate
user/network namespaces need the packaged AppArmor profile, and the
network cannot be blocked at all on Basic.

## Decision

- `sandbox.Sandbox` probes the kernel (Landlock ABI via ctypes,
  `PR_GET_SECCOMP`) and reports Full, Partial or Basic from what it can
  actually enforce - never from what the code contains.
- The sandbox fails closed: without Landlock the level is Basic, the
  Basic consent dialog (S8, Limited protection) is required once per
  project, and `escape_probe()` returns what each layer really does.
- Confinement tests that need Landlock run only on kernels that offer it
  (CI); on this kernel the tests verify the fail-closed path, the argv
  policy, the rlimits and the timeout kill - the same behavior a 5.10
  user's machine would get.

## Consequences

- The claimed "escape tests fail at the reported level" (SAF-2's done
  when) is verifiable only on 5.13+ kernels; on 5.10 the product honestly
  reports Basic and asks consent. Recorded as an environment-gated check,
  not a pass.

## Compliance

GAADS section 7 (truthful reporting) and PRD 16 (honesty) outrank
convenience.
