#!/bin/bash
# Round 4.2: cap step-down from the ORIGINAL uncapped gallop nets, stronger speed reward, all environment factors in the later
# stages, long stages and a settle stage.   ANNEAL=<A|B|C|D|E> bash scripts/chain/wheelcap_r42.sh <gallop|gallop_lo> <envs> <device> [iters]
set -euo pipefail
NET=$1 ENVS=$2 DEV=$3 ITERS=${4:-601}
AN=${ANNEAL:?}
case "$AN" in
  A) CT=43 CM=45 CS=41 SS=1.5 P1=0.5 ;;
  B) CT=38 CM=40 CS=36 SS=1.5 P1=0.5 ;;
  C) CT=33 CM=35 CS=31 SS=1.5 P1=1.0 ;;
  D) CT=33 CM=35 CS=31 SS=1.5 P1=1.0 ;;
  E) CT=33 CM=35 CS=31 SS=2.0 P1=1.0 ;;
  *) echo "unknown ANNEAL stage $AN"; exit 1 ;;
esac
declare -A PREVS=([B]=A [C]=B [D]=C [E]=D)
SM=''; [ "${SMOKE:-0}" = 1 ] && SM=_smoke
WC_ROUND=40
export CHAIN_TAG=wc34r42_${NET}_$AN$SM PYTHONPATH=$PWD DHAV_REPO=$PWD
case "$NET" in
  gallop)    PARENT=submission/final_weights.pt ;;
  gallop_lo) PARENT=gallop_chain/stages/19_gallop_band_recovery_exported_gallop_lo/model_600.pt ;;
  *) echo "unknown net $NET"; exit 1 ;;
esac
[ "${WC_ROUND:-1}" = 22 ] && PARENT=logs/chain/wc34mr12_gallop_$NET/it17_a.pt   # round 2.2 continues from round 1.2
[ "${WC_ROUND:-1}" = 2 ] && PARENT=warm/r1_$NET.pt      # round 2: continue from round 1 (wc34 fine-tune)
[ "${WC_ROUND:-1}" = 32 ] && PARENT=logs/chain/wc34mr22_gallop_$NET/it17_a.pt   # round 3.2 from 2.2
[ "${WC_ROUND:-1}" = 40 ] && PARENT=logs/chain/wc34mr3_gallop_$NET/it17_a.pt    # round 4 from 3
[ "${WC_ROUND:-1}" = 41 ] && PARENT=logs/chain/wc34mr40_gallop_$NET/it17_a.pt    # round 4.1 from 4
# stage A starts from the ORIGINAL uncapped net (the WC_ROUND lines above would point at round 3)
if [ "$AN" = A ]; then case "$NET" in gallop) PARENT=submission/final_weights.pt ;; gallop_lo) PARENT=gallop_chain/stages/19_gallop_band_recovery_exported_gallop_lo/model_600.pt ;; esac; fi
[ "$AN" != A ] && PARENT=logs/chain/wc34r42_${NET}_${PREVS[$AN]}$SM/it17_a.pt
echo "[anneal] $NET stage $AN cap $CT/$CM parent=$PARENT"
mkdir -p logs/warm
WARM=logs/warm/r42_${NET}_$AN$SM.pt
STD=0.4; [ "$AN" = E ] && STD=0.28
python - "$PARENT" "$WARM" "$STD" <<'PY'
import sys, torch
d = torch.load(sys.argv[1], map_location="cpu", weights_only=False)
d["actor_state_dict"]["distribution.std_param"].fill_(float(sys.argv[3]))   # exploration for this stage
for g in d["optimizer_state_dict"]["param_groups"]:
    g["lr"] = 1e-4
