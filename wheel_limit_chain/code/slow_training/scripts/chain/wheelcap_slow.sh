#!/bin/bash
# Stage 20 for the slow nets: stage 12 / 13's recipe (stage_rolling.sh lowstd_calm / lowstd_shove) with the wheel-speed limit.
#   bash scripts/chain/wheelcap_slow.sh <calm|shove> <num_envs> <device> [iters]
# The rolling band and forward cap are 3 m/s (the slow nets drive below 3.05 m/s): rolling at 34 rad/s on the 0.086 m wheel is 2.92 m/s.
set -euo pipefail
NET=$1 ENVS=$2 DEV=$3 ITERS=${4:-601}
export CHAIN_TAG=${CHAIN_TAG:-wc34m_slow_$NET} PYTHONPATH=$PWD
case "$NET" in calm) PARENT=warm/slow_calm_stage12_model_200.pt; SH="" ;; shove) PARENT=warm/slow_shove_stage13_model_200.pt; SH="XTH_SHOVE=100:300" ;; *) echo "unknown net $NET"; exit 1 ;; esac
[ "${WC_ROUND:-1}" = 22 ] && PARENT=logs/chain/wc34mr12_slow_$NET/spike_push.pt   # round 2.2 continues from round 1.2
mkdir -p logs/warm; WARM=logs/warm/wc34_slow_$NET.pt
python - "$PARENT" "$WARM" <<'PY'
import sys, torch
d = torch.load(sys.argv[1], map_location="cpu", weights_only=False)
d["actor_state_dict"]["distribution.std_param"].fill_(0.4)
for g in d["optimizer_state_dict"]["param_groups"]:
    g["lr"] = 1e-4
torch.save(d, sys.argv[2])
PY
export XTY_W=1.5 XTY_ENVS=0.3 XTY_STOCK_STRAIGHT=1 XTP_W_KNEE=-2.0 XTP_W_PITCH=-2.0 XTP_W_HFLOOR=-2.0 XTP_W_TUCK=-1.5 XTP_TUCK_DEG=5
K="LEGS_X_CEIL=3.0 XT10_X_MAX=3.0 XTY_W_ROLL=-2.0 XTY_W_ROLLTRK=-5.0 XTY_ROLL_VX=3.0 XTY_ROLL_VY_FREE=0.2 $SH"
K="$K XTWC_MOTOR_MAX=34 XTWC_TARGET=33 XTWC_MAX=34 XTWC_START=32 XTWC_W=-0.5 XT15_ENABLED=1 XT15_CONSTRAINTS=wheel_speed XT15_WHEEL_VLIM=34 XT15_P0=0.25 XT15_P1=1.0 XT15_RAMP=300"
[ "${WC_ROUND:-1}" = 12 ] && K="$K XTWC_MOTOR_MAX=0 XTWC_TARGET=34 XTWC_MAX=35 XTWC_START=32 XT15_WHEEL_VLIM=35 XTWC_W=-0.5"
[ "${WC_ROUND:-1}" = 22 ] && K="$K XTWC_MOTOR_MAX=0 XTWC_TARGET=34 XTWC_MAX=35 XTWC_START=31 XTWC_W=-3 XTWC_W2=-10 XTWC_SURFACES=failed XT15_WHEEL_VLIM=35 XT15_RAMP=100 XTWC_W=-3"
[ "${WC_ROUND:-1}" = 3 ] && K="$K XTWC_MOTOR_MAX=0 XTWC_TARGET=34 XTWC_MAX=35 XTWC_START=31 XTWC_W=-3 XTWC_W2=-10 XTWC_SURFACES=failed XT15_WHEEL_VLIM=35 XT15_RAMP=100 XTWC_W=-3"
K="$K XT_STD_MAX=0.5 XT_ENTROPY=0.001 XT16_LR=1e-4 XT16_ANCHOR_CKPT=$WARM XT16_ANCHOR_W=0.5 XT16_ANCHOR_FLOOR=0.1 XT16_ANCHOR_ITERS=500"
export CHAIN_EXTRA="$K"
HARD=1 CLEAR_KNOBS=XTC_W=-1.0 bash scripts/chain/chain_stage.sh spike_push "$WARM" "$ENVS" "$DEV" "$ITERS"
