#!/bin/bash
# hwfaith round 4 (23 Nov): close the flat-speed gap of round 3's balanced arm (r3_b m1599) while keeping its
# full-strength-motor safety; e gives the faster r3_a m1599 r3_b's realistic-sensing recipe.
#   bash scripts/hpc_iter/launch_r4.sh a b c d e    # TOTAL_ITER=<n> (default 2500); DEPEND=<jobid> chains a further link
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
B="$NFLAT $HW $SM"                       # r3_b's recipe
declare -A KNOBS=(
  [a]="$B"                                                   # r3_b continued
  [b]="$NFLAT STRIDE_HW_LAW=0.4 STRIDE_HW_LO=0.6 $SM"        # fewer full-strength episodes -> evaluator-law flat speed
  [c]="$B STRIDE_PROGRESS=14"                                # stronger forward-progress reward
  [d]="$B XTC_W_ST=-0.5"                                     # + a teammate's thigh / trunk-corner clearance
  [e]="$B"                                                   # from r3_a (faster flat gait)
)
declare -A SRC=([a]=r3_b [b]=r3_b [c]=r3_b [d]=r3_b [e]=r3_a)
LOGS="$ITER/logs/him_rsl_rl/mjlab/stride_control"
for v in "$@"; do
  run="r4_${v}"
  if ! ls -d "$LOGS"/*_"$run" >/dev/null 2>&1; then
    mkdir -p "$LOGS/2026-11-23_00-00-00_$run"
    cp "$(ls "$LOGS"/*_${SRC[$v]}/model_1599.pt)" "$LOGS/2026-11-23_00-00-00_$run/model_1599.pt"
  fi
  qsub -P "$PROJECT" -q standard ${DEPEND:+-W depend=afterany:$DEPEND} -l walltime=01:00:00 -N "xt-${run}" \
    -o "$ITER/run/pbs_logs/${run}_$(date +%H%M)_after${DEPEND:-0}.out" \
    -v ITER="$ITER",RUN="$run",WARM_CKPT=iterations/it27_sprint_cat/warm/model_400.pt,TOTAL_ITER=${TOTAL_ITER:-2500},NUM_ENVS=${NUM_ENVS:-4096},CHUNK_SECONDS=${CHUNK_SECONDS:-3150},ENVS="$RECIPE ${KNOBS[$v]} ${EXTRA:-}" \
    "$ITER/scripts/hpc_iter/chunk_it28.pbs"
done
