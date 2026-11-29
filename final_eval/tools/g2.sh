#!/bin/bash
# G2: real or hard sensing x M1 (bench leg curve) x seed, PR #32 back-tester @ organisers' physics, 4 workers.
# usage: P=<pull_requests> BT=<PR #32 back-tester> g2.sh <preset real|hard> <seed> name ...
#        SUITE=<suite json> (default real.json), XFLAGS=<extra back-tester flags, e.g. --video>
#        (one heavy job at a time: runs candidates one after another)
set -u
S=$(cd "$(dirname "$0")" && pwd); PY=${PY:-python}
P=${P:?set P to the pull_requests folder holding PR-NN/source/tree}; BT=${BT:?set BT to a PR #32 back-tester checkout}
OUT=${OUT:-$S/../results/g2}; SUITE=${SUITE:-$S/real.json}; XFLAGS=${XFLAGS:-}
preset=$1 seed=$2; shift 2
pol() { case $1 in
  pr35|pr37|pr36|pr28) n=${1#pr}; echo "$P/PR-$n/source/tree/submission" ;;
  pr28alt) echo "$P/PR-28/source/tree/policy/alternatives/stride_stability_v1/01_policy" ;;
  h2p1r3) echo "$S/../candidates/H2p1r3" ;;
  *) echo "unknown candidate $1" >&2; exit 2 ;; esac; }
SENS="--action-delay-s 0.005 --wheel-action-delay-s 0.005 --attitude-estimator mahony --mahony-kp 0.5 \
--sensor-noise-json backtester/examples/sensors_hardware.json --fall-rule either"
[ "$preset" = hard ] && SENS="--action-delay-s 0.010 --wheel-action-delay-s 0.010 --obs-delay-s 0.005 \
--attitude-estimator mahony --mahony-kp 1.0 --sensor-noise-json backtester/examples/sensors_hardware.json --fall-rule either"
cd "$BT"
for n in "$@"; do
  d=$(pol "$n") || exit 2; out=$OUT/${n}__${preset}_M1_s${seed}
  [ -f "$out/manifest.json" ] && grep -q '"status": "completed"' "$out/manifest.json" && { echo "skip $n"; continue; }
  free_kb=$(df -k "$S" | awk 'NR==2 {print $4}')
  [ "$free_kb" -lt 1500000 ] && { echo "stop: under 1.5 GB free"; exit 3; }
  echo "=== $n $preset M1 s$seed $(date +%H:%M:%S)"
  $PY -m backtester --policy "$d/final.pt" --deploy-cfg "$d/deploy.yaml" --suite "$SUITE" --seed "$seed" \
    --out "$out" --physics organisers --leg-curve bench --workers 4 --analyze-decim 10 $SENS $XFLAGS > "$out.log" 2>&1
  echo "    exit $? $(date +%H:%M:%S)"
  # keep summaries; drop large per-case time series except the flat dashes (disk is nearly full)
  find "$out/cases" \( -name "*.csv" -o -path "*/streams/*" \) -size +1M ! -path "*fullstick_dash*" -delete
done
