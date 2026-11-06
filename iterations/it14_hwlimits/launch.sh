#!/bin/bash
# Queue the it14 fine-tunes on the cluster. Run on the login node from the run
# directory, after syncing the repo (hpc/HPC_ACCESS.md) and copying the warm
# start to repo/logs/runs/it14_warm/b600_std05.pt.
#
#   bash repo/iterations/it14_hwlimits/launch.sh [a|b ...]
#
# Each run is a chain of LINKS (default 3) debug-queue links (train_chunk.pbs) to 600
# iterations; checkpoints every 100 in repo/logs/him_rsl_rl/mjlab/it14/phase1/.
set -euo pipefail
RUN_DIR=$(pwd)
[ -f "$RUN_DIR/repo/iterations/hpc/train_chunk.pbs" ] || { echo "run from the run directory"; exit 1; }
mkdir -p "$RUN_DIR/pbs_logs"

# it11_b's env, as in iterations/it10_heading/README.md, with it13's lower noise.
BASE="XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 \
LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT_ENTROPY=0.002 XT_STD_MAX=0.6 XT10_FEAT=1 \
XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 \
XT_MIRROR_COEF=0.5 XT10_PROG_REL=1.15 XT14_POSE_DEFAULT=0.5 XT14_STANDING=0.2"
declare -A KNOBS=(
  [a]="XT14_W_CALF_VEL=-3 XT14_W_CALF_STOP=-10 XT14_W_WHEEL_CMD=-2 XT14_W_WHEEL_VEL=-1 XT14_W_STANCE=-2"
  [b]="XT14_W_CALF_VEL=-6 XT14_W_CALF_STOP=-20 XT14_W_WHEEL_CMD=-4 XT14_W_WHEEL_VEL=-2 XT14_W_STANCE=-4"
  # Round 2 (after a_300 / b_100: -1.5 to -3 s on the top-speed dash). The wheel
  # demand ceiling moves to 44 (40-45 is inside the envelope and carries the
  # stance thrust), and the calf shoulder starts at 9.0 instead of 8.56, where
  # the normal gait's p95 sits.
  [c]="XT14_W_CALF_VEL=-4 XT14_CALF_W0=9.0 XT14_W_CALF_STOP=-10 XT14_CALF_MARGIN=0.05 XT14_W_WHEEL_CMD=-2 XT14_WHEEL_CMD_CEIL=44 XT14_W_WHEEL_VEL=-1 XT14_W_STANCE=-2"
)
# Warm start per run (default: it11_b model_600 with the std reset).
# d: round-2 knobs continued from it14_b model_599 (best hardware numbers,
# 23.4 s top-speed dash). z: control with every it14 weight at 0, to separate
# the cost of the fine-tune setup (std reset, std cap, command mix) from the
# cost of the new terms.
declare -A WARMS=([d]=logs/runs/it14_warm/b599.pt)
KNOBS[d]=${KNOBS[c]}
KNOBS[z]=""

[ "$#" -gt 0 ] || set -- a b
for v in "$@"; do
  run=it14_$v
  w=${WARMS[$v]:-logs/runs/it14_warm/b600_std05.pt}
  [ -f "$RUN_DIR/repo/$w" ] || { echo "$run: warm start $w missing"; exit 1; }
  prev=""
  for link in $(seq 1 ${LINKS:-3}); do
    dep=${prev:+-W depend=afterany:$prev}
    prev=$(qsub $dep -N "abh-$run-$link" -o "$RUN_DIR/pbs_logs/$run.$link.out" \
      -v "ITER=it14_hwlimits,TASK=xTerra-Mjlab-Velocity-HwLimits-Dhav1w-Phase1,NUM_ENVS=4096,RUN=$run,TOTAL_ITER=600,LOG_SEG=it14,WARM=$w,ENVS=$BASE ${KNOBS[$v]}" \
      "$RUN_DIR/repo/iterations/hpc/train_chunk.pbs")
    echo "$run link $link: $prev"
  done
done