torch.save(d, sys.argv[2])
PY
# stage 18's settings (STAGE.md of stage 19, up to its recovery additions)
K="XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 LEGS_WHEEL_ARMATURE=0.01 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT14_W_STANCE=-2 XT16_SPRINT=0.9 XT16_EPISODE_S=20 XT16_W_SPIN=0 XT17_FAST_CMD=9.0 XT17_PROG_MARGIN=0.1 XT17_BOUNCE_SCALE=0.5 XT17_SPRINT_FLAT=0.9 XT17_FLAT_PROP=0.5 LEGS_X_CEIL=7.0 XTH_MOTOR_MIN=0.85 XTH_LOWGRIP=0.25 XTH_W_SIDECOLL=-5 XTH_W_SIDECLEAR=-1 XTH_HEAVY=0.2 XTC_W=-1.0 XTG_GALLOP=1 XTG_YAW=1 XT_MIRROR_COEF=0.001 XTG_TILT=1 XTM=1 XTM_CALF=1 XTM_W_TRQ=-2.0 XTM_W_CALFV=0 XTM_W_SAT=0 XTS=1 XTS_W_BAND=0 XTG_LAT=1 XT_W_HEADING=-4.0 XT10_X_MAX=8.5 XT_SPEED_X_START=8.5 XT_DT=0.0025 XT_PUSH_XY=1.6 XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0 XTY_VSCALE=1.0:7.0:0.1 XTY_STOCK_STRAIGHT=1 XT10_YAW_RATE=1.0 XTI_MAHONY_KP=0.5 XTI_GBIAS=0.01 XTW_track_lin_vel_x=3.0 GATE_W_HEADDRIFT=-3.0 XTP_W_KNEE=-2.0 XTP_KNEE_MIN=0.13 XTW_track_lin_vel_x_lin=1.0"
[ "$NET" = gallop_lo ] && K="$K XTR_FRAC=0.5 XTH_SHOVE=150:300 XTH_SHOVE_EVERY=1.5:3 XTH_SHOVE_RISE=0:0.08 XTG_TILT_DEG=12 XTG_W_TILT=-10.0 XTP_W_HFLOOR=-2.0 XTP_HMIN=0.30"
K="$K LEGS_BENCH_MOTOR=1"
# the constraint
K="$K XTWC_MOTOR_MAX=34 XTWC_TARGET=33 XTWC_MAX=34 XTWC_START=32 XTWC_W=-0.5 XT15_ENABLED=1 XT15_CONSTRAINTS=wheel_speed XT15_WHEEL_VLIM=34 XT15_P0=0.25 XT15_P1=1.0 XT15_RAMP=300"
# round 2 (3 Dec): harder penalty (shoulder from 30, over-limit term), clip 30, failed-terrain surfaces, constraint at full strength after 100 iterations
[ "${WC_ROUND:-1}" = 2 ] && K="$K XTWC_TARGET=30 XTWC_START=30 XTWC_W=-3 XTWC_W2=-10 XTWC_SURFACES=failed XT15_RAMP=100"
# round 3 (4 Dec, user: 45 rad/s stays the motor no-load speed, the load speed must not exceed 35): original motor model, clip 34,
# shoulder 31 -> 35, over-limit term above 35, constraint at 35, failed-terrain surfaces; from the ORIGINAL parents
[ "${WC_ROUND:-1}" = 3 ] && K="$K XTWC_MOTOR_MAX=0 XTWC_TARGET=34 XTWC_MAX=35 XTWC_START=31 XTWC_W=-3 XTWC_W2=-10 XTWC_SURFACES=failed XT15_WHEEL_VLIM=35 XT15_RAMP=100"
# round 1.2 (4 Dec): the round-1 recipe on the corrected motor (no-load 45 kept), limit 35 under load, original parents
[ "${WC_ROUND:-1}" = 12 ] && K="$K XTWC_MOTOR_MAX=0 XTWC_TARGET=34 XTWC_MAX=35 XTWC_START=32 XT15_WHEEL_VLIM=35 XTWC_W=-0.5"
# round 2.2: from round 1.2, harder penalty and failed-terrain surfaces
[ "${WC_ROUND:-1}" = 22 ] && K="$K XTWC_MOTOR_MAX=0 XTWC_TARGET=34 XTWC_MAX=35 XTWC_START=31 XTWC_W=-3 XTWC_W2=-10 XTWC_SURFACES=failed XT15_WHEEL_VLIM=35 XT15_RAMP=100"
# rounds 3.2 / 4: failed environments with the larger share, wheel-sweep penalty, clip 33, anti-dive
case "${WC_ROUND:-1}" in 32|40|41) K="$K XTWC_MOTOR_MAX=0 XTWC_TARGET=33 XTWC_MAX=35 XTWC_START=31 XTWC_W=-3 XTWC_W2=-10 XTWC_SLIP_W=-1.0 XTWC_SURFACES=failed2 XTWC_TERRAIN=failed XTWC_MANEUVER=1 XT15_WHEEL_VLIM=35 XT15_RAMP=100 XTP_W_PITCH=-2.0 XT17_SPRINT_FLAT=0.5 XT17_FLAT_PROP=0.35" ;; esac
[ "${WC_ROUND:-1}" = 41 ] && K="$K XTWC_SELF_SCALE=1.5 XTH_W_SIDECOLL=-7.5 XTH_W_SIDECLEAR=-1.5"   # round 4.1: self-collision and clearance penalties x1.5
# optimisation: looser than stages 18-19 so the gait can change
K="$K XT_STD_MAX=0.5 XT_ENTROPY=0.001 XT16_LR=1e-4 XT16_ANCHOR_CKPT=$WARM XT16_ANCHOR_W=0.5 XT16_ANCHOR_FLOOR=0.1 XT16_ANCHOR_ITERS=500"
K="$K XTWC_TARGET=$CT XTWC_MAX=$CM XTWC_START=$CS XT15_WHEEL_VLIM=$CM XT15_P1=$P1 XTWC_SELF_SCALE=$SS XTH_W_SIDECOLL=-7.5 XTH_W_SIDECLEAR=-1.5"
# round 4.2: speed tracking weighted up; the parent anchor only in stage A
K="$K XTW_track_lin_vel_x=5.0 XTW_track_lin_vel_x_lin=2.0"
[ "$AN" != A ] && K="$K XT16_ANCHOR_W=0 XT16_ANCHOR_FLOOR=0"
# stages C, D, E: every environment factor the trainer has (shoves, battery sag, stairs, ledges, IMU errors and lag)
case "$AN" in C|D|E) K="$K XTH_VSAG=0.9 XTH_STAIRS=0.1 XTH_STAIR_MAX=0.10 XTH_DROP=0.05 XTH_DROP_MIN=0.05 XTH_DROP_MAX=0.30 XTH_LOWGRIP=0.3 XTH_HEAVY=0.25 XTI_GGAIN=0.02 XTI_PBIAS=0.02 XTI_LAG_MAX=2" ;; esac
case "$AN" in C) K="$K XTH_SHOVE=100:200 XTH_SHOVE_EVERY=2:4 XTH_SHOVE_RISE=0:0.08" ;; D|E) K="$K XTH_SHOVE=150:300 XTH_SHOVE_EVERY=1.5:4 XTH_SHOVE_RISE=0:0.08" ;; esac
[ "$AN" = E ] && K="$K XT_STD_MAX=0.3 XT_ENTROPY=0.0005"
export EXTRA_KNOBS=${K// /+}
bash scripts/chain/chain_stage.sh it17_a "$WARM" "$ENVS" "$DEV" "$ITERS"
