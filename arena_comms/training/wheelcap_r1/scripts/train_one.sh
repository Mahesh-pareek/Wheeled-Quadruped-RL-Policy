#!/bin/bash
# Inside the container. Wheel-cap fine-tune of one PR 52 net (gallop: stage 18, gallop_lo: stage 19) with the wheel
# velocity target clipped at 34 rad/s and an overspeed penalty from 33 rad/s; resumes its own run in later jobs; when the
# run reaches TOTAL iterations it exports the net and builds final.pt with the deploy cap (WHEEL_VMAX=34).
# usage: train_one.sh TAG NET W ITERS TOTAL
set -e
TAG=$1 NET=$2 W=$3 ITERS=$4 TOTAL=$5
ITER="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"; cd "$ITER/train"; D="$ITER/scripts/wc_train"
PY=/opt/dhav/venv/bin/python
mkdir -p "$ITER/warm"
if [ "$NET" = gallop ]; then PARENT=submission/final_weights.pt; KF=knobs_gallop.txt; PARAMS=gallop_chain/stages/13_pushes_1p6_exported_gallop/params
else PARENT=gallop_chain/stages/19_gallop_band_recovery_exported_gallop_lo/model_600.pt; KF=knobs_stage19.txt; PARAMS=gallop_chain/stages/19_gallop_band_recovery_exported_gallop_lo/params; fi
WARM="$ITER/warm/${NET}_lr4.pt"
[ -f "$WARM" ] || $PY gallop_chain/stages/18_low_action_std_exported_gallop/make_warm.py "$PARENT" "$WARM" 0.28 1e-4
KNOBS="$(cat "$D/$KF") XT16_ANCHOR_CKPT=$WARM XT16_ANCHOR_W=1.0 XT16_ANCHOR_FLOOR=0.3 XT16_ANCHOR_ITERS=400 XTWC_VMAX=34 XTWC_W=$W XTWC_W0=33 XTWC_W1=35 XTWC_W_SLIP=${SLIP:-0} XTWC_SCHED=${SCHED:-}"
RUN=$(ls -1d logs/him_rsl_rl/mjlab/*/phase*/*_"$TAG" 2>/dev/null | tail -1 || true)
last() { ls -1 "$1"/model_*.pt 2>/dev/null | sed -E 's/.*model_([0-9]+)\.pt/\1 &/' | sort -n | tail -1; }
if [ -n "$RUN" ] && [ -n "$(last "$RUN")" ]; then
  read N LASTF <<< "$(last "$RUN")"
  START="--resume true --load_run $(basename "$RUN") --checkpoint $(basename "$LASTF")"; ITERS=$(( TOTAL - N < ITERS ? TOTAL - N : ITERS ))
else N=0; START="--warm_start $WARM"; ITERS=$(( TOTAL < ITERS ? TOTAL : ITERS )); fi
KNOBS="$KNOBS XTWC_IT0=$N"
echo "[wc] $TAG net=$NET W=$W slip=${SLIP:-0} sched=${SCHED:-none} from iteration $N, $ITERS more (target $TOTAL)"; echo "[wc] knobs: $KNOBS"
if [ "$ITERS" -gt 0 ]; then
  set +e
  env $KNOBS timeout -s INT 1560 $PY -u iterations/train.py it17_fastcap --task xTerra-Mjlab-Velocity-FastCap-Dhav1w-Phase1 \
    --num_envs 4096 --device cuda:0 --max_iterations $ITERS --experiment_name mjlab/dhav1w/it17_fastcap --run_name "$TAG" \
    $START --logger tensorboard --headless
  rc=$?; set -e; echo "[wc] training ended, status $rc"
  [ $rc = 0 ] || [ $rc = 124 ] || [ $rc = 130 ] || { echo "[wc] training failed"; exit $rc; }
fi
RUN=$(ls -1d logs/him_rsl_rl/mjlab/*/phase*/*_"$TAG" | tail -1); read N LASTF <<< "$(last "$RUN")"
echo "[wc] latest checkpoint $LASTF"
E="$ITER/train_out/$TAG"; mkdir -p "$E"; cp "$RUN"/params/*.yaml "$E/" 2>/dev/null || true
if [ "$N" -ge "$TOTAL" ] || [ "${TAG#wsmoke}" != "$TAG" ]; then
  $PY iterations/it10_heading/make_submission.py "$LASTF" "$PARAMS" "$NET" --sym 0 --vx 8.5 --out_root "$E/pkg" >/dev/null
  $PY policy/hip_clamp.py "$E/pkg/$NET" "$E/hc" 25
  $PY policy/euler_gallop.py "$E/hc" "$E/eu" 1.0 1.5
  $PY iterations/it10_heading/strip_debug.py "$E/eu/policy.pt" "$E/$NET.pt"
  cp "$LASTF" "$E/final_weights.pt"; echo "$RUN $LASTF" > "$E/source.txt"
  WHEEL_VMAX=34 $PY policy/build.py "$ITER/variants/$TAG" --net "$NET=$E/$NET.pt"
  echo "[wc] built variants/$TAG/final.pt"
fi
if [ "${TAG#wsmoke}" != "$TAG" ]; then
  echo "[smoke] export recipe on the shipped checkpoints (difference must be 0)"
  for n in gallop gallop_lo; do
    if [ $n = gallop ]; then C=submission/final_weights.pt; PP=gallop_chain/stages/13_pushes_1p6_exported_gallop/params
    else C=gallop_chain/stages/19_gallop_band_recovery_exported_gallop_lo/model_600.pt; PP=gallop_chain/stages/19_gallop_band_recovery_exported_gallop_lo/params; fi
    $PY iterations/it10_heading/make_submission.py $C $PP $n --sym 0 --vx 8.5 --out_root "$E/ref_$n" >/dev/null
    $PY policy/hip_clamp.py "$E/ref_$n/$n" "$E/ref_hc_$n" 25; $PY policy/euler_gallop.py "$E/ref_hc_$n" "$E/ref_eu_$n" 1.0 1.5
    $PY iterations/it10_heading/strip_debug.py "$E/ref_eu_$n/policy.pt" "$E/ref_$n.pt"
    $PY policy/eqcheck.py policy/nets/$n.pt "$E/ref_$n.pt" | tail -3
  done
  $PY policy/build.py "$ITER/variants/base" --check submission/final.pt | tail -2
  WHEEL_VMAX=34 $PY policy/build.py "$ITER/variants/cap34_only" | tail -1
  echo "[smoke] env.yaml against stage 19's (expect only the wheel clip and the overspeed term)"
  diff gallop_chain/stages/19_gallop_band_recovery_exported_gallop_lo/params/env.yaml "$E/env.yaml" | head -60 || true
  grep -c wheel_overspeed "$E/env.yaml"
fi
echo "[wc] DONE $TAG"
