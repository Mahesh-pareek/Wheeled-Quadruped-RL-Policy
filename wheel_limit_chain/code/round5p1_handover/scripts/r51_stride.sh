#!/bin/bash
# Round 5.1 (hand-over training) for Stride robust / sprint: round 4.1's recipe unchanged, warm from the r41 net itself,
# plus the hand-over layer (iterations/handover.py, XTHO_* knobs).
#   bash scripts/r51.sh <robust|sprint> <envs> <device> [iters]     (run from the net's tree copy, in the container)
set -euo pipefail
NET=$1 ENVS=$2 DEV=$3 ITERS=${4:-601}
export PYTHONPATH=$PWD
case "$NET" in
  robust)
    export STRIDE_DECIMATION=8 STRIDE_HEADING_TAU=20 STRIDE_LR=0.0001 STRIDE_NOMINAL_FRACTION=0.65 STRIDE_PROGRESS=3.0 STRIDE_SIM_DT=0.0025 \
      STRIDE_SURFACES=mixed STRIDE_SYMMETRY=0.1 STRIDE_TRAIN_DELAY=8 STRIDE_YAW_RATE=1 STRIDE_ANCHOR=0.02 STRIDE_SAVE_INTERVAL=25 \
      STRIDE_BENCH_MOTOR=mix:0.5 STRIDE_SPEED_CAP=8.5 GATE_HIPBAND_DEG=20 GATE_HEADING_VMIN=6 GATE_W_HIPBAND=-1.0 GATE_W_HEADING_HI=-40 \
      GATE_W_HFLOOR=-2.0 STRIDE_PROFILE=fast GATE_VY_SCALE=1.0:7.0:0.1 ;;
  sprint)
    export STRIDE_CLEARANCE_WEIGHT=200 STRIDE_DECIMATION=8 STRIDE_DEFAULT_POSE=1 STRIDE_ENTROPY=0.0005 STRIDE_FAST_BAND=0.5 STRIDE_HEADING_TAU=20 \
      STRIDE_IMPRATIO=100 STRIDE_LEG_STD=0.15 STRIDE_LR=0.00008 STRIDE_NOMINAL_FRACTION=1.0 STRIDE_PAYLOAD=rigid STRIDE_PROGRESS=10.0 \
      STRIDE_SIM_DT=0.0025 STRIDE_STRAIGHT_LANES=18 STRIDE_SURFACES=none STRIDE_SYMMETRY=0.1 STRIDE_TRAIN_DELAY=0 STRIDE_WHEEL_STD=0.15 \
      STRIDE_YAW_RATE=1 STRIDE_ANCHOR=0.02 STRIDE_SAVE_INTERVAL=25 STRIDE_BENCH_MOTOR=mix:0.5 STRIDE_SPEED_CAP=9.5 STRIDE_FREE_CALF=1 \
      GATE_HIPBAND_DEG=20 GATE_W_HIPBAND=-1.0 GATE_W_HFLOOR=-2.0 STRIDE_PROFILE=fast GATE_VY_SCALE=1.0:7.0:0.1 ;;
  *) echo "unknown net $NET"; exit 1 ;;
esac
WARM=warm_r51/r41_$NET.pt            # = wheelcap34_v1 trees/stride r41 run (robust model_600, sprint model_800)
RUN=${RUN:-r51_$NET}
# round 4.1's settings (scripts/wheelcap_stage.sh with WC_ROUND=41), unchanged
export XTWC_SELF_SCALE=1.5
export XTWC_MOTOR_MAX=0 XTWC_TARGET=33 XTWC_MAX=35 XTWC_START=31 XTWC_W=-6.0 XTWC_W2=-20.0 XTWC_SLIP_W=-1.5 XTWC_SURFACES=failed2 XTWC_TERRAIN=failed XTWC_MANEUVER=1
export STRIDE_BENCH_MOTOR=1 STRIDE_W_TRQ90=-1.0 STRIDE_W_NOSE_DOWN=-3.0 STRIDE_W_NOSE_RATE=-0.5
[ "${SMOKE:-0}" = 1 ] && export STRIDE_SAVE_INTERVAL=2
echo "[stage] $NET warm=$WARM sha256 $(sha256sum "$WARM" | cut -c1-16) envs=$ENVS iters=$ITERS run=$RUN"
# round 5.1: the hand-over layer (exported last, so no helper python above loads it)
export XTHO_NET=$NET XTHO_NETS=$PWD/handover_nets XTHO_P=0.4 XTHO_LEAD=1.0:3.5 XTHO_FADE=0.1:0.6 XTHO_INSTANT=0.15 XTHO_STEP=0.5
python -u scripts/stride_control/train.py --task xTerra-StrideControl-Dhav1w-v1 --warm_start "$WARM" \
  --num_envs "$ENVS" --max_iterations "$ITERS" --run_name "$RUN" --sim_dt 0.0025 --decimation 8 \
  --headless --logger tensorboard --device "$DEV"
echo "[stage] DONE $NET -> $(ls -1d logs/him_rsl_rl/mjlab/stride_control/*_$RUN | tail -1)"
