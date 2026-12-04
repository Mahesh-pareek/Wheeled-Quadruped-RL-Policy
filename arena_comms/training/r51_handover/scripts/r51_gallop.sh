#!/bin/bash
# Round 5.1 (hand-over training) for gallop / gallop_lo: round 4.1's recipe unchanged, warm from the r41 net itself,
# plus the hand-over layer (iterations/handover.py, XTHO_* knobs).
#   bash scripts/r51.sh <gallop|gallop_lo> <envs> <device> [iters]     (run from the net's tree copy, in the container)
set -euo pipefail
NET=$1 ENVS=$2 DEV=$3 ITERS=${4:-601}
export CHAIN_TAG=${CHAIN_TAG:-r51_$NET} PYTHONPATH=$PWD DHAV_REPO=$PWD
PARENT=warm_r51/r41_$NET.pt          # = wheelcap34_v1 trees/gallop/logs/chain/wc34mr41_gallop_$NET/it17_a.pt
mkdir -p logs/warm
WARM=logs/warm/r51_$NET.pt
python - "$PARENT" "$WARM" <<'PY'
import sys, torch
d = torch.load(sys.argv[1], map_location="cpu", weights_only=False)
d["actor_state_dict"]["distribution.std_param"].fill_(0.3)   # r41 used 0.4 (from r40); 0.3: keep r41's gait, learn hand-overs
for g in d["optimizer_state_dict"]["param_groups"]:
    g["lr"] = 1e-4
torch.save(d, sys.argv[2])
PY
# round 4.1's knobs (scripts/chain/wheelcap_stage.sh with WC_ROUND=41), unchanged
K="XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 LEGS_WHEEL_ARMATURE=0.01 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT14_W_STANCE=-2 XT16_SPRINT=0.9 XT16_EPISODE_S=20 XT16_W_SPIN=0 XT17_FAST_CMD=9.0 XT17_PROG_MARGIN=0.1 XT17_BOUNCE_SCALE=0.5 XT17_SPRINT_FLAT=0.9 XT17_FLAT_PROP=0.5 LEGS_X_CEIL=7.0 XTH_MOTOR_MIN=0.85 XTH_LOWGRIP=0.25 XTH_W_SIDECOLL=-5 XTH_W_SIDECLEAR=-1 XTH_HEAVY=0.2 XTC_W=-1.0 XTG_GALLOP=1 XTG_YAW=1 XT_MIRROR_COEF=0.001 XTG_TILT=1 XTM=1 XTM_CALF=1 XTM_W_TRQ=-2.0 XTM_W_CALFV=0 XTM_W_SAT=0 XTS=1 XTS_W_BAND=0 XTG_LAT=1 XT_W_HEADING=-4.0 XT10_X_MAX=8.5 XT_SPEED_X_START=8.5 XT_DT=0.0025 XT_PUSH_XY=1.6 XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0 XTY_VSCALE=1.0:7.0:0.1 XTY_STOCK_STRAIGHT=1 XT10_YAW_RATE=1.0 XTI_MAHONY_KP=0.5 XTI_GBIAS=0.01 XTW_track_lin_vel_x=3.0 GATE_W_HEADDRIFT=-3.0 XTP_W_KNEE=-2.0 XTP_KNEE_MIN=0.13 XTW_track_lin_vel_x_lin=1.0"
[ "$NET" = gallop_lo ] && K="$K XTR_FRAC=0.5 XTH_SHOVE=150:300 XTH_SHOVE_EVERY=1.5:3 XTH_SHOVE_RISE=0:0.08 XTG_TILT_DEG=12 XTG_W_TILT=-10.0 XTP_W_HFLOOR=-2.0 XTP_HMIN=0.30"
K="$K LEGS_BENCH_MOTOR=1"
K="$K XTWC_MOTOR_MAX=34 XTWC_TARGET=33 XTWC_MAX=34 XTWC_START=32 XTWC_W=-0.5 XT15_ENABLED=1 XT15_CONSTRAINTS=wheel_speed XT15_WHEEL_VLIM=34 XT15_P0=0.25 XT15_P1=1.0 XT15_RAMP=300"
K="$K XTWC_MOTOR_MAX=0 XTWC_TARGET=33 XTWC_MAX=35 XTWC_START=31 XTWC_W=-3 XTWC_W2=-10 XTWC_SLIP_W=-1.0 XTWC_SURFACES=failed2 XTWC_TERRAIN=failed XTWC_MANEUVER=1 XT15_WHEEL_VLIM=35 XT15_RAMP=100 XTP_W_PITCH=-2.0 XT17_SPRINT_FLAT=0.5 XT17_FLAT_PROP=0.35"
K="$K XTWC_SELF_SCALE=1.5 XTH_W_SIDECOLL=-7.5 XTH_W_SIDECLEAR=-1.5"
K="$K XT_STD_MAX=0.5 XT_ENTROPY=0.001 XT16_LR=1e-4 XT16_ANCHOR_CKPT=$WARM XT16_ANCHOR_W=0.5 XT16_ANCHOR_FLOOR=0.1 XT16_ANCHOR_ITERS=500"
# round 5.1: the hand-over layer (frozen r41 neighbours drive first, then hand over; see iterations/handover.py)
K="$K XTHO_NET=$NET XTHO_NETS=$PWD/handover_nets XTHO_P=0.4 XTHO_LEAD=1.0:3.5 XTHO_FADE=0.1:0.6 XTHO_INSTANT=0.15 XTHO_STEP=0.5"
export EXTRA_KNOBS=${K// /+}
bash scripts/chain/chain_stage.sh it17_a "$WARM" "$ENVS" "$DEV" "$ITERS"
