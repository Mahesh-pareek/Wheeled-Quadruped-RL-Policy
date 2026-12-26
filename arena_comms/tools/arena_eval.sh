#!/bin/bash
# Backtest one policy on suites (stress mode, seed 42, bench leg curve), score, prune raw CSVs.
#   ARENA_REPO=<PR #44/#50 checkout> bash arena_eval.sh <label> <policy_dir with policy.pt+deploy.yaml> <mode> <suite.json>...
# Results: arena_comms/work/results/<label>/<suite>/ ; one JSON line per suite appended to $ARENA_SCORES
# (default arena_comms/work/scores.jsonl). Tag lines with the machine by setting ARENA_HOST (pc-a, pc-b);
# ARENA_SEED (default 42) for a second-seed check, in a separate ARENA_SCORES file.
set -uo pipefail
R=${ARENA_REPO:?set ARENA_REPO}; A=$(cd "$(dirname "$0")/.." && pwd)
PY=${ARENA_PY:-python}; OUT=$R/arena_comms/work/results; SC=${ARENA_SCORES:-$R/arena_comms/work/scores.jsonl}
label=$1 pol=$(cd "$2" && pwd) mode=$3; shift 3
vmax=$(awk '/^  lin_vel_x:/{getline; getline; gsub(/[- ]/,""); print; exit}' "$pol/deploy.yaml")
for suite in "$@"; do
  suite=$(cd "$(dirname "$suite")" && pwd)/$(basename "$suite"); name=$(basename "$suite" .suite.json); o=$OUT/$label/$name
  rm -rf "$o"; mkdir -p "$OUT/$label"
  (cd "$R/realism_backtest" && OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 $PY -m backtester --policy "$pol/policy.pt" \
     --deploy-cfg "$pol/deploy.yaml" --suite "$suite" --mode "$mode" --seed "${ARENA_SEED:-42}" --leg-curve bench \
     --workers "${ARENA_WORKERS:-3}" --out "$o" > "$OUT/$label/$name.log" 2>&1)
  $PY -I "$A/tools/min_height.py" "$o" >> "$OUT/$label/$name.log" 2>&1   # needs timeseries_policy.csv: run before pruning
  find "$o" -type f \( -name timeseries_sim.csv -o -name policy.csv -o -name timeseries_policy.csv \
       -o -name action_judgements.csv \) -delete 2>/dev/null
  $PY -I "$A/tools/arena_score.py" "$label${ARENA_HOST:+@$ARENA_HOST}" ${vmax:+--vmax $vmax} "$o" >> "$SC"
  echo "done $label/$name"
done
echo "ARENA_EVAL_DONE $label"
