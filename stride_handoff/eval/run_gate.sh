#!/bin/bash
# Stability gate (51 cases at 8.5 and at 7 m/s), margin ladder (31 cases) and the 8.5 m/s holdout / brake / drift
# suites, nominal mode (repo root, mjlab venv). Compare runs with gate_report.py / ladder_report.py <label=out_dir> ...
#   bash stride_handoff/eval/run_gate.sh <policy.pt> <label> <out_dir> [seed]
set -u
POL=$1; L=$2; O=$3; SEED=${4:-42}; mkdir -p "$O"
for s in gate8.5 gate7 ladder8.5 holdout8.5 brake8.5 drift8.5; do
  python -m backtester --policy "$POL" --deploy-cfg submission/deploy.yaml --suite stride_handoff/eval/suites/$s.json \
    --mode nominal --seed $SEED --out "$O/${L}__${s}_s$SEED" > "$O/${L}__${s}_s$SEED.log" 2>&1; echo "$L $s s$SEED rc $?"
done
