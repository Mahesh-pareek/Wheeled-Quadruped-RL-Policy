#!/bin/bash
# riskfix rounds: one training link per arm (STEPS iterations past its source) + a chained read-out on PR #27's package.
#   ROUND=1 STEPS=500 bash iterations/riskfix/hpc/launch_rf.sh s1 s2 b1 b0
# Sprint arms (s*) continue a sprint checkpoint with PR #27's recipe (r6_a); baseline arms (b*) fine-tune PR #17's baseline
# actor (warm start from iterations/riskfix/warm/baseline_warm.pt, or continue a b* checkpoint).
set -euo pipefail
ITER="$(cd "$(dirname "$0")/../../.." && pwd)"
PROJECT="$(cat "$ITER/../.pbs_project")"
mkdir -p "$ITER/run/pbs_logs"
COMMON="STRIDE_LEG_STD=0.15 STRIDE_WHEEL_STD=0.15 STRIDE_YAW_RATE=1 STRIDE_ANCHOR=0.02 STRIDE_DEFAULT_POSE=1 \
STRIDE_SIM_DT=0.0025 STRIDE_SAVE_INTERVAL=50 STRIDE_IMPRATIO=100 STRIDE_SYMMETRY=0.1 STRIDE_LR=0.00008 \
STRIDE_DECIMATION=8 STRIDE_PAYLOAD=rigid STRIDE_ENTROPY=0.0005 \
STRIDE_IMU_TAU=0.3:2 STRIDE_IMU_EXACT=0.3 STRIDE_GYRO_BIAS=0.02 STRIDE_TRAIN_DELAY=4 STRIDE_RESET_STD=1 STRIDE_OBS_DELAY=0.5 \
STRIDE_SURFACES=mixed STRIDE_SURF_LEVEL=0.7 STRIDE_NOMINAL_FRACTION=0.65 XT28_DYN_COEF=0 \
STRIDE_HW_LAW=0.6 STRIDE_HW_LO=0.6 STRIDE_W_action_rate=-0.04 STRIDE_W_smoothness=-0.02 XTC_W_ST=-0.5"
SPRINT="$COMMON STRIDE_SPEED_CAP=9.5 STRIDE_PROGRESS=10.0 STRIDE_STRAIGHT_LANES=18 STRIDE_CLEARANCE_WEIGHT=200 \
STRIDE_HEADING_TAU=20 STRIDE_FAST_BAND=0.5 STRIDE_PROFILE=fast"            # = PR #27's sprint (r6_a) recipe
BASE="$COMMON STRIDE_SPEED_CAP=7.0 STRIDE_HEADING_TAU=4 STRIDE_CLEARANCE_WEIGHT=200 STRIDE_PROFILE=mixed"
RISK="STRIDE_WHEEL_HIP=20 STRIDE_W_joint_deviation_hip=-0.5"               # wheel under hip, hips near zero
source "$ITER/iterations/riskfix/hpc/round_${ROUND}.sh"                     # sets KNOBS[v], SRC[v] (run:N or warm)
LOGS="$ITER/logs/him_rsl_rl/mjlab/stride_control"
for v in "$@"; do
  run="rf${ROUND}_${v}"; src=${SRC[$v]}
  if [ "$src" = warm ]; then n0=0; WARM=iterations/riskfix/warm/baseline_warm.pt
  else
    n0=${src##*:}; WARM=iterations/it27_sprint_cat/warm/model_400.pt
    if ! ls -d "$LOGS"/*_"$run" >/dev/null 2>&1; then
      mkdir -p "$LOGS/2026-11-27_00-00-00_$run"
      cp "$(ls "$LOGS"/*_${src%%:*}/model_${n0}.pt | tail -1)" "$LOGS/2026-11-27_00-00-00_$run/model_${n0}.pt"
    fi
  fi
  n1=$((n0 + ${STEPS:-500})); ne=$((n1 - 1))   # the last save of a link is model_<n1 - 1> (fresh and resumed)
  mkdir -p "$ITER/run/envs"; ef="$ITER/run/envs/${run}.env"   # qsub -v refuses long values: knobs go by file
  [ -e "$ef" ] || echo "${KNOBS[$v]}" > "$ef"
  J=$(qsub -P "$PROJECT" -q ${QUEUE:-standard} -l walltime=01:00:00 -N "rf-${run}" \
    -o "$ITER/run/pbs_logs/${run}_$(date +%H%M).out" \
    -v ITER="$ITER",RUN="$run",WARM_CKPT=$WARM,TOTAL_ITER=$n1,NUM_ENVS=${NUM_ENVS:-4096},CHUNK_SECONDS=${CHUNK_SECONDS:-3150},ENVFILE="$ef" \
    "$ITER/iterations/riskfix/hpc/chunk_rf.pbs")
  case $v in s*) spec="${run}_m$ne@${run}:$ne/-";; *) spec="${run}_m$ne@-/${run}:$ne";; esac
  E=$(qsub -P "$PROJECT" -q ${QUEUE:-standard} -W depend=afterany:$J -N "re-${run}" -o "$ITER/run/pbs_logs/eval_${run}.out" \
    -v ITER="$ITER",SPECS="$spec",SUITES="${SUITES:-real hard ideal risk}" "$ITER/iterations/riskfix/hpc/eval_rf.pbs")
  echo "$v=$J $E $spec"
done
