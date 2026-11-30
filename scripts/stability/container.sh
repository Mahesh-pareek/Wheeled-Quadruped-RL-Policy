#!/bin/bash
# Run a command inside the team's training container (same setup as scripts/gallop_idh/run.sh), with the stability
# bundle mounted at /workspace/stab.
#   STAB_BUNDLE  this bundle (trees/, ck/, scripts/stability/, out/); default: two levels above this script
#   XT_BUNDLE    folder holding isaac-go2w.sif (or xterra.sif), env/ and tools/
set -euo pipefail
B="${STAB_BUNDLE:-$(cd "$(dirname "$0")/../.." && pwd)}"
XB="${XT_BUNDLE:?set XT_BUNDLE to the folder with the container image, env/ and tools/}"
SIF="${XT_SIF:-$XB/isaac-go2w.sif}"; [ -f "$SIF" ] || SIF="$XB/xterra.sif"
ST="$B/run/state"; mkdir -p "$ST/home" "$ST/tmp"
command -v apptainer >/dev/null 2>&1 || module load Apptainer/1.4.5
export APPTAINERENV_PREPEND_PATH=/opt/dhav/venv/bin:/opt/tools:/root/.local/bin
exec apptainer exec --nv --containall --cleanenv \
    --home "$ST/home:/root" -B "$ST/tmp:/tmp" \
    -B "$XB/env:/opt/dhav:ro" -B "$XB/tools:/opt/tools:ro" -B "$B:/workspace/stab" \
    --env "PYTHONUNBUFFERED=1,PYTHONDONTWRITEBYTECODE=1,MUJOCO_GL=egl,PYOPENGL_PLATFORM=egl,STAB_ROOT=/workspace/stab" \
    --env "CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-0},PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True" \
    --pwd /workspace/stab "$SIF" "$@"
