#!/bin/bash
# it29 (Stride sprint + realistic sensing: IMU-filtered tilt, gyro bias, command delay): queue inside this iteration folder (login node, no compute).
#   bash scripts/hpc_iter/launch_it29.sh a b      # one 29 min debug link per variant
#   DEPEND=<jobid> EXTRA="STRIDE_SURFACES=mixed" bash scripts/hpc_iter/launch_it29.sh b   # chained link, extra knobs
set -euo pipefail
ITER="$(cd "$(dirname "$0")/../.." && pwd)"
PROJECT="$(cat "$ITER/../.pbs_project")"
mkdir -p "$ITER/run/pbs_logs"
# PR #14's selected_sprint stage (lineage/stride_control_v3/selected_sprint/experiment.json), unchanged
RECIPE="STRIDE_LEG_STD=0.15 STRIDE_WHEEL_STD=0.15 STRIDE_YAW_RATE=1 STRIDE_SPEED_CAP=9.5 STRIDE_PROGRESS=10.0 \
STRIDE_ANCHOR=0.02 STRIDE_TRAIN_DELAY=0 STRIDE_DEFAULT_POSE=1 STRIDE_SIM_DT=0.0025 STRIDE_STRAIGHT_LANES=18 \
STRIDE_SURFACES=none STRIDE_CLEARANCE_WEIGHT=200 STRIDE_HEADING_TAU=20 STRIDE_SAVE_INTERVAL=25 STRIDE_IMPRATIO=100 \
STRIDE_SYMMETRY=0.1 STRIDE_FAST_BAND=0.5 STRIDE_LR=0.00008 STRIDE_NOMINAL_FRACTION=1.0 STRIDE_PROFILE=fast \
STRIDE_DECIMATION=8 STRIDE_PAYLOAD=rigid STRIDE_ENTROPY=0.0005"
# dynamics loss off (it28 a = b); chunk_it28.pbs is reused as-is
REAL="XT28_DYN_COEF=0 STRIDE_IMU_TAU=0.3:2 STRIDE_IMU_EXACT=0.3 STRIDE_GYRO_BIAS=0.02"
declare -A KNOBS=(
  [a]="$REAL"                         # IMU-filtered tilt + gyro bias
  [b]="$REAL STRIDE_TRAIN_DELAY=4"    # + 0-10 ms command delay on every actuator, wheels included
  [c]="$REAL STRIDE_TRAIN_DELAY=4 STRIDE_RESET_STD=1"   # b, exploration std back to 0.15 at every link; phased surfaces via EXTRA STRIDE_SURF_LEVEL
)
KNOBS[d]="${KNOBS[c]}"   # defect curriculum from PR #14 m400: each link's EXTRA widens IMU tau / gyro bias / delay (MODEL_CARD)
KNOBS[f]="${KNOBS[c]}"   # it29_f: b m1875 + grip/payload curriculum via EXTRA STRIDE_GRIP_MIN / STRIDE_NOMINAL_FRACTION
KNOBS[g]="${KNOBS[c]} STRIDE_CONTACT_WEIGHT=1000"   # f with a 4x self-contact penalty
KNOBS[h]="${KNOBS[c]}"   # it29_h: c m1799 (best PR #22 realistic, 63/63 safe) + mixed level 0.7 + payload via EXTRA
KNOBS[i]="${KNOBS[c]}"   # it29_i: control for h, c m1799 + mixed level 0.7, no payload
KNOBS[j]="${KNOBS[c]}"   # it29_j: h m2199 (lead) continued at h link-1 settings (mixed 0.7, 35% payload)
KNOBS[k]="${KNOBS[c]}"   # it29_k: h m2199 + wider command delay via EXTRA STRIDE_TRAIN_DELAY 5 -> 6 (hard preset: 10 ms + 5 ms obs)
KNOBS[l]="${KNOBS[c]}"   # it29_l: h link-1 recipe (mixed 0.7, 35% payload) from c m1775: does h reproduce?
KNOBS[m]="${KNOBS[c]}"   # it29_m: the same from c m1725
KNOBS[n]="${KNOBS[c]} STRIDE_OBS_DELAY=0.5"   # it29_n: h m2199 + 0-10 ms sub-step sensor delay (hard preset's 5 ms obs delay)
if [ "${1:-}" = long ]; then   # it29_e: the whole defect curriculum in one standard-queue job
  qsub -P "$PROJECT" -q standard -l walltime=07:00:00 -N xt-it29_e -o "$ITER/run/pbs_logs/it29_e_$(date +%H%M).out" \
    -v ITER="$ITER",RUN=it29_e,NUM_ENVS=${NUM_ENVS:-1024},ENVS="$RECIPE $REAL" "$ITER/scripts/hpc_iter/curriculum_it29.pbs"
  exit 0
fi
for v in "$@"; do
  run="it29_${v}"
  qsub -P "$PROJECT" -q debug ${DEPEND:+-W depend=afterany:$DEPEND} -l walltime=00:29:00 -N "xt-${run}" -o "$ITER/run/pbs_logs/${run}_$(date +%H%M)_after${DEPEND:-0}.out" \
    -v ITER="$ITER",RUN="$run",WARM_CKPT="${WARM_CKPT:-iterations/it27_sprint_cat/warm/model_400.pt}",TOTAL_ITER=${TOTAL_ITER:-2000},NUM_ENVS=${NUM_ENVS:-1024},ENVS="$RECIPE ${KNOBS[$v]} ${EXTRA:-}" \
    "$ITER/scripts/hpc_iter/chunk_it28.pbs"
done
