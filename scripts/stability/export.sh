#!/bin/bash
# Export an arm's trained nets the way #37 exported each of them, check they have the shipped nets' exact tensors, and
# build the arm's final.pt: #37's tree (policy/) with those nets swapped in, nothing else changed.
#
#   STAB_ROOT=<bundle> bash export.sh <arm> [stage=S16] [smoke]
#
# Exports (each net's STAGE.md):
#   gallop  make_submission.py <ck> <params> --sym 0 --vx 8.5, hip_clamp 25        -> nets/gallop.pt (also Stride's nominal slot)
#   slow    make_submission.py <ck> <params> --sym 0 --vx 7.0, hip_clamp 25        -> nets/slow_calm.pt
#   sprint  stride export.py --symmetry 0.5 --tau-i 4, hip_clamp 25                 -> nets/stride_sprint.pt
#   robust  stride export.py --symmetry 0.5 --tau-i 20 --yaw-rate-blend 1.0          -> nets/stride_robust.pt (no clamp)
# A net the arm has no <stage>.pt for keeps #37's file. Output: out/<arm>/final_<stage>/final.pt + nets/ + exports/.
set -euo pipefail
ARM=$1 STG=${2:-S16} MODE=${3:-run}
ROOT=${STAB_ROOT:?}; SUF=""; [ "$MODE" = smoke ] && SUF=_smoke
A=$ROOT/out$SUF/$ARM; X=$A/exports_$STG; F=$A/final_$STG
[ -e "$F" ] && { echo "$F exists"; exit 1; }
mkdir -p "$X" "$F"
cp -R "$ROOT/policy" "$F/policy"; mkdir -p "$F/submission"; cp "$ROOT/submission/deploy.yaml" "$F/submission/"
PY=python
for net in gallop slow sprint robust; do
  ck=$A/$net/$STG.pt; par=$A/$net/$STG.params
  [ -f "$ck" ] || { echo "[export] $ARM $net: no $STG.pt, keeping #37's net"; continue; }
  case $net in
    gallop|slow)
      vx=8.5; dst=gallop.pt; [ $net = slow ] && { vx=7.0; dst=slow_calm.pt; }
      (cd "$ROOT/trees/$net" && $PY iterations/it10_heading/make_submission.py "$ck" "$par" "${net}_raw" --sym 0 --vx $vx --out_root "$X")
      $PY "$ROOT/policy/hip_clamp.py" "$X/${net}_raw" "$X/$net" 25 ;;
    sprint)
      dst=stride_sprint.pt
      (cd "$ROOT/trees/stride" && $PY scripts/stride_control/export.py "$ck" "$par" "$X/sprint_raw" --symmetry 0.5 --tau-i 4)
      $PY "$ROOT/policy/hip_clamp.py" "$X/sprint_raw" "$X/sprint" 25 ;;
    robust)
      dst=stride_robust.pt
      (cd "$ROOT/trees/stride" && $PY scripts/stride_control/export.py "$ck" "$par" "$X/robust" --symmetry 0.5 --tau-i 20 --yaw-rate-blend 1.0)
      mv "$X/robust/final.pt" "$X/robust/policy.pt" ;;
  esac
  cp "$X/$net/policy.pt" "$F/policy/nets/$dst"
  $PY - "$ROOT/policy/nets/$dst" "$F/policy/nets/$dst" <<'PY'
import sys, torch
a, b = torch.jit.load(sys.argv[1]), torch.jit.load(sys.argv[2])
sa, sb = a.state_dict(), b.state_dict()
assert set(sa) == set(sb), f"tensor names differ: {set(sa) ^ set(sb)}"
assert all(sa[k].shape == sb[k].shape for k in sa), "tensor shapes differ"
n = sum(v.numel() for v in sb.values())
print(f"[export] {sys.argv[2]}: same {len(sa)} tensors and shapes as #37's ({n:,} values)")
PY
done
(cd "$F" && $PY policy/build.py "$F")
echo "[export] $ARM $STG -> $F/final.pt"
