#!/bin/bash
# PR #14 + RMA / ID Head on the cluster. Login node: qsub/qstat/tail/grep only.
#
#   bash scripts/stride_rmaid/launch.sh smoke [K RMA IDH BOTH]   # debug queue: 2 rounds per stage, whole chain
#   bash scripts/stride_rmaid/launch.sh run   [K RMA IDH BOTH]   # standard queue: the full chains (4 GPUs)
#   bash scripts/stride_rmaid/launch.sh status
#
# Each variant is one job running its whole chain (4,440 PPO rounds + tests +
# adapter search + RMA phase 2 + composition + evaluation). Re-submitting the
# same variant continues where it stopped. WALLTIME defaults to the 96 h
# maximum; set it to 1.5x the measured time once the first stages report
# their speed (chain.log prints every step's duration).
set -euo pipefail
ITER="$(cd "$(dirname "$0")/../.." && pwd)"
HERE="$ITER/scripts/stride_rmaid"
PROJECT="${XT_PBS_PROJECT:?set XT_PBS_PROJECT to your PBS project}"
XT_BUNDLE="${XT_BUNDLE:-$(cd "$ITER/../../.." && pwd)}"
LOGS="$ITER/run/pbs_logs"; mkdir -p "$LOGS"
check_bundle() {
  { [ -f "${XT_SIF:-$XT_BUNDLE/isaac-go2w.sif}" ] || [ -f "$XT_BUNDLE/xterra.sif" ]; } && [ -d "$XT_BUNDLE/env" ] && [ -d "$XT_BUNDLE/tools" ] \
    || { echo "container bundle not found at XT_BUNDLE=$XT_BUNDLE (needs isaac-go2w.sif or xterra.sif, env/, tools/)" >&2; exit 1; }
}
cmd="${1:-status}"; shift || true
variants="${*:-K RMA IDH BOTH}"
case "$cmd" in
  smoke|run)
    check_bundle
    [ "$cmd" = smoke ] && { q=debug; wt=00:29:00; } || { q=standard; wt="${WALLTIME:-96:00:00}"; }
    for v in $variants; do
      id=$(qsub -P "$PROJECT" -q "$q" -l walltime="$wt" -N "rmaid-$v${cmd:0:1}" -o "$LOGS/rmaid_${v}_$cmd.out" -j oe \
        -v "ITER=$ITER,VARIANT=$v,MODE=$cmd,XT_BUNDLE=$XT_BUNDLE${XT_SIF:+,XT_SIF=$XT_SIF}" "$HERE/chain_job.pbs")
      echo "$cmd $v: $id"
    done ;;
  status)
    qstat -u "$USER" 2>/dev/null | tail -n +4 || true
    for v in K RMA IDH BOTH; do
      for d in "$ITER/analysis/rmaid/$v" "$ITER/analysis/rmaid/${v}_smoke"; do
        [ -f "$d/chain.log" ] && printf "%-12s %s\n" "$(basename "$d")" "$(tail -1 "$d/chain.log")"
      done
    done ;;
  *) echo "usage: launch.sh smoke|run [variants] | status"; exit 1 ;;
esac
