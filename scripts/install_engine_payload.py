#!/usr/bin/env python3
"""Install the bundled binaries into an assembled payload tree
(ENG-3/D5, D10): download (and cache) the pinned llama.cpp tarball and
the pinned uv archive, verify their sha256 pins, unpack them to
<payload>/usr/lib/local-agent-studio/{engine,bin}.

Called by make_deb.sh and make_rpm.sh after assemble_payload.py. The
downloads happen at package-build time, never at runtime.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from studio import engine_bundle, uv_bundle


def main() -> int:
    payload = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build" / "payload"
    cache = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "build" / "engine-cache"
    tarball = engine_bundle.download_engine(cache)
    target = engine_bundle.install_engine(
        tarball, payload / "usr/lib/local-agent-studio/engine")
    binary = target / engine_bundle.ENGINE_BIN_NAME
    if not binary.is_file() or binary.stat().st_size == 0:
        raise SystemExit("the engine install is missing its binary")
    print(f"engine {engine_bundle.ENGINE_VERSION} installed: {target} "
          f"({binary.stat().st_size} bytes)")

    archive = uv_bundle.download_uv(cache)
    uv_target = uv_bundle.install_uv(
        archive, payload / "usr/lib/local-agent-studio/bin")
    uv_bin = uv_target / uv_bundle.UV_BIN_NAME
    if not uv_bin.is_file() or uv_bin.stat().st_size == 0:
        raise SystemExit("the uv install is missing its binary")
    print(f"uv {uv_bundle.UV_VERSION} installed: {uv_target} "
          f"({uv_bin.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
