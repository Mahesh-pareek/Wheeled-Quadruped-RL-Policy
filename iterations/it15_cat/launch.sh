#!/bin/bash
# Queue an it15 run on the cluster from the run directory (login node), after
# syncing the repo and copying it11_b model_600 to
# repo/logs/runs/it15_warm/b600.pt.
#
#   bash repo/iterations/it15_cat/launch.sh smoke   # debug queue, 30 it
#   bash repo/iterations/it15_cat/launch.sh long    # 4 h, standard_ext
set -euo pipefail
RUN_DIR=$(pwd)
[ -f "$RUN_DIR/repo/iterations/it15_cat/train_cat.pbs" ] || { echo "run from the run directory"; exit 1; }
mkdir -p "$RUN_DIR/pbs_logs"
WARM=logs/runs/it15_warm/b600.pt
[ -f "$RUN_DIR/repo/$WARM" ] || { echo "warm start $WARM missing"; exit 1; }

# it11_b's env exactly (iterations/it10_heading/README.md), then:
#  * std cap 0.8 and entropy 0.002, with NO std reset: it11_b600 sits at
#    0.67-0.91 and is the fastest checkpoint; it14's control run (std reset to
#    0.5/0.3, cap 0.6) lost 1.2 s from the setup alone, and std above ~0.8 is
#    where it11_b slowed down later.
#  * it14's zero-command stance term (fixed the crouch in every it14 run);
#    it11_b's command mix, not it14's.
#  * no wheel terms: the organizers accept wheel saturation (Q35) and the
#    backtester's 2x wheel-loss bracket cost 0.04 s.
#  * CaT on the calf (cat.py defaults: speed above 1.05 x no-load, any travel
#    past the extension stop; p 0.05 -> 0.25 over 2000 iterations).
ENVS="XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 \
LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 \
XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT10_PROG_REL=1.15 \
XT_ENTROPY=0.002 XT_STD_MAX=0.8 XT14_W_STANCE=-2"

case "${1:-}" in
  smoke) run=it15_smoke_$(date +%H%M); q="-q debug -l walltime=00:25:00"; iters=30; budget=1100 ;;
  long)  run=it15_cat_$(date +%m%d_%H%M); q="-q standard_ext -l walltime=04:00:00"; iters=7000; budget=13800 ;;
  *) echo "usage: $0 smoke|long"; exit 1 ;;
esac
# shellcheck disable=SC2086
qsub $q -N "abh-$run" -o "$RUN_DIR/pbs_logs/$run.out" \
  -v "RUN=$run,WARM=$WARM,MAX_ITER=$iters,NUM_ENVS=4096,TRAIN_SECONDS=$budget,ENVS=$ENVS" \
  "$RUN_DIR/repo/iterations/it15_cat/train_cat.pbs"
echo "$run queued"
