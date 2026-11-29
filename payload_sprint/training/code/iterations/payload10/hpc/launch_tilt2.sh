#!/bin/bash
# payload10: one training link per arm, continuing PR #35's sprint (riskfix rf2_s3 m3996) with its exact recipe plus
# payloads up to STRIDE_PAYLOAD_MAX kg. Debug queue by default (one ~23 min link = ~400 iterations).
#   STEPS=400 bash iterations/payload10/hpc/launch_tilt2.sh t3 t4   (tilt arms; later assignments win over rf2_s3.env)
set -euo pipefail
ITER="$(cd "$(dirname "$0")/../../.." && pwd)"
PROJECT="$(cat "$ITER/../.pbs_project")"
mkdir -p "$ITER/run/pbs_logs" "$ITER/run/envs"
S3="$(cat "$ITER/iterations/payload10/rf2_s3.env")"   # rf2_s3's knobs, copied from riskfix_v1_0111_27nov/run/envs
declare -A KNOBS
KNOBS[t3]="$S3 STRIDE_PAYLOAD_MAX=10 STRIDE_W_flat_orientation=-150 STRIDE_W_ang_vel_xy=-0.5"   # tilt: penalties ~10% of progress (t1/t2 at 4x were ~3%)
KNOBS[t4]="$S3 STRIDE_PAYLOAD_MAX=10 STRIDE_W_flat_orientation=-300 STRIDE_W_ang_vel_xy=-1.0"   # ~20% of progress
LOGS="$ITER/logs/him_rsl_rl/mjlab/stride_control"
for v in "$@"; do
  run="pl_$v"; d=$(ls -d "$LOGS"/*_"$run" | tail -1)
  n0=$(ls "$d" | sed -n 's/^model_\([0-9]*\)\.pt$/\1/p' | sort -n | tail -1)
  n1=$((n0 + ${STEPS:-400}))
  ef="$ITER/run/envs/${run}_$n1.env"; [ -e "$ef" ] || echo "${KNOBS[$v]}" > "$ef"
  J=$(qsub -P "$PROJECT" -q ${QUEUE:-debug} -l walltime=${WALL:-00:29:00} -N "pl-$v" \
    -o "$ITER/run/pbs_logs/${run}_${n1}_$(date +%H%M).out" \
    -v ITER="$ITER",RUN="$run",WARM_CKPT=iterations/it27_sprint_cat/warm/model_400.pt,TOTAL_ITER=$n1,NUM_ENVS=${NUM_ENVS:-4096},CHUNK_SECONDS=${CHUNK_SECONDS:-1380},ENVFILE="$ef" \
    "$ITER/iterations/riskfix/hpc/chunk_rf.pbs")
  echo "$run: model_$n0 -> $n1 job $J"
done
