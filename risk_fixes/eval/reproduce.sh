#!/bin/bash
# Re-create the riskfix back-tests from a fresh checkout: the 7-case risk suite (with videos and the risk table) and the
# 21-case real / hard / ideal suites behind submission/MODEL_CARD.md.
#
#   bash risk_fixes/eval/reproduce.sh <PR #22 checkout> <out dir> [suite ...]      suites: risk risk_real real hard ideal
#   SEED=7 VIDEO=1 PKG=<dir with policy.pt + deploy.yaml> WORKERS=8 bash risk_fixes/eval/reproduce.sh ...
# Videos: <out>/<suite>_s<seed>/cases/<case>/media/rollout.mp4 (motor-load HUD included). Needs mujoco, torch, numpy, ffmpeg.
#
# PR #22 = branch backtester/version-3 at 4cca37f (the back-tester every number here was made with). Its generated
# terrains are gitignored, so this copies risk_fixes/eval/scenes/ into the checkout (it refuses to overwrite a different file).
# Default package: this PR's submission/ (final.pt + deploy.yaml). For PR #27, extract its final.pt from PR #27's
# head commit: mkdir pr27 && git show ffae78d:submission/final.pt > pr27/policy.pt && cp submission/deploy.yaml pr27/
set -eu
X=$(cd "$1" && pwd); OUT=$(mkdir -p "$2" && cd "$2" && pwd); shift 2
E=$(cd "$(dirname "$0")" && pwd); REPO=$(cd "$E/../.." && pwd)
PKG=${PKG:-$REPO/submission}; POLICY=$PKG/policy.pt; [ -f "$POLICY" ] || POLICY=$PKG/final.pt
SEED=${SEED:-42}; PY=${PYTHON:-python}

XM=$X/xterra_loco/mjlab/assets/dhav1w/xmls
for f in "$E"/scenes/*.xml; do
  t=$XM/$(basename "$f")
  if [ ! -e "$t" ]; then cp "$f" "$t"; elif ! cmp -s "$f" "$t"; then echo "different $t already exists; stop"; exit 1; fi
done

REAL="--action-delay-s 0.005 --wheel-action-delay-s 0.005 --attitude-estimator mahony \
--sensor-noise-json $X/backtester/examples/sensors_hardware.json --fall-rule either"
HARD="--action-delay-s 0.010 --wheel-action-delay-s 0.010 --obs-delay-s 0.005 --attitude-estimator mahony --mahony-kp 1.0 \
--sensor-noise-json $X/backtester/examples/sensors_hardware.json --fall-rule either"
for su in ${*:-risk risk_real}; do
  case $su in
    risk)      S=$E/suites/risk.json; F="--video";;
    risk_real) S=$E/suites/risk.json; F="--video $REAL";;
    real)      S=$REPO/motor_curve_sprint/eval/suites/real.json; F=$REAL;;
    hard)      S=$REPO/motor_curve_sprint/eval/suites/real.json; F=$HARD;;
    ideal)     S=$REPO/motor_curve_sprint/eval/suites/real.json; F="";;
    *) echo "unknown suite $su"; exit 1;;
  esac
  [ -n "${VIDEO:-}" ] && F="$F --video"   # VIDEO=1: videos for the 21-case suites too
  r=$OUT/${su}_s$SEED; mkdir -p "$OUT/scans"
  (cd "$X" && PYTHONPATH=$X $PY -m backtester --policy "$POLICY" --deploy-cfg "$PKG/deploy.yaml" --suite "$S" \
    --mode nominal --seed "$SEED" --physics organisers --workers "${WORKERS:-4}" --analyze-decim 10 $F --out "$r") \
    > "$r.log" 2>&1 || { echo "$su failed, see $r.log"; continue; }
  echo "[$su] $r/summary.csv"
  case $su in risk*)   # risk table: roll / pitch / one-wheel time / hip / knee speed / clip / drift per case
    PR22=$X $PY -I "$E/risk_report.py" "$r" > "$OUT/scans/${su}_s$SEED.txt" 2>&1 || true   # as in eval/risk_film/
    PR22=$X $PY -I "$E/risk_report.py" --table "$r" || echo "[$su] risk table failed" ;;
  esac
done
