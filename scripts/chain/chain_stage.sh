#!/bin/bash
# One stage of the it21 chain (gallop chain: + XTG gallop/yaw terms, see GALLOP below) (legs_v5lim -> it9_e -> it10_sfw -> it11_b -> it16_c -> it17_a
# -> it18_f -> it21_b), re-run from a different stage-0 policy (here legs_v6w5 model_2999).
# Run from the repo root (in the repo venv).
#
#   bash scripts/chain/chain_stage.sh <stage> <prev_ckpt> <num_envs> <device> [iters]
#
# Recipes are copied from the original chain's records, per stage:
#   it9_e    iterations/it10_heading/warm/it9_e_model_1499/params/env.yaml (seed 73) and the
#            it9 README's "next run" knobs
#   it10_sfw iterations/it10_heading/README.md (pad_ckpt + knobs, model_500)
#   it11_b   iterations/it10_heading/README.md (seed_feat gI 6 + knobs, seed 1201, model_600)
#   it16_c   it16 variant c (below) (model_1500)
#   it17_a   scripts/chain/recipe it17 variant a (below) (model_2400)
#   it18_f   scripts/chain/recipe it18 variant f (below) (model_300)
#   it21_b   scripts/chain/recipe it21 variant b (below) (model_1600)
# The checkpoint each stage hands on is the one the original chain picked (by evaluation), so the
# stage trains pick+1 iterations; rsl_rl saves model_<pick> on the last one.
# Output: logs/chain/$TAG/<stage>.pt = the picked checkpoint, plus logs/chain/$TAG/<stage>.run (run dir).
set -euo pipefail
# Whole body in a function: bash parses it all before running, so replacing this file while a
# stage trains cannot make the running copy read a shifted script (it10_sfw hit that on 11 Nov).
main() {
STAGE=$1 PREV=$2 ENVS=$3 DEV=$4 ITERS_OVERRIDE=${5:-}
TAG=${CHAIN_TAG:-gallopchain}
mkdir -p logs/chain/$TAG
B="XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1"
SEED=""
case "$STAGE" in
  it9_e)
    MOD=it9_straight TASK=xTerra-Mjlab-Velocity-Straight-Dhav1w-Phase1 PICK=1499 SEED="--seed 73"
    KN="$B XT_W_HEADING=-1.5"
    WARM=$PREV ;;
  it10_sfw)
    MOD=it10_heading TASK=xTerra-Mjlab-Velocity-Heading-Dhav1w-Phase1 PICK=500
    KN="$B LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-1.5 XT_ENTROPY=0.003 XT_STD_MAX=1.0 XT10_FEAT=1 XT10_WHEEL_SCALE=10"
    WARM=logs/chain/$TAG/warm_sfw.pt
    ZW=""; [ "${ZERO_WHEELS:-1}" = 1 ] && ZW="--zero_wheel_out"   # gallop chain: 0 for an already free-wheel parent
    python iterations/it10_heading/pad_ckpt.py "$PREV" "$WARM" --leg_std 0.6 --wheel_std 0.3 \
      $ZW --actor_pad 12 --critic_pad 2 ;;
  it11_b)
    MOD=it10_heading TASK=xTerra-Mjlab-Velocity-Heading-Dhav1w-Phase1 PICK=600 SEED="--seed 1201"
    KN="$B LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT_ENTROPY=0.003 XT_STD_MAX=1.0 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT10_PROG_REL=1.15"
    WARM=logs/chain/$TAG/sfw_I6.pt
    python iterations/it10_heading/seed_feat.py "$PREV" "$WARM" --gI 6 ;;
  it16_c)
    MOD=it16_sprint TASK=xTerra-Mjlab-Velocity-Sprint-Dhav1w-Phase1 PICK=1500 WARM=$PREV
    KN="$B LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT10_PROG_REL=1.15 XT_ENTROPY=0.002 XT_STD_MAX=0.9 XT14_W_STANCE=-2 XT10_X_MAX=6.5 XT16_SPRINT=0.3 XT16_SPRINT_BAND=1.0 XT16_EPISODE_S=20 XT16_W_SPIN=-0.1 XT16_LR=1e-4 XT16_ANCHOR_CKPT=$PREV XT16_ANCHOR_W=1.0 XT15_ENABLED=0" ;;
  it17_a|it18_f|it21_b)
    C17="$B LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT_ENTROPY=0.002 XT_STD_MAX=0.9 XT14_W_STANCE=-2 XT16_SPRINT=0.9 XT16_EPISODE_S=20 XT16_W_SPIN=0 XT16_LR=1e-4 XT16_ANCHOR_CKPT=$PREV XT16_ANCHOR_W=1.0 XT16_ANCHOR_FLOOR=0.2 XT17_FAST_CMD=6.0 XT17_PROG_MARGIN=0.1 XT17_BOUNCE_SCALE=0.5 XT17_SPRINT_FLAT=0.9 XT17_FLAT_PROP=0.5"
    WARM=$PREV
    case "$STAGE" in
      it17_a) MOD=it17_fastcap TASK=xTerra-Mjlab-Velocity-FastCap-Dhav1w-Phase1 PICK=2400
              KN="$C17 LEGS_X_CEIL=7.0 XT10_X_MAX=7.0 XT16_ANCHOR_ITERS=1500 XT15_ENABLED=0" ;;
      it18_f) MOD=it17_fastcap TASK=xTerra-Mjlab-Velocity-FastCap-Dhav1w-Phase1 PICK=300
              KN="$C17 XT16_ANCHOR_ITERS=300 XT15_ENABLED=0 LEGS_X_CEIL=7.0 XT10_X_MAX=7.0 XT16_W_SPIN=-0.1 XT18_RIM_CAP=3.3 XT18_W_LAUNCH=0.5 XT18_LAUNCH_S=1.5" ;;
      it21_b) MOD=it20_cheetah TASK=xTerra-Mjlab-Velocity-Cheetah-Dhav1w-Phase1 PICK=1600
              KN="$C17 XT16_ANCHOR_ITERS=300 XT15_ENABLED=0 LEGS_X_CEIL=7.0 XT10_X_MAX=7.0 XT16_W_SPIN=-0.1 XT18_RIM_CAP=3.3 XT18_W_LAUNCH=0.5 XT18_LAUNCH_S=1.5 XT20_ROLL=0.01:0.01" ;;
    esac ;;
  *) echo "unknown stage $STAGE"; exit 1 ;;
