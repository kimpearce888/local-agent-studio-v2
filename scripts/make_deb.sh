#!/bin/bash
# Build the .deb (PRD D4: native packages only). The version comes from
# pyproject.toml; the control file's Version line is set at build time.
set -euo pipefail
cd "$(dirname "$0")/.."

OUT="${1:-build}"
PAYLOAD="build/payload"

STAGING=$(python3 scripts/assemble_payload.py "$PAYLOAD")
VERSION=$(echo "$STAGING" | python3 -c "import json,sys; print(json.load(sys.stdin)['version'])")

# The control file ships with a placeholder version; the build stamps it.
mkdir -p "$PAYLOAD/DEBIAN"
cp packaging/debian/control "$PAYLOAD/DEBIAN/control"
python3 - "$PAYLOAD/DEBIAN/control" "$VERSION" <<'EOF'
import re, sys
path, version = sys.argv[1], sys.argv[2]
text = open(path).read()
text = re.sub(r"(?m)^Version: .*$", f"Version: {version}", text, count=1)
open(path, "w").write(text)
EOF

mkdir -p "$OUT"
dpkg-deb --build --root-owner-group "$PAYLOAD" "$OUT/local-agent-studio_${VERSION}_all.deb"
echo "Built $OUT/local-agent-studio_${VERSION}_all.deb"
