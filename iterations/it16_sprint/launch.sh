#!/bin/bash
# Queue it16 on the cluster from the run directory (login node), after syncing the
# repo; the warm start is it15's copy of it11_b model_600.
#
#   bash repo/iterations/it16_sprint/launch.sh smoke      # debug queue, variant a, 30 it
#   bash repo/iterations/it16_sprint/launch.sh long a b c # 4 h each, standard_ext
set -euo pipefail
RUN_DIR=$(pwd)
[ -f "$RUN_DIR/repo/iterations/it16_sprint/train_sprint.pbs" ] || { echo "run from the run directory"; exit 1; }
mkdir -p "$RUN_DIR/pbs_logs"
WARM=logs/runs/it15_warm/b600.pt
[ -f "$RUN_DIR/repo/$WARM" ] || { echo "warm start $WARM missing"; exit 1; }

# it11_b's env exactly, plus (iterations/it16_sprint/README.md):
#  std cap 0.9 with no reset (it11_b600's hips sit at 0.89-0.91), entropy 0.002,
#  it14's stance term, forward ceiling 6.5, the sprint lane, 20 s episodes,
#  wheel pre-spin -0.1 (~0.46/s on the donor), initial LR 1e-4.
COMMON="XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 \
LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 \
XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT10_PROG_REL=1.15 \
XT_ENTROPY=0.002 XT_STD_MAX=0.9 XT14_W_STANCE=-2 XT10_X_MAX=6.5 \
XT16_SPRINT=0.3 XT16_SPRINT_BAND=1.0 XT16_EPISODE_S=20 XT16_W_SPIN=-0.1 XT16_LR=1e-4 \
XT16_ANCHOR_CKPT=$WARM"
declare -A KNOBS=(
  [a]="XT16_ANCHOR_W=1.0 XT15_ENABLED=1"   # full recipe
  [b]="XT16_ANCHOR_W=0 XT15_ENABLED=1"     # no anchor
  [c]="XT16_ANCHOR_W=1.0 XT15_ENABLED=0"   # no CaT: speed ceiling of the rest
)

mode=${1:-}; shift || true
case "$mode" in
  smoke) set -- a; q="-q debug -l walltime=00:25:00"; iters=30; budget=1000; every=250 ;;
  long)  q="-q standard_ext -l walltime=04:00:00"; iters=7000; budget=13800; every=250 ;;
  *) echo "usage: $0 smoke | long a b c"; exit 1 ;;
esac
[ "$#" -gt 0 ] || { echo "name the variants"; exit 1; }
for v in "$@"; do
  [ -n "${KNOBS[$v]+x}" ] || { echo "unknown variant $v"; exit 1; }
  run=it16_${v}_${mode}_$(date +%m%d_%H%M)
  # shellcheck disable=SC2086
  qsub $q -N "abh-$run" -o "$RUN_DIR/pbs_logs/$run.out" \
    -v "RUN=$run,WARM=$WARM,MAX_ITER=$iters,NUM_ENVS=4096,TRAIN_SECONDS=$budget,EVAL_EVERY=$every,ENVS=$COMMON ${KNOBS[$v]}" \
    "$RUN_DIR/repo/iterations/it16_sprint/train_sprint.pbs"
  echo "$run queued"
done
