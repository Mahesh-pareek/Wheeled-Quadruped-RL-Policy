#!/bin/bash
# Command-delay sweep (7.5 / 10 / 15 ms, rest = realistic sensing) for #35 and the #28 stability alternative on fail6.json.
# usage: P=<pull_requests> BT=<PR #32 back-tester> delay_sweep.sh <seed>
S=$(cd "$(dirname "$0")" && pwd); PY=${PY:-python}
P=${P:?set P to the pull_requests folder}; BT=${BT:?set BT to a PR #32 back-tester checkout}; OUT=${OUT:-$S/../results/delay}
cd "$BT"
for c in pr35:$P/PR-35/source/tree/submission pr28alt:$P/PR-28/source/tree/policy/alternatives/stride_stability_v1/01_policy; do
  n=${c%%:*}; d=${c#*:}
  for a in 0.0075 0.010 0.015; do
    out=$OUT/${n}__act${a}_s$1; [ -f $out/summary.csv ] && continue; echo "=== $n act $a $(date +%H:%M:%S)"
    $PY -m backtester --policy $d/final.pt --deploy-cfg $d/deploy.yaml --suite $S/fail6.json --seed $1 --out $out \
      --physics organisers --leg-curve bench --workers 4 --analyze-decim 10 --attitude-estimator mahony --mahony-kp 0.5 \
      --sensor-noise-json backtester/examples/sensors_hardware.json --fall-rule either --action-delay-s $a --wheel-action-delay-s $a > $out.log 2>&1
    find "$out/cases" \( -name "*.csv" -o -path "*/streams/*" \) -size +1M -delete
  done
done
