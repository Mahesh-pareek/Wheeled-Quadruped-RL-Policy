#!/bin/bash
# One-factor ablation of the hard preset on PR #35's six hard-sensing failures.
# usage: P=<pull_requests> BT=<PR #32 back-tester> ablate.sh <seed>
S=$(cd "$(dirname "$0")" && pwd); PY=${PY:-python}
P=${P:?set P to the pull_requests folder}; BT=${BT:?set BT to a PR #32 back-tester checkout}; OUT=${OUT:-$S/../results/delay}
d=$P/PR-35/source/tree/submission
base="--attitude-estimator mahony --sensor-noise-json backtester/examples/sensors_hardware.json --fall-rule either"
cd "$BT"
while read name opts; do
  out=$OUT/pr35__${name}_s$1; echo "=== $name $(date +%H:%M:%S)"
  $PY -m backtester --policy $d/final.pt --deploy-cfg $d/deploy.yaml --suite $S/fail6.json --seed $1 --out $out \
    --physics organisers --leg-curve bench --workers 4 --analyze-decim 10 $base $opts > $out.log 2>&1; echo "    exit $?"
  find "$out/cases" \( -name "*.csv" -o -path "*/streams/*" \) -size +1M -delete
done <<LIST
act10 --action-delay-s 0.010 --wheel-action-delay-s 0.010 --obs-delay-s 0 --mahony-kp 0.5
obs5 --action-delay-s 0.005 --wheel-action-delay-s 0.005 --obs-delay-s 0.005 --mahony-kp 0.5
kp1 --action-delay-s 0.005 --wheel-action-delay-s 0.005 --obs-delay-s 0 --mahony-kp 1.0
LIST
