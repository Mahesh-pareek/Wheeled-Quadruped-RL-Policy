#!/bin/bash
# One stage of the slow net's training chain:
#   legs_only v6w5 (model_2999) -> it10_sfw -> it11_b -> it16_c -> it17_a -> it18_f -> it21_b
#   -> spike_a (spike600) -> spike_push (spikepush600, the slow net in submission/final.pt)
# Run from the repo root in the mjlab venv. Each stage warm-starts from the previous stage's pick.
#
#   bash scripts/chain/chain_stage.sh <stage> <prev_ckpt> <num_envs> <device> [iters]
#
# Recipe sources, per stage:
#   it10_sfw iterations/it10_heading/README.md (pad_ckpt + knobs, model_500)
#   it11_b   iterations/it10_heading/README.md (seed_feat gI 6 + knobs, seed 1201, model_600)
#   it16_c   it16_sprint variant c (model_1500)
#   it17_a   it17_fastcap variant a (model_2400)
#   it18_f   it17_fastcap variant f (model_300)
#   it21_b   it20_cheetah variant b (model_1600)
#   spike_a  it21_b's recipe + XTC_SPIKE=1 (model_600)
#   spike_push spike_a's recipe + XT_PUSH_XY=1.6 (model_600)
# The exact code each finished stage ran with is in router_v2/training/<model>/ (this copy is the cleaned-up
# reference; stages tried and not used by the final policy are listed in router_v2/README.md).
# The checkpoint each stage hands on is the one picked by evaluation, so the stage trains pick+1
# iterations; rsl_rl saves model_<pick> on the last one. Passing [iters] trains that many and moves the
# pick to the last checkpoint (iters-1).
# Output: logs/chain/$TAG/<stage>.pt = the picked checkpoint, plus logs/chain/$TAG/<stage>.run (run dir).
set -euo pipefail
# Whole body in a function: bash parses it all before running, so replacing this file while a
# stage trains cannot make the running copy read a shifted script.
main() {
STAGE=$1 PREV=$2 ENVS=$3 DEV=$4 ITERS_OVERRIDE=${5:-}
TAG=${CHAIN_TAG:-v6w5chain}
mkdir -p logs/chain/$TAG
B="XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1"
SEED=""
case "$STAGE" in
  it10_sfw)
    MOD=it10_heading TASK=xTerra-Mjlab-Velocity-Heading-Dhav1w-Phase1 PICK=500
    KN="$B LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-1.5 XT_ENTROPY=0.003 XT_STD_MAX=1.0 XT10_FEAT=1 XT10_WHEEL_SCALE=10"
    WARM=logs/chain/$TAG/warm_sfw.pt
    python iterations/it10_heading/pad_ckpt.py "$PREV" "$WARM" --leg_std 0.6 --wheel_std 0.3 \
      --zero_wheel_out --actor_pad 12 --critic_pad 2 ;;
  it11_b)
    MOD=it10_heading TASK=xTerra-Mjlab-Velocity-Heading-Dhav1w-Phase1 PICK=600 SEED="--seed 1201"
    KN="$B LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT_ENTROPY=0.003 XT_STD_MAX=1.0 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT10_PROG_REL=1.15"
    WARM=logs/chain/$TAG/sfw_I6.pt
    python iterations/it10_heading/seed_feat.py "$PREV" "$WARM" --gI 6 ;;
  it16_c)
    MOD=it16_sprint TASK=xTerra-Mjlab-Velocity-Sprint-Dhav1w-Phase1 PICK=1500 WARM=$PREV
    KN="$B LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT10_PROG_REL=1.15 XT_ENTROPY=0.002 XT_STD_MAX=0.9 XT14_W_STANCE=-2 XT10_X_MAX=6.5 XT16_SPRINT=0.3 XT16_SPRINT_BAND=1.0 XT16_EPISODE_S=20 XT16_W_SPIN=-0.1 XT16_LR=1e-4 XT16_ANCHOR_CKPT=$PREV XT16_ANCHOR_W=1.0 XT15_ENABLED=0" ;;
  it17_a|it18_f|it21_b|spike_a|spike_push)
    C17="$B LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT_ENTROPY=0.002 XT_STD_MAX=0.9 XT14_W_STANCE=-2 XT16_SPRINT=0.9 XT16_EPISODE_S=20 XT16_W_SPIN=0 XT16_LR=1e-4 XT16_ANCHOR_CKPT=$PREV XT16_ANCHOR_W=1.0 XT16_ANCHOR_FLOOR=0.2 XT17_FAST_CMD=6.0 XT17_PROG_MARGIN=0.1 XT17_BOUNCE_SCALE=0.5 XT17_SPRINT_FLAT=0.9 XT17_FLAT_PROP=0.5"
    WARM=$PREV
    case "$STAGE" in
      it17_a) MOD=it17_fastcap TASK=xTerra-Mjlab-Velocity-FastCap-Dhav1w-Phase1 PICK=2400
              KN="$C17 LEGS_X_CEIL=7.0 XT10_X_MAX=7.0 XT16_ANCHOR_ITERS=1500 XT15_ENABLED=0" ;;
      it18_f) MOD=it17_fastcap TASK=xTerra-Mjlab-Velocity-FastCap-Dhav1w-Phase1 PICK=300
              KN="$C17 XT16_ANCHOR_ITERS=300 XT15_ENABLED=0 LEGS_X_CEIL=7.0 XT10_X_MAX=7.0 XT16_W_SPIN=-0.1 XT18_RIM_CAP=3.3 XT18_W_LAUNCH=0.5 XT18_LAUNCH_S=1.5" ;;
      it21_b) MOD=it20_cheetah TASK=xTerra-Mjlab-Velocity-Cheetah-Dhav1w-Phase1 PICK=1600
              KN="$C17 XT16_ANCHOR_ITERS=300 XT15_ENABLED=0 LEGS_X_CEIL=7.0 XT10_X_MAX=7.0 XT16_W_SPIN=-0.1 XT18_RIM_CAP=3.3 XT18_W_LAUNCH=0.5 XT18_LAUNCH_S=1.5 XT20_ROLL=0.01:0.01" ;;
      # spike600: it21_b's recipe + one knob, XTC_SPIKE=1 (1.5 cm clearance penalty also on the trunk-front-spike x
      # front-thigh pairs); 600 iterations from it21_b model_1600.
      spike_a) MOD=it20_cheetah TASK=xTerra-Mjlab-Velocity-Cheetah-Dhav1w-Phase1 PICK=600
              KN="$C17 XT16_ANCHOR_ITERS=300 XT15_ENABLED=0 LEGS_X_CEIL=7.0 XT10_X_MAX=7.0 XT16_W_SPIN=-0.1 XT18_RIM_CAP=3.3 XT18_W_LAUNCH=0.5 XT18_LAUNCH_S=1.5 XT20_ROLL=0.01:0.01 XTC_SPIKE=1" ;;
      # spikepush600: spike600 (PREV = its model_600) + stronger pushes only, XT_PUSH_XY 1.1 -> 1.6 m/s (the arena's
      # 300 N x 0.15 s shove on ~33 kg is ~1.4 m/s). A single call trains 601 iterations and hands on model_600. That
      # is close to, not identical with, the original run (0-400, then resumed to 800, model_600 picked by the arena);
      # router_v2/training/spikepush600/README.md gives the exact two-call sequence.
      spike_push) MOD=it20_cheetah TASK=xTerra-Mjlab-Velocity-Cheetah-Dhav1w-Phase1 PICK=600
              KN="$C17 XT16_ANCHOR_ITERS=300 XT15_ENABLED=0 LEGS_X_CEIL=7.0 XT10_X_MAX=7.0 XT16_W_SPIN=-0.1 XT18_RIM_CAP=3.3 XT18_W_LAUNCH=0.5 XT18_LAUNCH_S=1.5 XT20_ROLL=0.01:0.01 XTC_SPIKE=1 XT_PUSH_XY=1.6" ;;
    esac ;;
  *) echo "unknown stage $STAGE"; exit 1 ;;
