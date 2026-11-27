#!/bin/bash
# Run a command inside the team's training container with this checkout mounted
# at /workspace/xterra. Same container setup as scripts/hpc_iter/run.sh (it21).
#   XT_BUNDLE  folder holding isaac-go2w.sif (or xterra.sif), env/ and tools/.
#              Default: three levels above the checkout, the team's layout.
set -euo pipefail
ITER="${DHAV_REPO:-$(cd "$(dirname "$0")/../.." && pwd)}"
BUNDLE_DIR="${XT_BUNDLE:-$(cd "$ITER/../../.." && pwd)}"
SIF="${XT_SIF:-$BUNDLE_DIR/isaac-go2w.sif}"
[ -f "$SIF" ] || SIF="$BUNDLE_DIR/xterra.sif"
STATE_DIR="$ITER/run/state"
mkdir -p "$STATE_DIR/home" "$STATE_DIR/tmp"
command -v apptainer >/dev/null 2>&1 || module load Apptainer/1.4.5
[ "$#" -gt 0 ] || set -- bash
export APPTAINERENV_PREPEND_PATH=/opt/dhav/venv/bin:/opt/tools:/root/.local/bin
exec apptainer exec --nv --containall --cleanenv \
    --home "$STATE_DIR/home:/root" \
    -B "$STATE_DIR/tmp:/tmp" \
    -B "$BUNDLE_DIR/env:/opt/dhav:ro" \
    -B "$BUNDLE_DIR/tools:/opt/tools:ro" \
    -B "$ITER:/workspace/xterra" \
    --env "PYTHONUNBUFFERED=1,PYTHONDONTWRITEBYTECODE=1,PYTHONPATH=/workspace/xterra,MUJOCO_GL=egl,PYOPENGL_PLATFORM=egl" \
    --env "CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-0},PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True" \
    --pwd /workspace/xterra \
    "$SIF" "$@"