esac
# Extreme conditions it21 failed on (iterations/hard_conditions.py) + 1.5 cm self-clearance
# (iterations/self_clearance.py) + heavy corner payloads, from it11_b on. HARD=0 gives the original chain.
# 11 Nov 14:00 (user): no stairs and no 2 m drop (the rough tiles' bumps already reach 10 cm); conditions
# start at it11_b (re-trained from it10_sfw), not it16_c.
HARD_KNOBS=${HARD_KNOBS:-"XTH_MOTOR_MIN=0.85 XTH_LOWGRIP=0.25 XTH_W_SIDECOLL=-5 XTH_W_SIDECLEAR=-1 XTH_HEAVY=0.2"}
HARD_KNOBS="$HARD_KNOBS ${CLEAR_KNOBS:-XTC_W=-1.0}"
case "$STAGE" in it11_b|it16_c|it17_a|it18_f|it21_b) [ "${HARD:-1}" = 1 ] && KN="$KN $HARD_KNOBS" ;; esac
# Gallop chain (18 Nov): gallop edits + v6w5 yaw fix in every stage; mirror loss ~off (a transverse gallop has a
# lead leg). 0.001, not 0: from it16 the anchor rides on the mirror loss as (w / coeff) * anchor. Last = wins.
[ "${GALLOP:-1}" = 1 ] && KN="$KN ${GALLOP_KNOBS:-XTG_GALLOP=1 XTG_YAW=1 XT_MIRROR_COEF=0.001}"
# 20 deg tilt check (user, 18 Nov) in the later, faster stages
case "$STAGE" in it16_c|it17_a|it18_f|it21_b) [ "${GALLOP:-1}" = 1 ] && KN="$KN ${TILT_KNOBS:-XTG_TILT=1}" ;; esac
# motor limits (user, 18 Nov): torque beyond 0.95 x DC curve, 0.1 rad hard-stop barrier, joint speed shoulder
[ "${MOTOR:-1}" = 1 ] && KN="$KN ${MOTOR_KNOBS:-XTM=1}"
# stronger calf limits from it16_c (user, 18 Nov): firm calf speed limit, saturation count, motor_excess -2
case "$STAGE" in it16_c|it17_a|it18_f|it21_b) [ "${MOTOR:-1}" = 1 ] && KN="$KN ${CALF_KNOBS:-XTM_CALF=1 XTM_W_TRQ=-2.0 XTM_W_CALFV=-2.0 XTM_W_SAT=-0.3}" ;; esac
# extra per-stage knobs, last = wins (18 Nov: XT_SPEED_X_START=5.0 carries the speed cap forward into it16_c)
if [ -n "${EXTRA_KNOBS:-}" ]; then E=${EXTRA_KNOBS//,/ }; KN="$KN ${E//+/ }"; fi   # "," or "+" separated
ITERS=${ITERS_OVERRIDE:-$((PICK + 1))}
[ -n "$ITERS_OVERRIDE" ] && PICK=$((ITERS - 1))
RUN="${TAG}_${STAGE}"
echo "[stage] $STAGE  module=$MOD task=$TASK warm=$WARM iters=$ITERS pick=model_$PICK envs=$ENVS"
echo "[stage] knobs: $KN"
# resume this stage's own run after an interruption instead of restarting it
START="--warm_start $WARM"
last=$(ls -1 logs/him_rsl_rl/mjlab/*/phase*/*_"$RUN"/model_*.pt 2>/dev/null | sed -E 's/.*model_([0-9]+)\.pt/\1 &/' | sort -n | tail -1 | cut -d' ' -f2 || true)
if [ -n "$last" ]; then
  n=$(basename "$last" .pt); n=${n#model_}
  if [ "$n" -ge "$PICK" ]; then echo "[stage] already at model_$n"; ITERS=0
  else START="--resume true --load_run $(basename "$(dirname "$last")") --checkpoint $(basename "$last")"; ITERS=$((PICK + 1 - n)); fi
fi
if [ "$ITERS" -gt 0 ]; then
  # XT_PY_ENTRY: iterations/stability/run.py iterations/train.py runs the same call with the stability hooks
  env $KN python -u ${XT_PY_ENTRY:-iterations/train.py} "$MOD" --task "$TASK" --num_envs "$ENVS" --device "$DEV" \
    --max_iterations "$ITERS" --experiment_name "mjlab/dhav1w/$MOD" --run_name "$RUN" $START $SEED \
    --logger tensorboard --headless
fi
OUT=$(ls -1d logs/him_rsl_rl/mjlab/*/phase*/*_"$RUN" | tail -1)
[ -f "$OUT/model_$PICK.pt" ] || { echo "[stage] $OUT/model_$PICK.pt missing"; exit 1; }
cp "$OUT/model_$PICK.pt" "logs/chain/$TAG/$STAGE.pt"; echo "$OUT" > "logs/chain/$TAG/$STAGE.run"
echo "[stage] DONE $STAGE -> logs/chain/$TAG/$STAGE.pt (from $OUT/model_$PICK.pt)"
}
main "$@"
exit $?
