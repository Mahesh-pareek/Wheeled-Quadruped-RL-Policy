#!/bin/bash
# One policy x one sensing preset x one seed on a case file, with the realism back-tester in ../backtester.
# usage: run_realism.sh <policy_dir> <real|hard> <seed> <real|yaw_lat> <out_dir> [extra back-tester flags]
#   policy_dir holds final.pt and deploy.yaml. Run it from the repo root, with the repo's xterra_loco/ importable.
#   real = 5 ms action delay, Mahony kp 0.5; hard = 10 ms action delay, 5 ms observation delay, Mahony kp 1.0.
#   Both use the organisers' physics, the bench leg curve, the hardware sensor-noise file and the either-axis fall rule.
set -eu
pol=$1 preset=$2 seed=$3 suite=$4 out=$5; shift 5
HERE=$(cd "$(dirname "$0")/.." && pwd)
SENS="--action-delay-s 0.005 --wheel-action-delay-s 0.005 --mahony-kp 0.5"
[ "$preset" = hard ] && SENS="--action-delay-s 0.010 --wheel-action-delay-s 0.010 --obs-delay-s 0.005 --mahony-kp 1.0"
cd "$HERE"
# the cases name scene files that the repo does not ship (it ignores xmls/scene_*): copy them next to dhav1w.xml, never over an existing file
cp -n scenes/*.xml "${REPO_ROOT:?set REPO_ROOT to the repo root}/xterra_loco/mjlab/assets/dhav1w/xmls/" || true  # cp -n exits 1 when it skips an existing file
OMP_NUM_THREADS=1 PYTHONPATH="${REPO_ROOT:?set REPO_ROOT to the repo root}:$HERE" \
python -m backtester --policy "$pol/final.pt" --deploy-cfg "$pol/deploy.yaml" --suite "cases/$suite.json" --seed "$seed" \
  --out "$out" --physics organisers --leg-curve bench --workers 4 --analyze-decim 10 --attitude-estimator mahony \
  --sensor-noise-json backtester/examples/sensors_hardware.json --fall-rule either $SENS "$@"
