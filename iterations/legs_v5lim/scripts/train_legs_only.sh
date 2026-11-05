#!/usr/bin/env bash
# Train the legs-only stage-1 policy.  Run INSIDE the container (the team launcher).
#
#   FOREGROUND=1 iterations/legs_v5lim/scripts/train_legs_only.sh
#   NUM_ENVS=256 MAX_ITER=20 RUN_NAME=legs_smoke iterations/legs_v5lim/scripts/train_legs_only.sh
#
# v2: crash-tolerant.  Run 1 died at iteration ~680 with
#   "The observation group 'critic' returned by the environment contains NaN values"
# (a known, occasional mjlab failure listed in the shared CLAUDE.md).  If the trainer
# exits with an error and a checkpoint exists, this script restarts it from the newest
# checkpoint, up to MAX_RESTARTS times.
set -euo pipefail                                        # stop on error, unset variable, or failed pipe

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"  # .../iterations/legs_v5lim, whatever the caller's cwd
cd "$HERE"                                               # trainer writes relative logs/ -> inside this folder

PY="${PY:-python}"                                       # interpreter; the launcher already puts the right one first on PATH
TASK="xTerra-Mjlab-Velocity-LegsOnly-Dhav1w-Phase0"      # must match register.TASK_ID
NUM_ENVS="${NUM_ENVS:-4096}"                             # A100: 4096-8192; laptop 6 GB: 1024
MAX_ITER="${MAX_ITER:-3000}"                             # TOTAL iterations wanted across all restarts
RUN_NAME="${RUN_NAME:-legs_$(date +%Y%m%d_%H%M%S)}" # unique name, prefixed with the owner (CLAUDE.md rule)
DEVICE="${DEVICE:-cuda:0}"                               # single GPU only (see train.py note)
MAX_RESTARTS="${MAX_RESTARTS:-8}"                        # how many crash-resumes to allow
LOG_BASE="logs/him_rsl_rl/mjlab/dhav1w/phase0"           # where train.py puts runs of a "...-Phase0" task

# warp and torch share GPU memory; expandable segments reduce fragmentation OOMs
# (same setting the shared launcher uses).
export PYTORCH_CUDA_ALLOC_CONF="${PYTORCH_CUDA_ALLOC_CONF:-expandable_segments:True}"

# Newest run directory of THIS run name that already holds a checkpoint (empty if none).
newest_run_with_ckpt() {
  local d
  for d in $(ls -1d "$LOG_BASE"/*_"$RUN_NAME" 2>/dev/null | sort -r); do
    if ls "$d"/model_*.pt >/dev/null 2>&1; then echo "$d"; return 0; fi
  done
  return 1
}

attempt=0
resume_args=()                                           # empty on the first attempt
iters="$MAX_ITER"                                        # iterations to run in this attempt

while true; do
  set +e                                                 # a crash must not abort this script
  "$PY" "$HERE/train.py" \
    --task "$TASK" \
    --num_envs "$NUM_ENVS" \
    --max_iterations "$iters" \
    --run_name "$RUN_NAME" \
    --device "$DEVICE" \
    --headless \
    --logger tensorboard \
    "${resume_args[@]}" \
    "$@"                                                 # extra flags pass straight through (e.g. --seed 7)
  rc=$?
  set -e
  [ "$rc" -eq 0 ] && exit 0                              # finished normally

  attempt=$((attempt + 1))
  if [ "$attempt" -gt "$MAX_RESTARTS" ]; then
    echo "[supervisor] giving up after $MAX_RESTARTS restarts (last exit code $rc)" >&2
    exit "$rc"
  fi
  run_dir="$(newest_run_with_ckpt)" || { echo "[supervisor] crash before any checkpoint; not resuming" >&2; exit "$rc"; }
  last=$(ls "$run_dir"/model_*.pt | sed 's/.*model_//; s/\.pt//' | sort -n | tail -1)   # newest iteration number
  iters=$((MAX_ITER - last))                             # iterations still owed
  if [ "$iters" -le 0 ]; then echo "[supervisor] target reached ($last)"; exit 0; fi
  echo "[supervisor] exit $rc; restart $attempt/$MAX_RESTARTS from $(basename "$run_dir") model_$last.pt, $iters iterations left" >&2
  resume_args=(--resume true --load_run "$(basename "$run_dir")" --checkpoint 'model_.*.pt')
done
