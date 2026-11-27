#!/bin/bash
# Film one package on the riskfix risk suite with PR #22's backtester (organisers' physics), keeping timeseries for
# stability.py / wheel_under_hip.py.   bash risk_runs.sh <pkg_dir> <tag> [ideal|real ...]   -> runs/<tag>__risk_<mode>
set -u; unset PYTHONPATH
ROOT=$(cd "$(dirname "$0")/../../.." && pwd); P=$(cd "$1" && pwd); tag=$2; shift 2
D=$ROOT/results/research_loop/riskfix; X=$ROOT/external/pr22
REAL="--action-delay-s 0.005 --wheel-action-delay-s 0.005 --attitude-estimator mahony \
--sensor-noise-json $X/backtester/examples/sensors_hardware.json --fall-rule either"
mkdir -p $D/runs
for mode in ${*:-ideal real}; do r=$D/runs/${tag}__risk_$mode; [ -f $r/summary.csv ] && continue
  F=""; [ $mode = real ] && F="$REAL"
  (cd $X && $ROOT/.venv/bin/python -m backtester --policy $P/policy.pt --deploy-cfg $P/deploy.yaml --suite $D/suites/risk.json \
    --mode nominal --seed 42 --physics organisers --workers ${WORKERS:-2} --analyze-decim 10 --video $F --out $r) > $r.log 2>&1
  echo "[$(date +%T)] ${tag}__risk_$mode rc $?"
done
