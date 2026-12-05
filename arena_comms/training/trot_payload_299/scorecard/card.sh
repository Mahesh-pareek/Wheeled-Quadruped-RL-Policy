#!/bin/bash
# card.sh BUILD_DIR LABEL [WORKERS]: the 8-case checklist (loop_cheap.json) on a deploy build -> score.py (7 rows, pass/fail),
# appends one JSON line to scorecard/scores.jsonl. Bench leg-motor curve with mirrored braking, organisers' physics,
# Mahony attitude filter (kp 0.5), IMU noise off / encoder noise on (sensors_noimu.json), 5 ms action delays, seed 42.
# Needs: BT = the speed-bands v6 realism_backtest folder (the one with backtester/), PY = python with its requirements.
set -e
HERE=$(cd "$(dirname "$0")" && pwd); B=$(readlink -f "$1"); L=$2; W=${3:-4}; PY=${PY:-python}; BT=${BT:?set BT to realism_backtest}
O=$HERE/res/$L; rm -rf "$O"; mkdir -p "$HERE/res"
cd "$BT" && PYTHONPATH=.:.. OMP_NUM_THREADS=1 $PY -m backtester --policy "$B/policy.pt" --deploy-cfg "$B/deploy.yaml" \
  --suite "$HERE/loop_cheap.json" --seed 42 --out "$O" --physics organisers --leg-curve bench --fall-rule either --workers "$W" \
  --attitude-estimator mahony --mahony-kp 0.5 --sensor-noise-json "$HERE/sensors_noimu.json" \
  --action-delay-s 0.005 --wheel-action-delay-s 0.005 > "$O.log" 2>&1
$PY "$HERE/score.py" "$O" "$L"
find "$O" \( -name "timeseries_*.csv" -o -name "action_judgements.csv" -o -name streams \) -prune -exec rm -rf {} +
