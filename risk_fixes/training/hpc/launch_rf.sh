#!/bin/bash
# riskfix: one training link per arm (STEPS iterations past its source) + a chained read-out on PR #27's package.
#   STEPS=500 bash iterations/riskfix/hpc/launch_rf.sh rf4_b6 rf4_b7
# Sprint arms (rf*_s*) continue a sprint checkpoint with PR #27's recipe (r6_a); baseline arms (rf*_b*) fine-tune PR #17's
# baseline actor (warm start from iterations/riskfix/warm/baseline_warm.pt, or continue a baseline checkpoint).
# Paths are the cluster's: this repo's risk_fixes/ at iterations/riskfix/, the task files at iterations/stride_control/.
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
declare -A KNOBS SRC   # per arm: its knobs, and its source checkpoint (<run>:<N>, or warm)

# round 1 (27 Nov): risks R1-R6 from PR #27's videos (see ../../RISK_REGISTER.md)
KNOBS[rf1_s1]="$SPRINT $RISK STRIDE_BRAKE_FRAC=0.25"                       # sprint: brake lanes + wheel-under-hip + hips
KNOBS[rf1_s2]="$SPRINT $RISK STRIDE_BRAKE_FRAC=0.25 STRIDE_AIR_DWELL=0.5"  # s1 + keep four wheels down
KNOBS[rf1_b1]="$BASE $RISK STRIDE_CARVE_FRAC=0.3 STRIDE_AIR_DWELL=0.5"     # baseline: carving turns + four wheels down + posture
KNOBS[rf1_b0]="$BASE"                                                       # baseline control: same training, no risk terms
SRC[rf1_s1]=r6_a:2998; SRC[rf1_s2]=r6_a:2998; SRC[rf1_b1]=warm; SRC[rf1_b0]=warm

# round 2 (27 Nov 02:10): round 1 showed the sprint's risk terms are ~3% of its reward (directional_progress ~41 vs
# ~1.5), so the gallop (R2/R3), knee overspeed (R7) and posture barely moved. Scale them up from rf1_s1 m3497
# (safest of round 1: hard 21/21 5.89). joint_speed_margin onset 0.6 of no-load ~ measured-curve corner + 10 %.
M="STRIDE_BRAKE_FRAC=0.25"
KNOBS[rf2_s3]="$SPRINT $M STRIDE_AIR_DWELL=5 STRIDE_WHEEL_HIP=100 STRIDE_W_joint_deviation_hip=-2 STRIDE_SPEED_MARGIN_FRAC=0.6 STRIDE_W_joint_speed_margin=-2 STRIDE_W_flat_orientation=-10 STRIDE_NAN_GUARD=1"
KNOBS[rf2_s4]="$SPRINT $M STRIDE_AIR_DWELL=2 STRIDE_WHEEL_HIP=50 STRIDE_W_joint_deviation_hip=-1 STRIDE_SPEED_MARGIN_FRAC=0.7 STRIDE_W_joint_speed_margin=-1 STRIDE_NAN_GUARD=1"
KNOBS[rf2_s5]="${KNOBS[rf2_s4]} STRIDE_PROGRESS=6.0"
SRC[rf2_s3]=rf1_s1:3497; SRC[rf2_s4]=rf1_s1:3497; SRC[rf2_s5]=rf1_s1:3497
# baseline arms from rf1_b1 m499 (curb tilt fixed vs b0, turns still on one or two wheels: wheels-down was -0.24 vs progress 3.7)
KNOBS[rf2_b2]="$BASE $RISK STRIDE_CARVE_FRAC=0.3 STRIDE_NAN_GUARD=1 STRIDE_STEPS=0.3 STRIDE_AIR_DWELL=4 STRIDE_WHEEL_HIP=50 STRIDE_W_joint_deviation_hip=-1 STRIDE_W_flat_orientation=-10"
KNOBS[rf2_b3]="$BASE $RISK STRIDE_CARVE_FRAC=0.3 STRIDE_NAN_GUARD=1 STRIDE_STEPS=0.3 STRIDE_AIR_DWELL=0.5 STRIDE_W_flat_orientation=-10"
SRC[rf2_b2]=rf1_b1:499; SRC[rf2_b3]=rf1_b1:499

