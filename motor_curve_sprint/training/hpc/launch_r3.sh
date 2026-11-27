#!/bin/bash
# hwfaith round 3 (23 Nov): round 2's winner recipe (r2_d: HW_LAW .6 + HW_LO .6 + smoother actions) on PR #17's own
# flat sprint lineage (hw_g m699 = PR #14 model_400 + 300 its of measured-curve blend), to keep its flat top speed.
#   bash scripts/hpc_iter/launch_r3.sh a b    # TOTAL_ITER=<n> (default 1600); DEPEND=<jobid> chains a further link
set -euo pipefail
ITER="$(cd "$(dirname "$0")/../.." && pwd)"
PROJECT="$(cat "$ITER/../.pbs_project")"
mkdir -p "$ITER/run/pbs_logs"
RECIPE="STRIDE_LEG_STD=0.15 STRIDE_WHEEL_STD=0.15 STRIDE_YAW_RATE=1 STRIDE_SPEED_CAP=9.5 STRIDE_PROGRESS=10.0 \
STRIDE_ANCHOR=0.02 STRIDE_DEFAULT_POSE=1 STRIDE_SIM_DT=0.0025 STRIDE_STRAIGHT_LANES=18 \
STRIDE_CLEARANCE_WEIGHT=200 STRIDE_HEADING_TAU=20 STRIDE_SAVE_INTERVAL=25 STRIDE_IMPRATIO=100 \
STRIDE_SYMMETRY=0.1 STRIDE_FAST_BAND=0.5 STRIDE_LR=0.00008 STRIDE_PROFILE=fast \
STRIDE_DECIMATION=8 STRIDE_PAYLOAD=rigid STRIDE_ENTROPY=0.0005"
N="STRIDE_IMU_TAU=0.3:2 STRIDE_IMU_EXACT=0.3 STRIDE_GYRO_BIAS=0.02 STRIDE_TRAIN_DELAY=4 STRIDE_RESET_STD=1 STRIDE_OBS_DELAY=0.5 \
STRIDE_SURFACES=mixed STRIDE_SURF_LEVEL=0.7 STRIDE_NOMINAL_FRACTION=0.65 XT28_DYN_COEF=0"
HW="STRIDE_HW_LAW=0.6 STRIDE_HW_LO=0.6"   # 60 % of episodes at 60-100 % of the way to the measured curve
NFLAT="STRIDE_IMU_TAU=0.3:2 STRIDE_IMU_EXACT=0.3 STRIDE_GYRO_BIAS=0.02 STRIDE_TRAIN_DELAY=4 STRIDE_RESET_STD=1 STRIDE_OBS_DELAY=0.5 XT28_DYN_COEF=0"
SM="STRIDE_W_action_rate=-0.04 STRIDE_W_smoothness=-0.02"
declare -A KNOBS=(
  [a]="XT28_DYN_COEF=0 $HW $SM"          # ideal sensing, flat (PR #17 sprint's own world)
  [b]="$NFLAT $HW $SM"                # + realistic sensing / delays, still flat
)
LOGS="$ITER/logs/him_rsl_rl/mjlab/stride_control"
for v in "$@"; do
  run="r3_${v}"
  if ! ls -d "$LOGS"/*_"$run" >/dev/null 2>&1; then
    mkdir -p "$LOGS/2026-11-23_00-00-00_$run"
    cp "$(ls "$LOGS"/*_hw_g/model_699.pt)" "$LOGS/2026-11-23_00-00-00_$run/model_699.pt"
  fi
  qsub -P "$PROJECT" -q standard ${DEPEND:+-W depend=afterany:$DEPEND} -l walltime=01:00:00 -N "xt-${run}" \
    -o "$ITER/run/pbs_logs/${run}_$(date +%H%M)_after${DEPEND:-0}.out" \
    -v ITER="$ITER",RUN="$run",WARM_CKPT=iterations/it27_sprint_cat/warm/model_400.pt,TOTAL_ITER=${TOTAL_ITER:-1600},NUM_ENVS=${NUM_ENVS:-4096},CHUNK_SECONDS=${CHUNK_SECONDS:-3150},ENVS="$RECIPE ${KNOBS[$v]} ${EXTRA:-}" \
    "$ITER/scripts/hpc_iter/chunk_it28.pbs"
done
