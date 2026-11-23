#!/bin/bash
# Inside the container (cwd /workspace/xterra). Package checkpoints into PR #17 v3 with the sprint gate open, then
# back-test with PR #22's backtester at the organisers' physics. Never deletes; finished runs are skipped.
#   eval_inner2.sh "<item> ..." "<suite> ..."    item = <run>:<N> (training checkpoint), pkg:<name> (evals/pkgs/<name>)
#   or bs:<name>: <name> wrapped in a teammate's isolated torque backstop on the evaluator's motor curve (cap 1.0,
#   tools/backstop from a teammate's actnet iteration), so every leg request is one the weaker law can deliver.
#   or rp<A>:<name>: <name> behind the command ramp (tools/ramp.py: decel 3 m/s^2, accel A m/s^2 from rest; A=0 decel only).
# Suites: real (realistic sensing, 21 cases), look (ideal sensing, 9 cases from the 22 Nov notes),
#         look_p50 / real_p50 (the same with leg motors on the measured P50 curve, XT_ACT_LAW=p50).
set -u
SEED=${3:-}   # third argument: back-test seed (run.sh uses --cleanenv, so it cannot come from the environment)
X=/workspace/xterra/pr22; D=/workspace/xterra/evals
REAL="--action-delay-s 0.005 --wheel-action-delay-s 0.005 --attitude-estimator mahony \
--sensor-noise-json $X/backtester/examples/sensors_hardware.json --fall-rule either"
for item in $1; do
  case $item in
    pkg:*) tag=${item#pkg:}; P=$D/pkgs/$tag;;
    rp*:*) a=${item%%:*}; a=${a#rp}; src=${item#*:}; tag=rp${a}_$src; P=$D/pkgs/$tag
       [ -f $P/policy.pt ] || python -I tools/ramp.py $D/pkgs/$src $P --decel 3 --accel $a ;;
    bs:*) src=${item#bs:}; tag=bs_$src; P=$D/pkgs/$tag
       [ -f $P/policy.pt ] || python -I tools/backstop/export.py $D/pkgs/$src/policy.pt $D/pkgs/$src/deploy.yaml          tools/backstop/consts.json none 1.0 $P 1 && cp -n $D/pkgs/$src/agent.yaml $P/ ;;
    *) run=${item%%:*}; n=${item##*:}; tag=${run}_m$n; P=$D/pkgs/open_$tag
       if [ ! -f $P/policy.pt ]; then
         ck=$(ls /workspace/xterra/logs/him_rsl_rl/mjlab/stride_control/*_$run/model_$n.pt | tail -1)
         python tools/swap_sprint.py $D/pkgs/pr17_v3 $ck $D/pkgs/raw_$tag > /dev/null &&
         python - $D/pkgs/raw_$tag $P <<'PY'
import os, shutil, sys, torch
src, out = sys.argv[1], sys.argv[2]
m = torch.jit.load(f"{src}/policy.pt"); m.fast.m.threshold = 0.0; m.fast.m.recovery_confidence_threshold = 0.0
os.makedirs(out, exist_ok=True); torch.jit.save(m, f"{out}/policy.pt")
for f in ("deploy.yaml", "agent.yaml"): shutil.copy(f"{src}/{f}", out)
PY
       fi;;
  esac
  for su in $2; do
    r=$D/runs/${tag}__$su${SEED:+_s$SEED}; [ -f $r/summary.csv ] && continue
    [ -e $r ] && r=$r.$(date +%H%M%S)   # an unfinished earlier attempt stays as it is
    LAW=""; F=""; SU=$su
    case $su in ideal) SU=real;; real) F=$REAL;; real_p50) F=$REAL; SU=real; LAW=p50;; look_p50) SU=look; LAW=p50;; esac
    (cd $X && XT_ACT_LAW=$LAW PYTHONPATH=$X python -m backtester --policy $P/policy.pt --deploy-cfg $P/deploy.yaml \
      --suite $D/suites/$SU.json --mode nominal --seed ${SEED:-42} --physics organisers --workers ${WORKERS:-16} \
      --analyze-decim 10 $F --out $r) > $r.log 2>&1
    echo "[$(date +%T)] ${tag}__$su${SEED:+_s$SEED} rc $?"
  done
done
