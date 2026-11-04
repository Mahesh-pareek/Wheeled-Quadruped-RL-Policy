#!/usr/bin/env bash
# Crash-tolerant training, adapted from Gyan's legs_only/scripts/train_legs_only.sh.
# Run INSIDE the team container (run_dhav.sh), on a GPU node.
#
#   RUN_NAME=mahesh_s1 NUM_ENVS=4096 MAX_ITER=1500 scripts/pragya/train_resilient.sh
#   RUN_NAME=mahesh_s1 ... scripts/pragya/train_resilient.sh --seed 7   # extra args pass through
#
# mjlab runs occasionally die with NaN in the critic observations. If the trainer
# exits with an error, this restarts it from the newest readable checkpoint of
# RUN_NAME, up to MAX_RESTARTS times. Starting it again with the same RUN_NAME also
# resumes, so a job that hit its walltime can simply be resubmitted.
#
# MAX_ITER is the total wanted across all restarts. train.py's --max_iterations is
# added to the checkpoint's iteration on resume, so only the remainder is passed.
# Keep NUM_ENVS the same across restarts, or terrain levels cannot be restored.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO"

PY="${PY:-python}"
TASK="${TASK:-xTerra-Mjlab-Velocity-HighSpeed-Dhav1w-Phase1}"
NUM_ENVS="${NUM_ENVS:-4096}"
MAX_ITER="${MAX_ITER:-1500}"
RUN_NAME="${RUN_NAME:?RUN_NAME not set (use a unique mahesh_... name)}"
EXPERIMENT="${EXPERIMENT:-mjlab/dhav1w/highspeed}"
DEVICE="${DEVICE:-cuda:0}"
MAX_RESTARTS="${MAX_RESTARTS:-8}"
LOG_ROOT="${LOG_ROOT:-logs/him_rsl_rl}"

export PYTORCH_CUDA_ALLOC_CONF="${PYTORCH_CUDA_ALLOC_CONF:-expandable_segments:True}"

# Prints the newest checkpoint of this run that loads, skipping truncated files.
# Each resume makes a new timestamped run dir, so search all of them.
newest_checkpoint() {
  local ck
  while IFS= read -r ck; do
    if "$PY" -c "import sys, torch; torch.load(sys.argv[1], map_location='cpu', weights_only=False)" "$ck" 2>/dev/null; then
      printf '%s\n' "$ck"
      return 0
    fi
    echo "[resilient] skipping unreadable checkpoint $ck" >&2
  done < <(find "$LOG_ROOT" -type f -path "*_${RUN_NAME}/model_*.pt" 2>/dev/null \
    | awk -F'model_' '{ n = $NF; sub(/\.pt$/, "", n); print n + 0, $0 }' \
    | sort -k1,1nr | cut -d' ' -f2-)
  return 1
}

# Sets resume_args and iters from the newest checkpoint. Returns 1 if there is none,
# and exits successfully if the run has already reached MAX_ITER.
plan_resume() {
  local ck last
  ck="$(newest_checkpoint)" || return 1
  last="$(basename "$ck" .pt)"
  last="${last#model_}"
  # A complete run of N iterations ends with model_(N-1).pt.
  if [ "$last" -ge "$((MAX_ITER - 1))" ]; then
    echo "[resilient] target reached: $ck"
    exit 0
  fi
  iters=$((MAX_ITER - last))
  resume_args=(--resume true --load_run "$(basename "$(dirname "$ck")")" --checkpoint "model_${last}\.pt$")
  echo "[resilient] resuming from $ck, $iters iterations left"
}

attempt=0
iters="$MAX_ITER"
resume_args=()
if ! plan_resume; then
  echo "[resilient] no checkpoint for $RUN_NAME, starting fresh"
  # WARM_START only applies to a fresh run: train.py refuses it with --resume.
  if [ -n "${WARM_START:-}" ]; then
    resume_args=(--warm_start "$WARM_START")
    echo "[resilient] warm start from $WARM_START"
  fi
fi

while true; do
  set +e  # a crash must not abort this script
  "$PY" -u scripts/mjlab/train.py \
    --task "$TASK" \
    --num_envs "$NUM_ENVS" \
    --device "$DEVICE" \
    --max_iterations "$iters" \
    --experiment_name "$EXPERIMENT" \
    --run_name "$RUN_NAME" \
    --logger tensorboard \
    --headless \
    "${resume_args[@]+"${resume_args[@]}"}" \
    "$@"
  rc=$?
  set -e
  [ "$rc" -eq 0 ] && exit 0

  attempt=$((attempt + 1))
  if [ "$attempt" -gt "$MAX_RESTARTS" ]; then
    echo "[resilient] giving up after $MAX_RESTARTS restarts (last exit code $rc)" >&2
    exit "$rc"
  fi
  resume_args=()
  if ! plan_resume; then
    echo "[resilient] crash before any checkpoint, not resuming (exit code $rc)" >&2
    exit "$rc"
  fi
  echo "[resilient] exit code $rc, restart $attempt/$MAX_RESTARTS" >&2
done
