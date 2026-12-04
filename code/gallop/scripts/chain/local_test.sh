#!/bin/bash
# 2-iteration CPU smoke test of every chain stage, from the repo root:  bash scripts/chain/local_test.sh <first_ckpt> <tag>
set -u
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 DHAV_REPO=$PWD PYTHONPATH=$PWD CHAIN_TAG=local_$2
prev=$1
for s in it10_sfw it11_b it16_c it17_a; do
  bash scripts/chain/chain_stage.sh $s $prev 32 cpu 2 > local_$2_$s.log 2>&1 || { echo "FAIL $s"; tail -30 local_$2_$s.log; exit 1; }
  prev=logs/chain/local_$2/$s.pt; echo "ok $s"
done
