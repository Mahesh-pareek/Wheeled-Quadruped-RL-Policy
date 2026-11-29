#!/bin/bash
# Evaluate a policy folder (final.pt + deploy.yaml) with the exact settings behind every number in the docs.
#   bash eval/run_eval.sh <back-tester checkout> <policy dir> <suite: real|kg10|dash100> <preset: real|hard|ideal> <seed> <out dir> [--video]
# Back-tester: PR #22 @ 4cca37f with eval/backtester_pr32_on_4cca37f.patch applied and eval/scenes/*.xml copied into
# xterra_loco/mjlab/assets/dhav1w/xmls/ (see RECONSTRUCTION_PROCEDURE.md, part E). One run = one seed x one suite.
set -euo pipefail
BT=$(cd "$1" && pwd); POL=$(cd "$2" && pwd); SUITE=$3; PRESET=$4; SEED=$5; OUT=$6; shift 6
HERE=$(cd "$(dirname "$0")" && pwd)
EST="--attitude-estimator mahony --sensor-noise-json backtester/examples/sensors_hardware.json"
case $PRESET in
  real) SENS="--action-delay-s 0.005 --wheel-action-delay-s 0.005 --mahony-kp 0.5" ;;
  hard) SENS="--action-delay-s 0.010 --wheel-action-delay-s 0.010 --obs-delay-s 0.005 --mahony-kp 1.0" ;;
  ideal) SENS=""; EST="--attitude-estimator truth" ;;   # true attitude, no sensor noise, no delays
  *) echo "preset must be real, hard or ideal"; exit 2 ;;
esac
mkdir -p "$(dirname "$OUT")"; OUT=$(cd "$(dirname "$OUT")" && pwd)/$(basename "$OUT")
cd "$BT"
python -m backtester --policy "$POL/final.pt" --deploy-cfg "$POL/deploy.yaml" --suite "$HERE/suites/$SUITE.json" \
  --seed "$SEED" --out "$OUT" --physics organisers --leg-curve bench --workers "${WORKERS:-4}" --analyze-decim 10 \
  $EST --fall-rule either $SENS "$@"
python3 "$HERE/readout.py" "$(dirname "$OUT")"
