#!/bin/bash
# Inside the container. Wheel-cap ROUND 2 (3 Dec, PR #51): continue a round-1 net (SRC = wC for gallop, wR for gallop_lo)
# under the 34 rad/s clip with the round-2 terms given in X2 ("+"-separated KEY:VALUE knobs, ":" for "=", appended last so they win).
# Anchor: to the round-1 net itself, 1.0 -> 0 over the first 150 iterations (no floor). Resumes its own run; exports and
# builds final.pt (WHEEL_VMAX=34) at TOTAL, or right away for a tag starting with r2smoke.
# usage: train_two.sh TAG NET SRC ITERS TOTAL   (env: X2)
set -e
TAG=$1 NET=$2 SRC=$3 ITERS=$4 TOTAL=$5
ITER="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"; cd "$ITER/train"; D="$ITER/scripts/wc_train"
PY=/opt/dhav/venv/bin/python
last() { ls -1 "$1"/model_*.pt 2>/dev/null | sed -E 's/.*model_([0-9]+)\.pt/\1 &/' | sort -n | tail -1; }
if [ "$NET" = gallop ]; then KF=knobs_gallop.txt; PARAMS=gallop_chain/stages/13_pushes_1p6_exported_gallop/params
else KF=knobs_stage19.txt; PARAMS=gallop_chain/stages/19_gallop_band_recovery_exported_gallop_lo/params; fi
SRUN=$(ls -1d logs/him_rsl_rl/mjlab/*/phase*/*_"$SRC" | tail -1); read SN SRCF <<< "$(last "$SRUN")"
WARM="$ITER/warm/${SRC}_r2.pt"
[ -f "$WARM" ] || $PY gallop_chain/stages/18_low_action_std_exported_gallop/make_warm.py "$SRCF" "$WARM" 0.28 1e-4
X2D=$(echo "${X2:-}" | tr "+:" " ="); KNOBS="$(cat "$D/$KF") XT16_ANCHOR_CKPT=$WARM XT16_ANCHOR_W=1.0 XT16_ANCHOR_FLOOR=0 XT16_ANCHOR_ITERS=150 XTWC_VMAX=34 XTWC_W=-3 XTWC_W0=33 XTWC_W1=35 XTWC_LOG_HIP=25 $X2D"
RUN=$(ls -1d logs/him_rsl_rl/mjlab/*/phase*/*_"$TAG" 2>/dev/null | tail -1 || true)
if [ -n "$RUN" ] && [ -n "$(last "$RUN")" ]; then
  read N LASTF <<< "$(last "$RUN")"
  START="--resume true --load_run $(basename "$RUN") --checkpoint $(basename "$LASTF")"; ITERS=$(( TOTAL - N < ITERS ? TOTAL - N : ITERS ))
else N=0; START="--warm_start $WARM"; ITERS=$(( TOTAL < ITERS ? TOTAL : ITERS )); fi
KNOBS="$KNOBS XTWC_IT0=$N"
echo "[r2] $TAG net=$NET from $SRCF, at iteration $N, $ITERS more (target $TOTAL)"; echo "[r2] knobs: $KNOBS"
if [ "$ITERS" -gt 0 ]; then
  set +e
  env $KNOBS timeout -s INT 1560 $PY -u iterations/train.py it17_fastcap --task xTerra-Mjlab-Velocity-FastCap-Dhav1w-Phase1 \
    --num_envs 4096 --device cuda:0 --max_iterations $ITERS --experiment_name mjlab/dhav1w/it17_fastcap --run_name "$TAG" \
    $START --logger tensorboard --headless
  rc=$?; set -e; echo "[r2] training ended, status $rc"
  [ $rc = 0 ] || [ $rc = 124 ] || [ $rc = 130 ] || { echo "[r2] training failed"; exit $rc; }
fi
RUN=$(ls -1d logs/him_rsl_rl/mjlab/*/phase*/*_"$TAG" | tail -1); read N LASTF <<< "$(last "$RUN")"
echo "[r2] latest checkpoint $LASTF"
E="$ITER/train_out/$TAG"; mkdir -p "$E"; cp "$RUN"/params/*.yaml "$E/" 2>/dev/null || true
if [ "$N" -ge "$((TOTAL - 2))" ] || [ "${TAG#r2smoke}" != "$TAG" ]; then
  $PY iterations/it10_heading/make_submission.py "$LASTF" "$PARAMS" "$NET" --sym 0 --vx 8.5 --out_root "$E/pkg" >/dev/null
  $PY policy/hip_clamp.py "$E/pkg/$NET" "$E/hc" 25
  $PY policy/euler_gallop.py "$E/hc" "$E/eu" 1.0 1.5
  $PY iterations/it10_heading/strip_debug.py "$E/eu/policy.pt" "$E/$NET.pt"
  cp "$LASTF" "$E/final_weights.pt"; echo "$RUN $LASTF" > "$E/source.txt"
  WHEEL_VMAX=34 $PY policy/build.py "$ITER/variants/$TAG" --net "$NET=$E/$NET.pt"
  echo "[r2] built variants/$TAG/final.pt"
fi
if [ "${TAG#r2smoke}" != "$TAG" ]; then
  echo "[smoke] round-2 terms in env.yaml:"; grep -nE 'wheel_slip|xty_hip_band|wheel_cap_hip_log|std_max' "$E/env.yaml" | head -20
fi
echo "[r2] DONE $TAG"
