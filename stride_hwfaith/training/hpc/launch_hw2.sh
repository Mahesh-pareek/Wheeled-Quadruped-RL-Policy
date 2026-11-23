#!/bin/bash
# hwfaith (23 Nov): it29_n m2300 (PR #23's sprint actor) continued with it29_n's recipe plus the 22 Nov feedback:
# leg motors randomised towards the measured P50 curve, a penalty on PD torque requested past the curve, posture.
# Queue one standard-queue GPU link per arm (login node, no compute):
#   bash scripts/hpc_iter/launch_hw2.sh g h        # fresh from PR #14's selected_sprint model_400 (PR #17's sprint actor)
# launch_hw2.sh = launch_hw.sh plus arms that start fresh from model_400 (no n checkpoint copied; TOTAL_ITER default 700).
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
POSE="STRIDE_W_joint_deviation_hip=-0.5 STRIDE_W_ang_vel_xy=-0.08 STRIDE_W_lin_vel_z=-3"
declare -A KNOBS=(
  [a]="$N"                                                   # control: n continued (same code)
  [b]="$N STRIDE_HW_LAW=0.5"                                 # half the episodes on a blend towards the measured curve
  [c]="$N STRIDE_HW_LAW=0.5 STRIDE_SAT_PEN=2"                # b + torque requested past the curve
  [d]="$N STRIDE_HW_LAW=0.5 STRIDE_SAT_PEN=2 $POSE"          # c + hips at zero, calm body
  [f]="$N STRIDE_HW_LAW=0.5 STRIDE_SAT_PEN=6"                # strong saturation penalty
  [g]="STRIDE_HW_LAW=0.5 XT28_DYN_COEF=0"                                  # PR #17's sprint actor + measured-curve blend only
)
FRESH=" g " 
LOGS="$ITER/logs/him_rsl_rl/mjlab/stride_control"
for v in "$@"; do
  run="hw_${v}"
  if [[ "$FRESH" == *" $v "* ]]; then :; elif ! ls -d "$LOGS"/*_"$run" >/dev/null 2>&1; then
    mkdir -p "$LOGS/2026-11-23_00-00-00_$run"
    cp "$ITER/run/ckpts/it29_n_m2300.pt" "$LOGS/2026-11-23_00-00-00_$run/model_2300.pt"
  fi
  qsub -P "$PROJECT" -q standard ${DEPEND:+-W depend=afterany:$DEPEND} -l walltime=01:00:00 -N "xt-${run}" \
    -o "$ITER/run/pbs_logs/${run}_$(date +%H%M)_after${DEPEND:-0}.out" \
    -v ITER="$ITER",RUN="$run",WARM_CKPT=iterations/it27_sprint_cat/warm/model_400.pt,TOTAL_ITER=${TOTAL_ITER:-$([[ "$FRESH" == *" $v "* ]] && echo 700 || echo 3000)},NUM_ENVS=${NUM_ENVS:-1024},CHUNK_SECONDS=${CHUNK_SECONDS:-3150},ENVS="$RECIPE ${KNOBS[$v]} ${EXTRA:-}" \
    "$ITER/scripts/hpc_iter/chunk_it28.pbs"
done
