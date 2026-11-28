#!/bin/bash
# stride-cpg on the PBS cluster. Login node: qsub/qstat/tail/grep only (no python, no training).
#
#   bash scripts/stride_cpg/launch.sh smoke     # debug queue (<= 29 min): S0 12 its, then all five S1 for 4 its
#   bash scripts/stride_cpg/launch.sh s0        # standard queue: S0 base from scratch
#   bash scripts/stride_cpg/launch.sh s1 [JOBID] # standard queue: five S1 actors (after JOBID if given)
#   bash scripts/stride_cpg/launch.sh all       # S0, then the five S1 jobs held until S0 succeeds
#   bash scripts/stride_cpg/launch.sh status
#
# WALLTIME defaults: S0 48 h, S1 24 h (override S0_WALLTIME / S1_WALLTIME).
set -euo pipefail
ITER="$(cd "$(dirname "$0")/../.." && pwd)"
HERE="$ITER/scripts/stride_cpg"
PROJECT="${XT_PBS_PROJECT:?set XT_PBS_PROJECT to the PBS project code}"
XT_BUNDLE="${XT_BUNDLE:-$(cd "$ITER/../../.." && pwd)}"
LOGS="$ITER/run/pbs_logs"; mkdir -p "$LOGS"
[ -f "$XT_BUNDLE/isaac-go2w.sif" ] && [ -d "$XT_BUNDLE/env" ] && [ -d "$XT_BUNDLE/tools" ] \
  || { echo "container bundle not found at XT_BUNDLE=$XT_BUNDLE" >&2; exit 1; }
V="ITER=$ITER,XT_BUNDLE=$XT_BUNDLE"
ACTORS="control pose robust sprint recovery"
sub() { qsub -P "$PROJECT" "$@"; }

s1() {  # $1 queue, $2 walltime, $3 smoke, $4 optional dependency job id
  local dep=(); [ -n "${4:-}" ] && dep=(-W depend=afterok:"$4")
  local tag=""; [ "$3" = 1 ] && tag="smoke_"
  for a in $ACTORS; do
    id=$(sub -q "$1" -l walltime="$2" ${dep[@]+"${dep[@]}"} -N "cpg-$a" -j oe -o "$LOGS/${tag}$a.out" \
         -v "$V,STAGE=$a,SMOKE=$3" "$HERE/job.pbs")
    echo "$a: $id"
  done
}

case "${1:-status}" in
  smoke)
    # debug queue allows one job at a time on some setups: S0 smoke first, S1 smokes after it.
    s0=$(sub -q debug -l walltime=00:29:00 -N cpg-s0-smoke -j oe -o "$LOGS/smoke_s0_base.out" \
         -v "$V,STAGE=s0_base,SMOKE=1" "$HERE/job.pbs")
    echo "s0 smoke: $s0"
    echo "after it finishes OK:  bash scripts/stride_cpg/launch.sh smoke-s1" ;;
  smoke-s1)
    s1 debug 00:29:00 1 ;;
  s0)
    sub -q standard -l walltime="${S0_WALLTIME:-48:00:00}" -N cpg-s0 -j oe -o "$LOGS/s0_base.out" \
        -v "$V,STAGE=s0_base,SMOKE=0" "$HERE/job.pbs" ;;
  s1)
    s1 standard "${S1_WALLTIME:-24:00:00}" 0 "${2:-}" ;;
  all)
    s0=$(sub -q standard -l walltime="${S0_WALLTIME:-48:00:00}" -N cpg-s0 -j oe -o "$LOGS/s0_base.out" \
         -v "$V,STAGE=s0_base,SMOKE=0" "$HERE/job.pbs")
    echo "s0: $s0"
    s1 standard "${S1_WALLTIME:-24:00:00}" 0 "$s0" ;;
  resume)
    # bash launch.sh resume <s0 run dir name> <checkpoint file> <n>   -> continue S0, then the five S1 actors
    [ $# -ge 4 ] || { echo "usage: launch.sh resume RUN_DIR_NAME model_N.pt N"; exit 1; }
    s0=$(sub -q standard -l walltime="${S0_WALLTIME:-48:00:00}" -N cpg-s0-r$4 -j oe -o "$LOGS/s0_base_resume$4.out" \
         -v "$V,STAGE=s0_base,SMOKE=0,RESUME_RUN=$2,RESUME_CKPT=$3" "$HERE/job.pbs")
    echo "s0 resume: $s0"
    s1 standard "${S1_WALLTIME:-24:00:00}" 0 "$s0" ;;
  gallop)
    # bash launch.sh gallop <parent stride-cpg iteration path> [JOBID]  -> gallop sprint actor, warm-started from the
    # parent's newest s0_base checkpoint (copied into ./warm/ by the job), after JOBID succeeds if given.
    [ $# -ge 2 ] || { echo "usage: launch.sh gallop PARENT_ITER_PATH [JOBID]"; exit 1; }
    dep=(); [ -n "${3:-}" ] && dep=(-W depend=afterok:"$3")
    sub -q standard -l walltime="${S1_WALLTIME:-24:00:00}" ${dep[@]+"${dep[@]}"} -N cpg-gallop -j oe \
        -o "$LOGS/gallop_sprint.out" -v "$V,STAGE=gallop_sprint,SMOKE=0,PARENT_ITER=$2" "$HERE/job.pbs" ;;
  gallop-smoke)
    [ $# -ge 2 ] || { echo "usage: launch.sh gallop-smoke PARENT_ITER_PATH"; exit 1; }
    sub -q debug -l walltime=00:29:00 -N cpg-gallop-s -j oe -o "$LOGS/smoke_gallop_sprint.out" \
        -v "$V,STAGE=gallop_sprint,SMOKE=1,PARENT_ITER=$2" "$HERE/job.pbs" ;;
  child)
    # bash launch.sh child STAGE PARENT_ITER_PATH [JOBID] -> any stage warm-started from another iteration's newest
    # s0_base checkpoint (copied into ./warm/ by the job), e.g. gallop_v2, gallop_v2_idh, sprint_idh.
    [ $# -ge 3 ] || { echo "usage: launch.sh child STAGE PARENT_ITER_PATH [JOBID]"; exit 1; }
    dep=(); [ -n "${4:-}" ] && dep=(-W depend=afterok:"$4")
    sub -q standard -l walltime="${S1_WALLTIME:-24:00:00}" ${dep[@]+"${dep[@]}"} -N "cpg-$2" -j oe         -o "$LOGS/$2.out" -v "$V,STAGE=$2,SMOKE=0,PARENT_ITER=$3" "$HERE/job.pbs" ;;
  child-smoke)
    [ $# -ge 3 ] || { echo "usage: launch.sh child-smoke STAGE PARENT_ITER_PATH"; exit 1; }
    sub -q debug -l walltime=00:29:00 -N "cpgs-$2" -j oe -o "$LOGS/smoke_$2.out"         -v "$V,STAGE=$2,SMOKE=1,PARENT_ITER=$3" "$HERE/job.pbs" ;;
  status)
    qstat -u "$USER" 2>/dev/null | tail -n +4 || true
    for f in "$LOGS"/*.out; do [ -f "$f" ] && printf "%-24s %s\n" "$(basename "$f")" "$(grep -a 'Learning iteration' "$f" | tail -1 | tr -s ' ')"; done ;;
  *) echo "usage: launch.sh smoke|smoke-s1|s0|s1 [JOBID]|all|status"; exit 1 ;;
esac
