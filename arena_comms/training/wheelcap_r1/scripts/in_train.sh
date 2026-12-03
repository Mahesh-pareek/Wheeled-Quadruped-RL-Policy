#!/bin/bash
# Run a command in the shared container for TRAINING. usage: in_train.sh <job tag> command...
# Writes stay inside the iteration (home, /tmp, caches under state/<tag>); the shared environment is read-only.
ITER="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"; BUNDLE="$(cd "$ITER/../../.." && pwd)"; TAG=$1; shift
type module >/dev/null 2>&1 || source /etc/profile >/dev/null 2>&1
command -v apptainer >/dev/null 2>&1 || module load Apptainer/1.4.5 2>/dev/null || module load singularity/4.3.5 2>/dev/null
RUNNER="$(command -v apptainer || command -v singularity)"; [ -n "$RUNNER" ] || { echo "no apptainer"; exit 1; }
ST="$ITER/state/$TAG"; mkdir -p "$ST/home" "$ST/tmp" "$ST/apptainer"
export APPTAINER_CACHEDIR="$ST/apptainer" APPTAINER_CONFIGDIR="$ST/apptainer" APPTAINER_TMPDIR="$ST/tmp"
export SINGULARITY_CACHEDIR="$ST/apptainer" SINGULARITY_CONFIGDIR="$ST/apptainer" SINGULARITY_TMPDIR="$ST/tmp"
exec "$RUNNER" exec --nv --containall --cleanenv --home "$ST/home:/root" -B "$ST/tmp:/tmp" -B "$BUNDLE/env:/opt/dhav:ro" -B "$ITER:$ITER" --pwd "$ITER/train" \
    --env "PYTHONUNBUFFERED=1,PYTHONDONTWRITEBYTECODE=1,DHAV_REPO=$ITER/train,PYTHONPATH=$ITER/train,SLIP=${SLIP:-0},SCHED=${SCHED:-},X2=${X2:-},MUJOCO_GL=egl,PYOPENGL_PLATFORM=egl" \
    --env "MPLCONFIGDIR=/tmp/mpl,XDG_CACHE_HOME=/tmp/cache,WARP_CACHE_PATH=/tmp/warp,OMP_NUM_THREADS=8,CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-0}" \
    "$BUNDLE/isaac-go2w.sif" "$@"
