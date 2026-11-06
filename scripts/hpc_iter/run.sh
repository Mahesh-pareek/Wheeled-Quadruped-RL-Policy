#!/bin/bash
# Container wrapper for one cluster iteration folder. The iteration folder is the
# repo (DHAV_REPO, mounted at /workspace/xterra); container home, /tmp and
# .claude live in its run/state/. The bundle's env/ and tools/ are read-only.
# The iteration sits three levels below the bundle: <bundle>/<workspace>/<user>/<iteration>/.
set -euo pipefail
ITER="${DHAV_REPO:-$(cd "$(dirname "$0")/../.." && pwd)}"
BUNDLE_DIR="$(cd "$ITER/../../.." && pwd)"
SIF="$BUNDLE_DIR/isaac-go2w.sif"
STATE_DIR="$ITER/run/state"
mkdir -p "$STATE_DIR/home" "$STATE_DIR/tmp" "$STATE_DIR/claude"
command -v apptainer >/dev/null 2>&1 || module load Apptainer/1.4.5
[ "$#" -gt 0 ] || set -- bash
export APPTAINERENV_PREPEND_PATH=/opt/dhav/venv/bin:/opt/tools:/root/.local/bin
exec apptainer exec --nv --containall --cleanenv \
    --home "$STATE_DIR/home:/root" \
    -B "$STATE_DIR/tmp:/tmp" \
    -B "$BUNDLE_DIR/env:/opt/dhav:ro" \
    -B "$BUNDLE_DIR/tools:/opt/tools:ro" \
    -B "$ITER:/workspace/xterra" \
    -B "$STATE_DIR/claude:/root/.claude" \
    --env "PYTHONUNBUFFERED=1,PYTHONDONTWRITEBYTECODE=1,PYTHONPATH=/workspace/xterra,MUJOCO_GL=egl,PYOPENGL_PLATFORM=egl" \
    --env "CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-0},PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True" \
    --pwd /workspace/xterra \
    "$SIF" "$@"
