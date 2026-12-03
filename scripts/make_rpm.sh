#!/bin/bash
# Build the .rpm (PRD D4: native packages only). The version comes from
# pyproject.toml; the spec's Version line is set at build time.
set -euo pipefail
cd "$(dirname "$0")/.."

OUT="${1:-build}"
PAYLOAD="build/payload"
SPEC_DIR="build/rpmbuild/SPECS"
SOURCES_DIR="build/rpmbuild/SOURCES"

INFO=$(python3 scripts/assemble_payload.py "$PAYLOAD")
VERSION=$(echo "$INFO" | python3 -c "import json,sys; print(json.load(sys.stdin)['version'])")

# The bundled engine (ENG-3, D5), the same pinned build the .deb ships.
python3 scripts/install_engine_payload.py "$PAYLOAD"

# The payload tarball carries the whole tree (usr/ and etc/): what the
# spec's %files list, the tarball must contain.
tar -czf "$PAYLOAD.tar.gz" -C "$PAYLOAD" usr etc
mkdir -p "$SPEC_DIR" "$SOURCES_DIR"
cp "$PAYLOAD.tar.gz" "$SOURCES_DIR/local-agent-studio-$VERSION.tar.gz"
sed "s/^Version:        .*/Version:        $VERSION/" packaging/rpm/local-agent-studio.spec > "$SPEC_DIR/local-agent-studio.spec"

rpmbuild --define "_topdir $PWD/build/rpmbuild" -bb "$SPEC_DIR/local-agent-studio.spec"
mkdir -p "$OUT"
cp build/rpmbuild/RPMS/noarch/local-agent-studio-"$VERSION"-1*.rpm "$OUT/"
echo "Built $OUT/local-agent-studio-$VERSION-1 rpm"