# round 3 (27 Nov 02:55): s3 (strong risk terms) halved one-wheel time and cut hip/tilt/clip at +0.87 s/100 m,
# hard 21/21; still bounds at speed (R3), knee 2.06x corner (R7: speed margin -0.48 vs progress 43), brake gallop (R2).
S3="$SPRINT STRIDE_W_joint_deviation_hip=-2 STRIDE_WHEEL_HIP=100 STRIDE_W_flat_orientation=-10 STRIDE_SPEED_MARGIN_FRAC=0.6 STRIDE_NAN_GUARD=1"
KNOBS[rf3_s6]="$S3 STRIDE_BRAKE_FRAC=0.4 STRIDE_AIR_DWELL=10 STRIDE_W_joint_speed_margin=-6"   # push wheels-down, knee speed, braking
KNOBS[rf3_s7]="$S3 STRIDE_BRAKE_FRAC=0.25 STRIDE_AIR_DWELL=5 STRIDE_W_joint_speed_margin=-2"   # s3 continued (control)
SRC[rf3_s6]=rf2_s3:3996; SRC[rf3_s7]=rf2_s3:3996
# baseline arms from rf2_b3 m998 (turn roll 14.8 -> 9.6, curb tilt 23.6 -> 11.3 realistic) but every wheel-under-hip
# baseline self-collides on the 10 cm curb: front wheel strikes the same-side rear wheel (R11). b0 (no wheel-hip) did not.
B3="${KNOBS[rf2_b3]}"
KNOBS[rf3_b4]="$B3 STRIDE_CLEARANCE_MIN=0.30 STRIDE_CLEARANCE_WEIGHT=1000"                    # wider same-side wheel gap
KNOBS[rf3_b5]="$B3 STRIDE_CLEARANCE_MIN=0.30 STRIDE_CLEARANCE_WEIGHT=1000 STRIDE_WHEEL_HIP=0"  # b4 without wheel-under-hip
SRC[rf3_b4]=rf2_b3:998; SRC[rf3_b5]=rf2_b3:998

# round 4 (27 Nov 19:40): reward weights alone left R11 (front wheel strikes the same-side rear wheel on the
# 10 cm curb, real contact 57 N): b4's 0.30 m axle gap hurt realistic (19/21), b5 (no wheel-hip) is 21/21 realistic but
# still collides on hard. Add a graded gap penalty on the 32 same-side calf / wheel pairs, from 5 cm before contact.
KNOBS[rf4_b6]="${KNOBS[rf3_b5]} XTC_W_SS=-2"   # same-side gap penalty (shipped baseline)
KNOBS[rf4_b7]="${KNOBS[rf3_b5]} XTC_W_SS=-8"   # same, 4x
SRC[rf4_b6]=rf3_b5:1497; SRC[rf4_b7]=rf3_b5:1497

LOGS="$ITER/logs/him_rsl_rl/mjlab/stride_control"
for run in "$@"; do
  [ -n "${SRC[$run]:-}" ] || { echo "unknown arm $run"; exit 1; }
  src=${SRC[$run]}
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
  [ -e "$ef" ] || echo "${KNOBS[$run]}" > "$ef"
  J=$(qsub -P "$PROJECT" -q ${QUEUE:-standard} -l walltime=01:00:00 -N "rf-${run}" \
    -o "$ITER/run/pbs_logs/${run}_$(date +%H%M).out" \
    -v ITER="$ITER",RUN="$run",WARM_CKPT=$WARM,TOTAL_ITER=$n1,NUM_ENVS=${NUM_ENVS:-4096},CHUNK_SECONDS=${CHUNK_SECONDS:-3150},ENVFILE="$ef" \
    "$ITER/iterations/riskfix/hpc/chunk_rf.pbs")
  case $run in *_s*) spec="${run}_m$ne@${run}:$ne/-";; *) spec="${run}_m$ne@-/${run}:$ne";; esac
  E=$(qsub -P "$PROJECT" -q ${QUEUE:-standard} -W depend=afterany:$J -N "re-${run}" -o "$ITER/run/pbs_logs/eval_${run}.out" \
    -v ITER="$ITER",SPECS="$spec",SUITES="${SUITES:-real hard ideal risk}" "$ITER/iterations/riskfix/hpc/eval_rf.pbs")
  echo "$run=$J $E $spec"
done
