#!/bin/bash
set -euo pipefail
# Local runtime entry point only; scheduler submission is deliberately separate.
export MOTION_ARM="${1:?control or corridor}"
PHASE="${2:-smoke}"
: "${MOTION_PARENT_CHECKPOINT:?Set the reviewed checkpoint path}"
: "${MOTION_PARENT_SHA256:?Set its SHA256}"
: "${MOTION_PARENT_LABEL:?Set the reviewed parent label}"
: "${MOTION_MOTOR_OBJECTIVE:?Choose severity or frequency after the v54 review}"
export STRIDE_PROFILE=fast STRIDE_SPEED_CAP=8.5 STRIDE_FAST_BAND=3 STRIDE_STRAIGHT_LANES=14
export STRIDE_PROGRESS=6 STRIDE_DEFAULT_POSE=1 STRIDE_SIM_DT=.0025 STRIDE_DECIMATION=8 STRIDE_IMPRATIO=100
export STRIDE_HW_LAW=0 STRIDE_LAW_CRITIC=0 STRIDE_PRIV_CRITIC=0 STRIDE_SAT_PEN=0 STRIDE_MEASURED_ARM=posture
export STRIDE_CLEARANCE_WEIGHT=200 STRIDE_HEADING_TAU=20 STRIDE_YAW_RATE=1
export STRIDE_LEG_STD=.10 STRIDE_WHEEL_STD=.10 STRIDE_RESET_STD=1 STRIDE_ENTROPY=.0005
export STRIDE_LR=.00003 STRIDE_ANCHOR=.02 STRIDE_SYMMETRY=.1 STRIDE_SAVE_INTERVAL=100
export STRIDE_IMU_TAU=0.3:2 STRIDE_IMU_EXACT=.3 STRIDE_GYRO_BIAS=.02 STRIDE_TRAIN_DELAY=4 STRIDE_OBS_DELAY=.5
export STRIDE_SURFACES=mixed STRIDE_SURF_LEVEL=.7 STRIDE_NOMINAL_FRACTION=.65 STRIDE_PAYLOAD=rigid
export STRIDE_W_action_rate=-.04 STRIDE_W_smoothness=-.02 XTC_W_ST=-.5
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export MPLCONFIGDIR=/workspace/xterra/runtime/matplotlib
export TORCHINDUCTOR_CACHE_DIR=/workspace/xterra/runtime/torchinductor WARP_CACHE_PATH=/workspace/xterra/runtime/warp
export ACTUATOR_ARM=static ALIGNED_ARM=aligned DELIVERY_ARM=cost
export FREQUENCY_AGGREGATION=any_leg FREQUENCY_TOL_NM=.001
if [[ "$MOTION_MOTOR_OBJECTIVE" == frequency ]]; then
  export FREQUENCY_ARM=frequency
elif [[ "$MOTION_MOTOR_OBJECTIVE" == severity ]]; then
  export FREQUENCY_ARM=control
else
  exit 2
fi
if [[ "$PHASE" == smoke ]]; then
  export ACTUATOR_VERIFY=1 MOTION_VERIFY=1 FREQUENCY_CALIBRATION_UPDATES=2
  ENVS=128
  STEPS=60  # 28.8 s covers the new26s stop/settle episode.
  STOP_TRAINING=0 python -m unittest backtester.test_config_parity backtester.test_motion_math backtester.test_motion_commands backtester.test_motion_events backtester.test_motion_framework backtester.test_delivery backtester.test_alignment backtester.test_governor
  python -m unittest backtester.test_stop_curriculum
elif [[ "$PHASE" == pilot ]]; then
  export ACTUATOR_VERIFY=0 MOTION_VERIFY=0 FREQUENCY_CALIBRATION_UPDATES=20
  ENVS=2048
  if [[ "$MOTION_MOTOR_OBJECTIVE" == frequency ]]; then
    STEPS=320  # 20 critic-calibration + 300 actor updates.
  else
    STEPS=300  # Ordinary severity PPO has no actor-frozen calibration.
  fi
else
  exit 2
fi
python scripts/motion/train.py --task xTerra-MotionControl-Dhav1w-v1 \
 --warm_start "$MOTION_PARENT_CHECKPOINT" --num_envs "$ENVS" --seed 57155 \
 --max_iterations "$STEPS" --run_name "motion_${MOTION_ARM}_${PHASE}" \
 --sim_dt .0025 --decimation 8 --device cuda:0 --headless --logger tensorboard
