#!/bin/bash
# Component ablations of speed bands v6 (PR #52) on the realism back-tester's 21-case suite (S21).
# usage: abl_run.sh <variants.tsv> <real|hard> <seed> [names...]   (names: subset of the tsv; default all)
# Builds each variant with policy/build.py --variant, runs realism_backtest/scripts/run_realism.sh, extracts the
# summary with abl_extract.py, then deletes the per-case raw output (cases/) to save space.
set -u
V6=${V6:?set V6 to a checkout of speed-bands/version-6 @ c131e36}
W=${ABL_WORK:-$PWD/abl_work}
SUM=${ABL_OUT:-$W/summaries}
HERE=$(cd "$(dirname "$0")" && pwd)
export REPO_ROOT=$V6   # put an env with torch + mujoco first on PATH
tsv=$1 preset=$2 seed=$3; shift 3
mkdir -p $W/policies $W/results $W/logs $SUM
while IFS=$'\t' read -r name var; do
  [ -z "$name" ] && continue
  if [ $# -gt 0 ] && ! printf '%s\n' "$@" | grep -qx "$name"; then continue; fi
  tag=${name}__${preset}_s${seed}
  [ -f $SUM/$tag.json ] && { echo "$(date +%T) skip $tag (done)" >> $W/run.log; continue; }
  if [ ! -f $W/policies/$name/final.pt ]; then
    echo "$(date +%T) build $name $var" >> $W/run.log
    (cd $V6 && python -I policy/build.py $W/policies/$name --variant "$var" --check submission/final.pt) > $W/logs/build_$name.log 2>&1
    echo "$var" > $W/policies/$name/variant.json
  fi
  echo "$(date +%T) start $tag" >> $W/run.log
  rm -rf $W/results/$tag
  (cd $V6 && bash realism_backtest/scripts/run_realism.sh $W/policies/$name $preset $seed real $W/results/$tag --workers 6) > $W/logs/$tag.log 2>&1
  rc=$?
  echo "$(date +%T) done $tag rc=$rc" >> $W/run.log
  if python -I $HERE/abl_extract.py $W/results/$tag $SUM/$tag.json "$var" >> $W/logs/$tag.log 2>&1; then
    rm -rf $W/results/$tag/cases
  else
    echo "$(date +%T) extract FAILED $tag (raw kept)" >> $W/run.log
  fi
done < "$tsv"
echo "$(date +%T) all done" >> $W/run.log