esac
# Extreme conditions it21 failed on (iterations/hard_conditions.py) + 1.5 cm self-clearance
# (iterations/self_clearance.py) + heavy corner payloads, from it11_b on. HARD=0 gives the original chain.
# No stairs and no 2 m drop (the rough tiles' bumps already reach 10 cm); the conditions start at it11_b.
HARD_KNOBS=${HARD_KNOBS:-"XTH_MOTOR_MIN=0.85 XTH_LOWGRIP=0.25 XTH_W_SIDECOLL=-5 XTH_W_SIDECLEAR=-1 XTH_HEAVY=0.2"}
HARD_KNOBS="$HARD_KNOBS ${CLEAR_KNOBS:-XTC_W=-1.0}"
case "$STAGE" in it11_b|it16_c|it17_a|it18_f|it21_b|spike_a|spike_push) [ "${HARD:-1}" = 1 ] && KN="$KN $HARD_KNOBS" ;; esac
ITERS=${ITERS_OVERRIDE:-$((PICK + 1))}
[ -n "$ITERS_OVERRIDE" ] && PICK=$((ITERS - 1))
RUN="${TAG}_${STAGE}"
echo "[stage] $STAGE  module=$MOD task=$TASK warm=$WARM iters=$ITERS pick=model_$PICK envs=$ENVS"
echo "[stage] knobs: $KN"
# resume this stage's own run after a crash or time limit instead of restarting it
START="--warm_start $WARM"
last=$(ls -1 logs/him_rsl_rl/mjlab/*/phase*/*_"$RUN"/model_*.pt 2>/dev/null | sed -E 's/.*model_([0-9]+)\.pt/\1 &/' | sort -n | tail -1 | cut -d' ' -f2 || true)
if [ -n "$last" ]; then
  n=$(basename "$last" .pt); n=${n#model_}
  if [ "$n" -ge "$PICK" ]; then echo "[stage] already at model_$n"; ITERS=0
  else START="--resume true --load_run $(basename "$(dirname "$last")") --checkpoint $(basename "$last")"; ITERS=$((PICK + 1 - n)); fi
fi
if [ "$ITERS" -gt 0 ]; then
  env $KN python -u iterations/train.py "$MOD" --task "$TASK" --num_envs "$ENVS" --device "$DEV" \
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
