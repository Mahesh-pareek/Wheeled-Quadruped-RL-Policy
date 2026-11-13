#!/bin/bash
# PR #14 vs PR #17 under DriveLab realism options. usage: X=<PR #19 checkout> dl_eval.sh <tag>=<final.pt> ...
set -u; unset PYTHONPATH
S=$(cd "$(dirname "$0")" && pwd); X=$(cd "${X:?set X to a drivelab/version-1 checkout}" && pwd); PY=${PY:-python}
O=$S/runs; mkdir -p $O
run() {  # <tag> <policy> <label> <args...>
  local tag=$1 pol=$2 label=$3; shift 3
  local d=$O/$tag/$label; [ -f $d.done ] && return; mkdir -p $O/$tag
  (cd $X && $PY drivelab/backtest.py "$@" --policy $pol --out $O/$tag/$label > $d.log 2>&1); echo "[$(date +%T)] $tag $label rc $?"
  find $O/$tag/$label -name timeseries.csv -delete; touch $d.done
}
for a in "$@"; do
  t=${a%%=*}; p=${a#*=}
  for v in "ideal:" "realistic:--profile realistic" "delay5:--delay-ms 5" "delay10:--delay-ms 10" "delay20:--delay-ms 20" \
           "imu1:--imu-tau 1" "imu03:--imu-tau 0.3" "gbias01:--gyro-bias 0 0 0.01" "gbias03:--gyro-bias 0 0 0.03" \
           "coast:--overspeed coast" "osclamp:--overspeed clamp" "tclamp:--target-clamp" "implicit:--integrator implicitfast"; do
    run $t $p flat_${v%%:*} sprint --world flat --label ${v%%:*} ${v#*:}
  done
  for v in "ideal:" "realistic:--profile realistic"; do
    run $t $p field_${v%%:*} sprint --world w19 --label ${v%%:*} ${v#*:}
    run $t $p flat5kg_${v%%:*} sprint --world flat --payload 5 --label ${v%%:*} ${v#*:}
    run $t $p push250_${v%%:*} push --world flat --push-n 250 --label ${v%%:*} ${v#*:}
  done
done
echo DL_EVAL_DONE
