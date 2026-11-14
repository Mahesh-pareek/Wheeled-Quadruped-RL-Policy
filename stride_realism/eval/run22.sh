#!/bin/bash
# Back-test a policy with PR #22's parallel backtester (branch backtester/version-3, commit 4cca37f) at the organisers'
# physics (0.5 ms, RK4, impratio 100). Every number in stride_realism/README.md comes from this script.
#   PR22=<checkout of PR #22> [SEED=n] bash stride_realism/eval/run22.sh <policy.pt> <deploy.yaml> <tag> [real|hard|rob|ideal|ideal21|battery|arena ...]
# real  = Mahony attitude estimator (kp 0.5), 5 ms leg + wheel command delay, PR #22's hardware sensor model, fall on
#         roll/pitch or tilt ("either"). Suite real.json: 4 envelope cases + 17 holdout cases at an 8.5 m/s stick.
# hard  = the same suite at 10 ms leg + wheel delay, 5 ms observation delay, Mahony kp 1.0 (margin check).
# rob   = real in robustness mode, 2 trials per case (payload 0-5 kg, CoM, friction 0.8-1.1, actuator 0.85-1.0).
# ideal = no sensor model or delay; suite ideal.json (4 envelope cases).
# ideal21 = the real suite's 21 cases with no sensor model or delay.
# battery = the organisers' 92-case battery (PR #22 backtester/examples/organisers_battery.json), no sensor model or delay.
# arena = suites/arena_fast.json, stress mode (8 trials), no sensor model or delay: the 18 PR #17 arena cases that command
#         above 7 m/s (each carries its own randomize block: payload, friction 0.35-1.25, sensor noise).
# Logs every 10th physics step (5 ms): the summary is identical to full-rate logging, at a tenth of the disk.
set -u
HERE=$(cd "$(dirname "$0")" && pwd); REPO=$(cd "$HERE/../.." && pwd)
X=$(cd "${PR22:?set PR22 to a checkout of PR #22}" && pwd)
POL=$(cd "$(dirname "$1")" && pwd)/$(basename "$1"); CFG=$(cd "$(dirname "$2")" && pwd)/$(basename "$2"); tag=$3; shift 3
# the suites' terrain scenes live in this repo; PR #22 reads them relative to its own root
for f in "$REPO"/xterra_loco/mjlab/assets/dhav1w/xmls/scene_adv_*.xml "$REPO"/xterra_loco/mjlab/assets/dhav1w/xmls/scene_competition_slope_*5.xml \
  "$REPO"/xterra_loco/mjlab/assets/dhav1w/xmls/arena_{L0b_hard_hard0,L1_dense5,L3_vhard10run25}.xml; do
  cp -n "$f" "$X/xterra_loco/mjlab/assets/dhav1w/xmls/"
done
SENS="--sensor-noise-json $X/backtester/examples/sensors_hardware.json --fall-rule either"
REAL="--action-delay-s 0.005 --wheel-action-delay-s 0.005 --attitude-estimator mahony $SENS"
HARD="--action-delay-s 0.010 --wheel-action-delay-s 0.010 --obs-delay-s 0.005 --attitude-estimator mahony --mahony-kp 1.0 $SENS"
S=${SEED:-42}; [ "$S" = 42 ] || tag=${tag}_s$S
for su in ${*:-real ideal}; do
  r=$HERE/results/${tag}__$su
  SUITE=$HERE/suites/$su.json
  case $su in real) F=$REAL;; hard) F=$HARD; SUITE=$HERE/suites/real.json;; rob) F="$REAL --mode robustness --trials 2";; ideal) F="";;
    ideal21) F=""; SUITE=$HERE/suites/real.json;; battery) F=""; SUITE=$X/backtester/examples/organisers_battery.json;;
    arena) F="--mode stress"; SUITE=$HERE/suites/arena_fast.json;; *) echo "unknown preset $su"; exit 1;; esac
  (cd "$X" && python -m backtester --policy "$POL" --deploy-cfg "$CFG" --suite "$SUITE" \
    --mode nominal --seed "$S" --physics organisers --workers "${WORKERS:-4}" --analyze-decim 10 $F --out "$r") > "$r.log" 2>&1 &
  bt=$!
  # ~20 MB of per-step CSVs per case: prune each finished case during the run (a 144-run stress suite fills a small disk)
  while kill -0 $bt 2>/dev/null; do sleep 15; for c in "$r"/cases/*/case_summary.json; do [ -f "$c" ] && find "${c%/*}" -type f \
    \( -name 'timeseries_*.csv' -o -name action_judgements.csv -o -name policy.csv \) -delete; done; done
  wait $bt; echo "${tag}__$su rc $?"
  find "$r" -type f \( -name 'timeseries_*.csv' -o -name action_judgements.csv -o -name policy.csv \) -delete
done
