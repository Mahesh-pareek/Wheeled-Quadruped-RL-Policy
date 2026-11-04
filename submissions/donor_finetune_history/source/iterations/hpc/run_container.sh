#!/bin/bash
set -euo pipefail
BUNDLE_DIR=${BUNDLE_DIR:?set BUNDLE_DIR to your container bundle}
MINE="$BUNDLE_DIR/run"
SIF="$BUNDLE_DIR/isaac-go2w.sif"
STATE_DIR="$MINE/state"
REPO="$MINE/repo"
command -v apptainer >/dev/null 2>&1 || module load Apptainer/1.4.5
[ "$#" -gt 0 ] || set -- bash
export APPTAINERENV_PREPEND_PATH=/opt/dhav/venv/bin:/opt/tools:/root/.local/bin
exec apptainer exec --nv --containall --cleanenv \
    --home "$STATE_DIR/home:/root" \
    -B "$STATE_DIR/tmp:/tmp" \
    -B "$BUNDLE_DIR/env:/opt/dhav:ro" \
    -B "$BUNDLE_DIR/tools:/opt/tools:ro" \
    -B "$REPO:/workspace/xterra" \
    -B "$MINE/.home/.claude:/root/.claude" \
    --env "PYTHONUNBUFFERED=1,PYTHONDONTWRITEBYTECODE=1,PYTHONPATH=/workspace/xterra,MUJOCO_GL=egl,PYOPENGL_PLATFORM=egl" \
    --env "CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-0},PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True" \
    --pwd /workspace/xterra \
    "$SIF" "$@"
