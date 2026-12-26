#!/bin/bash
# Part B retry (4 Dec): the first free stage fell over because the locked policy's untrained wheel outputs drove the freed wheels.
#   bash scripts/legs2_stage.sh <unlock|full|settle> <num_envs> <device> [iters]
#   unlock  from locked with wheel outputs zeroed: wheels free, commands to 5, mixed surfaces, no shoves / payload / maneuvers
#   full    from unlock: commands to 7.7, the full limits and environments
#   settle  from full: action std 0.25
set -euo pipefail
STAGE=$1 ENVS=$2 DEV=$3 ITERS=$4
export PYTHONPATH=$PWD STRIDE_DECIMATION=8 STRIDE_SIM_DT=0.0025 STRIDE_HEADING_TAU=20 STRIDE_YAW_RATE=1 STRIDE_SYMMETRY=0.1 STRIDE_ANCHOR=0 \
  STRIDE_BENCH_MOTOR=1 STRIDE_W_TRQ90=-1.0 STRIDE_CLEARANCE_WEIGHT=200 STRIDE_SAVE_INTERVAL=${STRIDE_SAVE_INTERVAL:-100} XTWC_MOTOR_MAX=0 XTWC_SELF_SCALE=1.5
latest() { ls -1v logs/him_rsl_rl/mjlab/stride_control/*_legs2_$1/model_[0-9]*.pt | tail -1; }
WARM=()
limits() {   # pc-b's part-B limits, plus pc-e's failed-environment mix and the 1.5x self-collision scaling
  export XTWC_TARGET=34 XTWC_MAX=35 XTWC_START=33 XTWC_W=-0.3 XTWC_SLIP_W=-1.5 \
    XTWC_SURFACES=failed2 XTWC_TERRAIN=failed XTWC_MANEUVER=1 \
    STRIDE_SPEED_CAP=7.7 STRIDE_PROFILE=fast STRIDE_PAYLOAD=rigid STRIDE_FORCE_SHOVE=150:300 STRIDE_FORCE_EVERY=3:6 \
    STRIDE_W_NOSE_DOWN=-3.0 STRIDE_W_NOSE_RATE=-0.5 GATE_HIPBAND_DEG=6 GATE_W_HIPBAND=-10.0 GATE_W_HFLOOR=-2.0 STRIDE_PROGRESS=3.0
}
case "$STAGE" in
  unlock) export XTWC_TARGET=34 XTWC_MAX=35 XTWC_START=33 XTWC_W=-0.3 XTWC_SLIP_W=-1.5 STRIDE_SPEED_CAP=5.0 STRIDE_PROFILE=control STRIDE_SURFACES=mixed             STRIDE_SCRATCH=1 STRIDE_LR=0.0003
          LOCKED=$(ls -1v logs/him_rsl_rl/mjlab/stride_control/*_legs_locked/model_[0-9]*.pt | tail -1)
          mkdir -p logs/warm; python scripts/legs_zero_wheels.py "$LOCKED" logs/warm/legs2_unlock.pt; WARM=(--warm_start logs/warm/legs2_unlock.pt) ;;
  full)   limits; export STRIDE_SCRATCH=1 STRIDE_LR=0.0003; WARM=(--warm_start "$(latest unlock)") ;;
  settle) limits; export STRIDE_LR=0.0001 STRIDE_LEG_STD=0.25 STRIDE_WHEEL_STD=0.25 STRIDE_ENTROPY=0.0005; WARM=(--warm_start "$(latest full)") ;;
  *) echo "unknown stage $STAGE"; exit 1 ;;
esac
echo "[legs] $STAGE envs=$ENVS iters=$ITERS ${WARM[*]:-from random weights}"
python -u scripts/stride_control/train.py --task xTerra-StrideControl-Dhav1w-v1 ${WARM[@]+"${WARM[@]}"} --num_envs "$ENVS" --max_iterations "$ITERS" \
  --run_name "legs2_$STAGE" --sim_dt 0.0025 --decimation 8 --headless --logger tensorboard --device "$DEV"
echo "[legs] DONE $STAGE -> $(latest $STAGE)"
