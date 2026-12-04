#!/bin/bash
# Round 4.2 for Stride robust / sprint: continues the finished step-down nets (stage D) with more speed reward, all environment
# factors, a long main stage and a settle stage.   ANNEAL=<F|G> bash scripts/wheelcap_r42.sh <robust|sprint> <envs> <device> [iters]
set -euo pipefail
NET=$1 ENVS=$2 DEV=$3 ITERS=${4:-601}
AN=${ANNEAL:?}
case "$AN" in
  A) CT=43 CM=45 CS=41 SS=1.5 P1=0.5 ;;
  B) CT=38 CM=40 CS=36 SS=1.5 P1=0.5 ;;
  C) CT=33 CM=35 CS=31 SS=1.5 P1=1.0 ;;
  F) CT=33 CM=35 CS=31 SS=1.5 P1=1.0 ;;
  G) CT=33 CM=35 CS=31 SS=2.0 P1=1.0 ;;
  *) echo "unknown ANNEAL stage $AN"; exit 1 ;;
esac
declare -A PREVS=([F]=D [G]=F)
SM=''; [ "${SMOKE:-0}" = 1 ] && SM=_smoke
WC_ROUND=40
export PYTHONPATH=$PWD
case "$NET" in
  robust) WARM=warm/pr40_robust_model_599.pt
    export STRIDE_DECIMATION=8 STRIDE_HEADING_TAU=20 STRIDE_LR=0.0001 STRIDE_NOMINAL_FRACTION=0.65 STRIDE_PROGRESS=3.0 STRIDE_SIM_DT=0.0025 \
      STRIDE_SURFACES=mixed STRIDE_SYMMETRY=0.1 STRIDE_TRAIN_DELAY=8 STRIDE_YAW_RATE=1 STRIDE_ANCHOR=0.02 STRIDE_SAVE_INTERVAL=25 \
      STRIDE_BENCH_MOTOR=mix:0.5 STRIDE_SPEED_CAP=8.5 GATE_HIPBAND_DEG=20 GATE_HEADING_VMIN=6 GATE_W_HIPBAND=-1.0 GATE_W_HEADING_HI=-40 \
      GATE_W_HFLOOR=-2.0 STRIDE_PROFILE=fast GATE_VY_SCALE=1.0:7.0:0.1 ;;
  sprint) WARM=warm/sprint_model_1999.pt
    export STRIDE_CLEARANCE_WEIGHT=200 STRIDE_DECIMATION=8 STRIDE_DEFAULT_POSE=1 STRIDE_ENTROPY=0.0005 STRIDE_FAST_BAND=0.5 STRIDE_HEADING_TAU=20 \
      STRIDE_IMPRATIO=100 STRIDE_LEG_STD=0.15 STRIDE_LR=0.00008 STRIDE_NOMINAL_FRACTION=1.0 STRIDE_PAYLOAD=rigid STRIDE_PROGRESS=10.0 \
      STRIDE_SIM_DT=0.0025 STRIDE_STRAIGHT_LANES=18 STRIDE_SURFACES=none STRIDE_SYMMETRY=0.1 STRIDE_TRAIN_DELAY=0 STRIDE_WHEEL_STD=0.15 \
      STRIDE_YAW_RATE=1 STRIDE_ANCHOR=0.02 STRIDE_SAVE_INTERVAL=25 STRIDE_BENCH_MOTOR=mix:0.5 STRIDE_SPEED_CAP=9.5 STRIDE_FREE_CALF=1 \
      GATE_HIPBAND_DEG=20 GATE_W_HIPBAND=-1.0 GATE_W_HFLOOR=-2.0 STRIDE_PROFILE=fast GATE_VY_SCALE=1.0:7.0:0.1 ;;
  *) echo "unknown net $NET"; exit 1 ;;
esac
export XTWC_MOTOR_MAX=34 XTWC_TARGET=33 XTWC_MAX=34 XTWC_START=32 XTWC_W=-2.0
RUN=wc34m_$NET
if [ "${WC_ROUND:-1}" = 12 ]; then   # round 1.2: round-1 recipe on the corrected motor (no-load 45), limit 35, original parents
  RUN=wc34r12_$NET
  export XTWC_MOTOR_MAX=0 XTWC_TARGET=34 XTWC_MAX=35 XTWC_START=32 XTWC_W=-2.0
