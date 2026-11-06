#!/bin/bash
# Queue it18 inside this iteration folder (login node, no compute here).
# The PBS project name is read from ../.pbs_project (outside the iteration,
# untracked). Warm start and anchor: it17_a model_2400 at logs/warm/it17_a_model_2400.pt
# inside the iteration. Variants are the KNOBS entries below; COMMON is shared.
#
#   bash scripts/hpc_iter/launch_it17.sh smoke      # debug queue, variant a, 30 it
#   bash scripts/hpc_iter/launch_it17.sh long a b   # 3 h each, standard_ext
set -euo pipefail
ITER="$(cd "$(dirname "$0")/../.." && pwd)"
PROJECT="$(cat "$ITER/../.pbs_project")"
mkdir -p "$ITER/run/pbs_logs"
WARM=logs/warm/it17_a_model_2400.pt
[ -f "$ITER/$WARM" ] || { echo "warm start $WARM missing"; exit 1; }

# it16_c's knobs (no CaT, kickstart anchor, sprint lane) plus
# (iterations/it17_fastcap/README.md):
#  LEGS_X_CEIL / XT10_X_MAX 7.0   full-stick progress cap and command ceiling
#  XT16_W_SPIN 0                  pre-spin taxed the flying trot's airborne wheels
#  XT16_ANCHOR_FLOOR 0.2          it16_a/c collapsed once the anchor reached 0
#  XT17_*                         full stick (>= 6.0) = as fast as possible:
#                                 one-sided x tracking, bounce terms x0.5;
#                                 below it progress caps at cmd + 0.1 (it16_c
#                                 overshot every command by 13-28%); sprints
#                                 only on the flat column, now half the envs
COMMON="XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 \
LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 \
XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 \
XT_ENTROPY=0.002 XT_STD_MAX=0.9 XT14_W_STANCE=-2 \
LEGS_X_CEIL=8.0 XT10_X_MAX=8.0 \
XT16_SPRINT=0.9 XT16_EPISODE_S=20 XT16_W_SPIN=0 XT16_LR=1e-4 \
XT16_ANCHOR_CKPT=$WARM XT16_ANCHOR_W=1.0 XT16_ANCHOR_ITERS=300 XT16_ANCHOR_FLOOR=0.2 \
XT17_FAST_CMD=6.0 XT17_PROG_MARGIN=0.1 XT17_BOUNCE_SCALE=0.5 XT17_SPRINT_FLAT=0.9 XT17_FLAT_PROP=0.5"
declare -A KNOBS=(
  [a]="XT15_ENABLED=0"                                      # full recipe
  [b]="XT15_ENABLED=1 XT15_CALF_VLIM=10.66 XT15_P1=0.10"    # + CaT on the calf tail only (1.12 x 9.52)
  [c]="XT15_ENABLED=1 XT15_CALF_VLIM=10.0 XT15_P1=0.10"   # ceiling 8 + CaT calf at 1.05x
  [d]="XT15_ENABLED=0 LEGS_X_CEIL=7.0 XT10_X_MAX=7.0 XT16_W_SPIN=-0.1 XT18_RIM_CAP=3.3"   # ceiling 7 + capped wheel pre-spin
  [e]="XT15_ENABLED=1 XT15_CALF_VLIM=10.0 XT15_P1=0.10 LEGS_X_CEIL=7.0 XT10_X_MAX=7.0 XT16_W_SPIN=-0.1 XT18_RIM_CAP=3.3"   # d + CaT calf
  [f]="XT15_ENABLED=0 LEGS_X_CEIL=7.0 XT10_X_MAX=7.0 XT16_W_SPIN=-0.1 XT18_RIM_CAP=3.3 XT18_W_LAUNCH=0.5 XT18_LAUNCH_S=1.5"   # d + launch speed 0.5
  [g]="XT15_ENABLED=0 LEGS_X_CEIL=7.0 XT10_X_MAX=7.0 XT16_W_SPIN=-0.1 XT18_RIM_CAP=3.3 XT18_W_LAUNCH=1.0 XT18_LAUNCH_S=1.5"   # d + launch speed 1.0
)

mode=${1:-}; shift || true
case "$mode" in
  smoke) set -- a; q="-q debug -l walltime=00:25:00"; iters=30; budget=1000; every=250 ;;
  long)  q="-q standard_ext -l walltime=03:00:00"; iters=7000; budget=10200; every=250 ;;
  *) echo "usage: $0 smoke | long a b"; exit 1 ;;
esac
[ "$#" -gt 0 ] || { echo "name the variants"; exit 1; }
for v in "$@"; do
  [ -n "${KNOBS[$v]+x}" ] || { echo "unknown variant $v"; exit 1; }
  run=it17_${v}_${mode}_$(date +%m%d_%H%M)
  # shellcheck disable=SC2086
  qsub -P "$PROJECT" $q -N "xt-$run" -o "$ITER/run/pbs_logs/$run.out" \
    -v "ITER=$ITER,RUN=$run,WARM=$WARM,MAX_ITER=$iters,NUM_ENVS=4096,TRAIN_SECONDS=$budget,EVAL_EVERY=$every,ENVS=$COMMON ${KNOBS[$v]}" \
    "$ITER/scripts/hpc_iter/train_it17.pbs"
  echo "$run queued"
done
