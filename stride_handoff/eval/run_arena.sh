#!/bin/bash
# PR #17's arena on one policy and seed (repo root, mjlab venv). Same levels, modes and scorer as arena/README.md.
#   bash stride_handoff/eval/run_arena.sh <policy.pt> <label> <seed> <out_dir>
set -u
POL=$1; L=$2; SEED=$3; O=$4; mkdir -p "$O"
run() {  # <level> <mode>
  r=$O/${L}__$1_s$SEED
  python -m backtester --policy "$POL" --deploy-cfg submission/deploy.yaml --suite arena/levels/$1.suite.json \
    --mode $2 --seed $SEED --out "$r" > "$r.log" 2>&1; echo "$L $1 s$SEED rc $?"
  python -I arena/scripts/arena_score.py "$L" --vmax 8.5 "$r" >> "$O/scores.jsonl"
}
for lv in L0a_holdout L0b_hard L1 L2 L3 L4mid; do run $lv stress; done
[ "$SEED" = 42 ] && for lv in spd_flat spd_top; do run $lv nominal; done