fi
if [ "${WC_ROUND:-1}" = 22 ]; then   # round 2.2: from round 1.2, harder penalty, failed-terrain surfaces
  RUN=wc34r22_$NET
  WARM=$(ls -1v logs/him_rsl_rl/mjlab/stride_control/*_wc34r12_$NET/model_[0-9]*.pt | tail -1)   # newest run dir, highest iteration
  [ -n "$WARM" ] || { echo "no round 1.2 checkpoint for $NET"; exit 1; }
  export XTWC_MOTOR_MAX=0 XTWC_TARGET=34 XTWC_MAX=35 XTWC_START=31 XTWC_W=-6.0 XTWC_W2=-20.0 XTWC_SURFACES=failed
fi
if [ "${WC_ROUND:-1}" = 32 ] || [ "${WC_ROUND:-1}" = 40 ] || [ "${WC_ROUND:-1}" = 41 ]; then   # round 3.2 (from 2.2) / round 4 (from 3): failed environments
  FROM=r22; [ "${WC_ROUND}" = 40 ] && FROM=r3
  [ "${WC_ROUND}" = 41 ] && FROM=r40 && export XTWC_SELF_SCALE=1.5   # round 4.1 from 4
  RUN=wc34r${WC_ROUND}_$NET
  export XTWC_MOTOR_MAX=0 XTWC_TARGET=33 XTWC_MAX=35 XTWC_START=31 XTWC_W=-6.0 XTWC_W2=-20.0 XTWC_SLIP_W=-1.5 XTWC_SURFACES=failed2 XTWC_TERRAIN=failed XTWC_MANEUVER=1
  export STRIDE_BENCH_MOTOR=1 STRIDE_W_TRQ90=-1.0 STRIDE_W_NOSE_DOWN=-3.0 STRIDE_W_NOSE_RATE=-0.5     # mirrored braking on every world, anti-dive
fi
if [ "${WC_ROUND:-1}" = 3 ]; then   # round 3: original motor model, clip 34, shoulder 31 -> 35, limit 35, failed-terrain surfaces, original parents
  RUN=wc34r3_$NET
  export XTWC_MOTOR_MAX=0 XTWC_TARGET=34 XTWC_MAX=35 XTWC_START=31 XTWC_W=-6.0 XTWC_W2=-20.0 XTWC_SURFACES=failed
fi
if [ "${WC_ROUND:-1}" = 2 ]; then   # round 2: continue from round 1, harder penalty, clip 30, failed-terrain surfaces
  WARM=warm/r1_$NET.pt; RUN=wc34r2m_$NET
  export XTWC_TARGET=30 XTWC_START=30 XTWC_W=-6.0 XTWC_W2=-20.0 XTWC_SURFACES=failed
fi
export XTWC_TARGET=$CT XTWC_MAX=$CM XTWC_START=$CS XTWC_SELF_SCALE=$SS
RUN=wc34r42_${NET}_$AN$SM
if [ "$AN" = F ]; then WARM=$(ls -1v logs/him_rsl_rl/mjlab/stride_control/*_wc34an_${NET}_D/model_[0-9]*.pt | tail -1)
else WARM=$(ls -1v logs/him_rsl_rl/mjlab/stride_control/*_wc34r42_${NET}_${PREVS[$AN]}$SM/model_[0-9]*.pt | tail -1); fi
# round 4.2: more progress reward, no anchor, action delay and payload for both nets, force shoves and velocity kicks
export STRIDE_PROGRESS=$(python -c "print(float('$STRIDE_PROGRESS')*1.6)") STRIDE_ANCHOR=0.0 STRIDE_TRAIN_DELAY=8 STRIDE_PAYLOAD=rigid
export STRIDE_FORCE_SHOVE=150:300 STRIDE_FORCE_EVERY=3:6 STRIDE_FORCE_START=0.5 STRIDE_FORCE_RAMP=300 STRIDE_PUSH_MAX=1.2 STRIDE_PUSH_RAMP=600
echo "[anneal] $NET stage $AN cap $CT/$CM"
[ "${SMOKE:-0}" = 1 ] && export STRIDE_SAVE_INTERVAL=2
echo "[stage] $NET warm=$WARM sha256 $(sha256sum "$WARM" | cut -c1-16) envs=$ENVS iters=$ITERS"
python -u scripts/stride_control/train.py --task xTerra-StrideControl-Dhav1w-v1 --warm_start "$WARM" \
  --num_envs "$ENVS" --max_iterations "$ITERS" --run_name "$RUN" --sim_dt 0.0025 --decimation 8 \
  --headless --logger tensorboard --device "$DEV"
echo "[stage] DONE $NET -> $(ls -1d logs/him_rsl_rl/mjlab/stride_control/*_$RUN | tail -1)"
