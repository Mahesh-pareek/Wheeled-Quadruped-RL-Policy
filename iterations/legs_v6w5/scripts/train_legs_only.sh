#!/usr/bin/env bash
# Train the legs-only stage-1 policy.  Run INSIDE the container (the team launcher).
#
#   FOREGROUND=1 iterations/legs_v6w5/scripts/train_legs_only.sh
#   NUM_ENVS=256 MAX_ITER=20 RUN_NAME=legs_smoke iterations/legs_v6w5/scripts/train_legs_only.sh
#
# v2: crash-tolerant.  Run 1 died at iteration ~680 with
#   "The observation group 'critic' returned by the environment contains NaN values"
# (a known, occasional mjlab failure listed in the shared CLAUDE.md).  If the trainer
# exits with an error and a checkpoint exists, this script restarts it from the newest
# checkpoint, up to MAX_RESTARTS times.
set -euo pipefail                                        # stop on error, unset variable, or failed pipe

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"  # .../iterations/legs_v6w5, whatever the caller's cwd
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

# A checkpoint is a zip archive.  A job killed while torch.save is writing leaves a
# truncated one, and resuming from it would crash the next job, so only intact
# archives are ever resumed from.
ckpt_ok() {
  "$PY" -c 'import sys, zipfile; z = zipfile.ZipFile(sys.argv[1]); sys.exit(0 if z.testzip() is None else 1)' "$1" 2>/dev/null
}

# Pick the highest-iteration INTACT checkpoint across every run directory of THIS run
# name (a crash-restart or a new chunk each start a new timestamped directory).
# Sets RESUME_FILE / RESUME_N; returns 1 when there is nothing to resume from.
pick_resume() {
  local f n best="" bestn=-1
  for f in $(ls -1 "$LOG_BASE"/*_"$RUN_NAME"/model_*.pt 2>/dev/null); do
    n=$(basename "$f" .pt); n=${n#model_}
    [ "$n" -ge "$bestn" ] || continue
    ckpt_ok "$f" || { echo "[supervisor] skipping unreadable $f" >&2; continue; }
    best="$f"; bestn="$n"
  done
  [ -n "$best" ] || return 1
  RESUME_FILE="$best"; RESUME_N="$bestn"
}

# Resume arguments for RESUME_FILE.  The checkpoint is named EXACTLY (not the
# 'model_.*.pt' pattern), so mjlab loads the file that passed ckpt_ok.
set_resume_args() {
  resume_args=(--resume true --load_run "$(basename "$(dirname "$RESUME_FILE")")"
               --checkpoint "$(basename "$RESUME_FILE")")
  iters=$((MAX_ITER - RESUME_N))                         # iterations still owed
}

# CHUNK_SECONDS (v7): train for at most this long, then exit 0 so the NEXT chained job
# continues.  For the debug queue's 30-minute cap.  Unset = no limit (all earlier runs).
deadline=""
[ -n "${CHUNK_SECONDS:-}" ] && deadline=$(( $(date +%s) + CHUNK_SECONDS ))

warm_args=()
resume_args=()
iters="$MAX_ITER"
if pick_resume; then
  # A previous job of this run name already trained: continue it.  This is what lets a
  # chain of short jobs act as one long run.  The warm start is NOT repeated: its
  # weights are already inside the checkpoint, and train.py rejects it with --resume.
  set_resume_args
  if [ "$iters" -le 0 ]; then echo "[supervisor] target already reached (model_$RESUME_N)"; exit 0; fi
  echo "[supervisor] continuing from $(basename "$(dirname "$RESUME_FILE")")/model_$RESUME_N.pt, $iters iterations left"
else
  # Fresh run.  WARM_START=<checkpoint path> donates actor+critic weights (fresh
  # optimizer and curriculum).
  [ -n "${WARM_START:-}" ] && warm_args=(--warm_start "$WARM_START")
fi

attempt=0
while true; do
  limit=()
  if [ -n "$deadline" ]; then
    remaining=$(( deadline - $(date +%s) ))
    if [ "$remaining" -lt "${CHUNK_MIN_LEFT:-120}" ]; then echo "[chunk] time budget used up; the next job continues"; exit 0; fi
    # SIGINT first, SIGKILL 60 s later if it does not stop.
    limit=(timeout --signal=INT --kill-after=60 "$remaining")
  fi
  set +e                                                 # a crash must not abort this script
  "${limit[@]}" "$PY" "$HERE/train.py" \
    --task "$TASK" \
    --num_envs "$NUM_ENVS" \
    --max_iterations "$iters" \
    --run_name "$RUN_NAME" \
    --device "$DEVICE" \
    --headless \
    --logger tensorboard \
    "${warm_args[@]}" \
    "${resume_args[@]}" \
    "$@"                                                 # extra flags pass straight through (e.g. --seed 7)
  rc=$?
  set -e
  [ "$rc" -eq 0 ] && exit 0                              # finished normally

  # Stopped by our own time budget (timeout exits 124, or 137 if it had to SIGKILL):
  # not a crash.  Exit cleanly so the chained job resumes from the last checkpoint.
  if [ -n "$deadline" ] && { [ "$rc" -eq 124 ] || [ "$rc" -eq 137 ] || [ "$(date +%s)" -ge "$deadline" ]; }; then
    echo "[chunk] time budget used (exit $rc); the next job continues"
    exit 0
  fi

  attempt=$((attempt + 1))
  if [ "$attempt" -gt "$MAX_RESTARTS" ]; then
    echo "[supervisor] giving up after $MAX_RESTARTS restarts (last exit code $rc)" >&2
    exit "$rc"
  fi
  pick_resume || { echo "[supervisor] crash before any checkpoint; not resuming" >&2; exit "$rc"; }
  set_resume_args
  if [ "$iters" -le 0 ]; then echo "[supervisor] target reached (model_$RESUME_N)"; exit 0; fi
  echo "[supervisor] exit $rc; restart $attempt/$MAX_RESTARTS from $(basename "$(dirname "$RESUME_FILE")")/model_$RESUME_N.pt, $iters iterations left" >&2
  warm_args=()                                           # never combine with --resume
done
