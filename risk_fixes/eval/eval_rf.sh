#!/bin/bash
# riskfix read-out, inside the container (cwd /workspace/xterra). Packages retrained actors into PR #27 (evals/pkgs/hwf_v1:
# ramp + clip + router, gate open) and back-tests them with PR #22's backtester at the organisers' physics.
#   eval_rf.sh "<tag>@<sprint run:N|->/<baseline run:N|-> ..."  (no "=" or ",": qsub -v splits on them) "<suite> ..." [seed]
# suites: real (realistic sensing), hard (10 ms delays + obs delay + Mahony kp 1), ideal (real suite, ideal sensing),
#         risk / risk_real (riskfix risk suite, ideal / realistic sensing). Never deletes; finished runs are skipped.
set -u
SEED=${3:-}
X=/workspace/xterra/pr22; D=/workspace/xterra/evals; L=/workspace/xterra/logs/him_rsl_rl/mjlab/stride_control
REAL="--action-delay-s 0.005 --wheel-action-delay-s 0.005 --attitude-estimator mahony \
--sensor-noise-json $X/backtester/examples/sensors_hardware.json --fall-rule either"
HARD="--action-delay-s 0.010 --wheel-action-delay-s 0.010 --obs-delay-s 0.005 --attitude-estimator mahony --mahony-kp 1.0 \
--sensor-noise-json $X/backtester/examples/sensors_hardware.json --fall-rule either"
ck() { ls $L/*_${1%%:*}/model_${1##*:}.pt | tail -1; }
for spec in $1; do
  tag=${spec%%@*}; r=${spec#*@}; s=${r%%/*}; b=${r##*/}; P=$D/pkgs/$tag
  if [ ! -f $P/policy.pt ]; then
    args=""; [ "$s" != - ] && args="$args --sprint $(ck $s)"; [ "$b" != - ] && args="$args --baseline $(ck $b)"
    python -I iterations/riskfix/swap.py $D/pkgs/hwf_v1 $P $args || { echo "[rf] $tag packaging failed"; continue; }
  fi
  for su in $2; do
    r=$D/runs/${tag}__$su${SEED:+_s$SEED}; [ -f $r/summary.csv ] && continue
    [ -e $r ] && r=$r.$(date +%H%M%S)
    F=""; SU=real
    case $su in real) F=$REAL;; hard) F=$HARD;; risk) SU=risk;; risk_real) SU=risk; F=$REAL;; esac
    (cd $X && PYTHONPATH=$X python -m backtester --policy $P/policy.pt --deploy-cfg $P/deploy.yaml \
      --suite $D/suites/$SU.json --mode nominal --seed ${SEED:-42} --physics organisers --workers ${WORKERS:-16} \
      --analyze-decim 10 $F --out $r) > $r.log 2>&1
    echo "[$(date +%T)] ${tag}__$su${SEED:+_s$SEED} rc $?"
  done
done
