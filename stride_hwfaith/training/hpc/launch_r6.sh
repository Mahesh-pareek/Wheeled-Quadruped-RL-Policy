#!/bin/bash
# hwfaith round 6 (23 Nov): the only lineage safe on full-strength motors (hw_b -> r2_d, 21/21 on 2 seeds) trained on
# mixed surfaces; the fast lineage (r3 -> r5) trained flat and fails on grass / slopes / roots / marble. Put the fast
# gait on surfaces, with and without the motor-law critic (STRIDE_LAW_CRITIC=1).
#   bash scripts/hpc_iter/launch_r6.sh a b c d e    # each arm trains STEPS (default 600) past its source checkpoint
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
NS="${N/STRIDE_SURF_LEVEL=0.7/STRIDE_SURF_LEVEL=0.4}"   # milder surfaces
C="XTC_W_ST=-0.5"
declare -A KNOBS=(
  [a]="$N $HW $SM $C"                                        # fast gait + mixed surfaces
  [b]="$N $HW $SM $C STRIDE_LAW_CRITIC=1"                    # a + critic sees the motor law
  [c]="$NS $HW $SM $C STRIDE_LAW_CRITIC=1"                   # b on milder surfaces (keep flat speed)
  [d]="$N $HW $SM $C STRIDE_LAW_CRITIC=1 STRIDE_PROGRESS=12" # safe lineage, speed push
  [e]="$N $HW $SM $C STRIDE_LAW_CRITIC=1"                    # fastest checkpoint (r5_b m2800) + surfaces
)
declare -A SRC=([a]=r4_e:2499 [b]=r4_e:2499 [c]=r4_e:2499 [d]=r2_d:3899 [e]=r5_b:2800)
LOGS="$ITER/logs/him_rsl_rl/mjlab/stride_control"
for v in "$@"; do
  run="r6_${v}"; src=${SRC[$v]%%:*}; n0=${SRC[$v]##*:}; n1=$((n0 + ${STEPS:-600})); ne=$((n1 - 1)); nm=$((n0 + 300))
  if ! ls -d "$LOGS"/*_"$run" >/dev/null 2>&1; then
    mkdir -p "$LOGS/2026-11-23_00-00-00_$run"
    cp "$(ls "$LOGS"/*_${src}/model_${n0}.pt)" "$LOGS/2026-11-23_00-00-00_$run/model_${n0}.pt"
  fi
  J=$(qsub -P "$PROJECT" -q standard ${DEPEND:+-W depend=afterany:$DEPEND} -l walltime=01:00:00 -N "xt-${run}" \
    -o "$ITER/run/pbs_logs/${run}_$(date +%H%M)_after${DEPEND:-0}.out" \
    -v ITER="$ITER",RUN="$run",WARM_CKPT=iterations/it27_sprint_cat/warm/model_400.pt,TOTAL_ITER=$n1,NUM_ENVS=${NUM_ENVS:-4096},CHUNK_SECONDS=${CHUNK_SECONDS:-3150},ENVS="$RECIPE ${KNOBS[$v]} ${EXTRA:-}" \
    "$ITER/scripts/hpc_iter/chunk_it28.pbs")
  E=$(qsub -P "$PROJECT" -W depend=afterany:$J -N "xe-${run}" -o "$ITER/run/pbs_logs/eval_${run}.out" \
    -v ITER="$ITER",ITEMS="${run}:$ne rp5:open_${run}_m$ne ${run}:$nm rp5:open_${run}_m$nm",SUITES="look real_p50 real ideal" \
    "$ITER/scripts/hpc_iter/eval_hw2.pbs")
  echo "$v=$J $E"
done
