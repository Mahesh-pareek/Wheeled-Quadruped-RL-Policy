#!/bin/bash
# bash run_tests.sh <tasks file> <parallel>, run from a folder W (default: the current one) that holds
# bt/ (a copy of this repository: the back-tester is bt/testers/backtester), suites/ (this folder's suites) and policies/<name>/{policy.pt,deploy.yaml}.
# Task line: <out name> <suite file under suites/> <policy name under policies/> <workers> [floor scene]
# The floor scene (e.g. scene_flat.xml, the organisers' flat floor) replaces the suite's zz_view_roll.xml (the realistic
# floor) in every case: rolllock_suite.json with scene_flat.xml is the roll-lock test on the organisers' floor.
# Settings: organisers' physics, bench leg curve (braking mirrored), fall rule either, Mahony kp 0.5, IMU noise off
# (suites/sensors_noimu.json), 5 ms action delays, seed 42.
set -uo pipefail
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 CUDA_VISIBLE_DEVICES=
W=${W:-$(pwd)}; mkdir -p $W/results
one() {
  out=$1 suite=$W/suites/$2 pol=$3 nw=$4 floor=${5:-}; o=$W/results/$out
  [ -f "$o/summary.csv" ] && { echo "[tt] skip $out (done)"; return 0; }
  rm -rf $o
  if [ -n "$floor" ]; then   # same suite on another floor
    sed "s#xmls/zz_view_roll\.xml#xmls/$floor#; s#\"name\": \"\([^\"]*\)\"#\"name\": \"\1_${floor%.xml}\"#" "$suite" > $o.suite.json; suite=$o.suite.json
  fi
  (cd $W/bt/testers/backtester && PYTHONPATH=.:../.. python -m backtester --policy $W/policies/$pol/policy.pt --deploy-cfg $W/policies/$pol/deploy.yaml \
     --suite $suite --seed 42 --out $o --physics organisers --leg-curve bench --fall-rule either --workers $nw \
     --attitude-estimator mahony --mahony-kp 0.5 --sensor-noise-json $W/suites/sensors_noimu.json \
     --action-delay-s 0.005 --wheel-action-delay-s 0.005 --case-timeout 3000 > $o.log 2>&1)
  echo "[tt] $out exit $? $(date +%H:%M:%S)"
}
export -f one; export W
grep -v '^#' "$1" | grep . | xargs -P "${2:-8}" -L 1 bash -c 'one "$@"' _
echo "[tt] TESTS_DONE"
