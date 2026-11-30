#!/bin/bash
# Login node: submit what fits under the PBS per-user cap, then print how many arm x net jobs are neither done nor in
# the queue. Meant to be called every 30 min from a machine with ssh access (it stops mattering once pending=0):
#   XT_PBS_PROJECT=<project> XT_BUNDLE=<container bundle> bash scripts/stability/topup.sh
cd "$(dirname "$0")/../.."
source scripts/stability/arms.sh
: "${XT_PBS_PROJECT:?set XT_PBS_PROJECT}" "${XT_BUNDLE:?set XT_BUNDLE}"
STAB_MAX_QUEUED=${STAB_MAX_QUEUED:-20} bash scripts/stability/launch.sh run 2>&1 | tail -4
IDS=$(qselect -u "$USER" 2>/dev/null); Q=""; [ -n "$IDS" ] && Q=$(qstat -f $IDS 2>/dev/null | sed -n 's/^ *Job_Name = //p')
p=0; r=0
for n in $NETS; do for a in $ARMS; do
  [ -f "out/$a/$n/S16.pt" ] && continue
  echo "$Q" | grep -qx "stab-$a-${n}r" && { r=$((r+1)); continue; }
  p=$((p+1))
done; done
echo "in_queue=$r"
echo "pending=$p"
