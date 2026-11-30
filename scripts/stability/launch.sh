#!/bin/bash
# The stability arms on the PBS cluster. Login node: qsub / qstat / tail / grep only (no python, no git, no tar).
#
#   XT_PBS_PROJECT=<project> XT_BUNDLE=<container bundle> bash launch.sh smoke [arms] [-- nets]   # debug queue
#   XT_PBS_PROJECT=<project> XT_BUNDLE=<container bundle> bash launch.sh run   [arms] [-- nets]   # standard queue
#   bash launch.sh status
#
# Default: every arm (arms.sh ARMS) on every net, gallop and sprint first. One job per arm x net runs its three stages.
# A job that is queued, running or finished is not submitted again, so `launch.sh run` can be called again to top up
# after a walltime kill or when the queue cap (STAB_MAX_QUEUED, default 80) let only part through.
# WT_<net> sets a net's walltime (default gallop 48:00:00, others 24:00:00; set from the smoke jobs' stage times).
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); B=$(cd "$HERE/../.." && pwd)
source "$HERE/arms.sh"
LOGS="$B/run/pbs_logs"; mkdir -p "$LOGS"
cmd=${1:-status}; shift || true
arms=""; nets=""; sel=arms
for a in "$@"; do [ "$a" = -- ] && { sel=nets; continue; }; [ $sel = arms ] && arms="$arms $a" || nets="$nets $a"; done
arms=${arms:-$ARMS}; nets=${nets:-"gallop sprint slow robust"}
# qstat -u cannot be combined with -f on our PBS (prints nothing), so list our job ids with qselect first
names() { local ids; ids=$(qselect -u "$USER" 2>/dev/null); [ -n "$ids" ] && qstat -f $ids 2>/dev/null | sed -n 's/^ *Job_Name = //p'; true; }
queued() { names | grep -c "^stab-" || true; }
inq() { names | grep -qx "$1"; }
case "$cmd" in
  smoke|run)
    PROJECT="${XT_PBS_PROJECT:?set XT_PBS_PROJECT}"; : "${XT_BUNDLE:?set XT_BUNDLE}"
    max=${STAB_MAX_QUEUED:-80}; n=$(queued); sub=0
    suf=""; [ "$cmd" = smoke ] && suf=_smoke
    for net in $nets; do for arm in $arms; do
      name="stab-${arm}-${net}${cmd:0:1}"
      [ -f "$B/out$suf/$arm/$net/S16.pt" ] && continue
      inq "$name" && continue
      [ "$n" -ge "$max" ] && { echo "queue cap $max reached; run again later to submit the rest"; break 2; }
      if [ "$cmd" = smoke ]; then q=debug; wt=00:29:00; else q=standard; v="WT_$net"; wt=${!v:-$([ $net = gallop ] && echo 48:00:00 || echo 24:00:00)}; fi
      id=$(qsub -P "$PROJECT" -q "$q" -l walltime="$wt" -N "$name" -o "$LOGS/${arm}_${net}_$cmd.out" -j oe \
        -v "STAB_BUNDLE=$B,XT_BUNDLE=$XT_BUNDLE,ARM=$arm,NET=$net,MODE=$cmd${XT_SIF:+,XT_SIF=$XT_SIF}" "$HERE/job.pbs")
      echo "$cmd $arm $net: $id"; n=$((n + 1)); sub=$((sub + 1))
    done; done
    echo "submitted $sub" ;;
  status)
    qstat -u "$USER" 2>/dev/null | tail -n +4 || true
    for f in "$LOGS"/*.out; do [ -f "$f" ] && printf "%-34s %s\n" "$(basename "$f")" \
      "$(grep -E '^\[stab-stage\] DONE|^\[job\] S1[456] took|Learning iteration|^\[job\].*exit' "$f" | tail -1)"; done ;;
  *) echo "usage: launch.sh smoke|run [arms] [-- nets] | status"; exit 1 ;;
esac
