#!/usr/bin/env bash
# Build the teammate bundle from THIS laptop: DriveLab (no logs) + all world files + CLAUDE.md.
#   bash ~/detours/drivelab/tools/make_bundle.sh [scenes_dir] [out_zip]
# Nothing outside the new bundle folder and zip is created or changed.
set -euo pipefail
DL="$(cd "$(dirname "$0")/.." && pwd)"
SCENES="${1:-$HOME/detours/stride_v2/testbench/scenes}"
OUT="${2:-$HOME/Desktop/drivelab_bundle_$(date +%Y%m%d_%H%M).zip}"
STAGE="$(mktemp -d)/drivelab_bundle"
mkdir -p "$STAGE/worlds"
rsync -a --exclude logs --exclude __pycache__ --exclude '*.pyc' "$DL/" "$STAGE/drivelab/"
cp "$SCENES"/w[0-9][0-9]_*.xml "$STAGE/worlds/"
cp "$DL/teammate/CLAUDE.md" "$STAGE/CLAUDE.md"
(cd "$(dirname "$STAGE")" && zip -qr "$OUT" drivelab_bundle)
echo "bundle: $OUT"
echo "worlds: $(ls "$STAGE/worlds" | wc -l) files"
du -h "$OUT" | cut -f1
