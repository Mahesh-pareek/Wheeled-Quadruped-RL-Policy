#!/bin/bash
# Queue it17 as chains of debug-queue links (chunk_it18.pbs), one chain per
# variant, when standard_ext is backed up. Same knobs as launch_it18.sh.
#
#   bash scripts/hpc_iter/chain_it17.sh <links> a b
set -euo pipefail
ITER="$(cd "$(dirname "$0")/../.." && pwd)"
PROJECT="$(cat "$ITER/../.pbs_project")"
mkdir -p "$ITER/run/pbs_logs"
links=${1:?links per chain}; shift
[ "$#" -gt 0 ] || { echo "name the variants"; exit 1; }
# COMMON, KNOBS and WARM exactly as launch_it18.sh
eval "$(sed -n '/^WARM=/p; /^COMMON=/,/"$/p; /^declare -A KNOBS/,/^)/p' "$ITER/scripts/hpc_iter/launch_it18.sh")"
for v in "$@"; do
  [ -n "${KNOBS[$v]+x}" ] || { echo "unknown variant $v"; exit 1; }
  run=it18_${v}_chain_$(date +%m%d_%H%M)
  prev=""
  for i in $(seq 1 "$links"); do
    dep=${prev:+-W depend=afterany:$prev}
    # shellcheck disable=SC2086
    prev=$(qsub -P "$PROJECT" $dep -N "xt-${run}_$i" -o "$ITER/run/pbs_logs/${run}_$i.out" \
      -v "ITER=$ITER,RUN=$run,WARM=$WARM,TOTAL_ITER=7000,NUM_ENVS=4096,ENVS=$COMMON ${KNOBS[$v]}" \
      "$ITER/scripts/hpc_iter/chunk_it18.pbs")
    echo "$run link $i: $prev"
  done
done
