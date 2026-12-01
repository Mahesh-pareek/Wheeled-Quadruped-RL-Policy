#!/bin/bash
# Re-run gallop chain stages 14-17 (the PR #44 / speed bands v5 gallop) with the Intrinsic Dynamics Head on.
# Run from the repo root inside the training container:
#
#   bash scripts/chain/idh_stages.sh [first stage=14] [last stage=17]       full run, 4096 envs
#   SMOKE=1 bash scripts/chain/idh_stages.sh                               5 iterations per stage, 512 envs
#   IDH=0 ...                                                              same stages without IDH (config check)
#
# Each stage uses its own STAGE.md's "Exact knobs" line (driver it17_a, last value wins), its iteration count and
# pick, and starts from the previous IDH stage's pick; stage 14 starts from stage 13's model_2400.pt, like v5's.
# The only additions: XT_IDH=1 XT_IDH_RHO=0.02 (iterations/idh.py) and XT_QUIET_OVERFLOW=1 (no overflow printout).
# Output: gallop_chain/idh_stages/<stage folder>/model_<pick>.pt and params/ (the run's params folder).
set -euo pipefail
main() {
FIRST=${1:-14} LAST=${2:-17}
SMOKE=${SMOKE:-0} IDH=${IDH:-1} DEV=${DEV:-cuda:0}
ENVS=4096; [ "$SMOKE" = 1 ] && ENVS=${SMOKE_ENVS:-512}
declare -A DIR=([14]=14_euler_yaw_rate_heading [15]=15_speed_terms [16]=16_mahony_tilt [17]=17_tracking_knee_floor_exported_gallop)
declare -A ITERS=([14]=1201 [15]=601 [16]=601 [17]=601)
SUF=""; [ "$SMOKE" = 1 ] && SUF=_smoke; [ "$IDH" = 1 ] || SUF="${SUF}_noidh"; SUF="${SUF}${RUN_ID:+_$RUN_ID}"
OUTROOT=gallop_chain/idh_stages$SUF
PREV=gallop_chain/stages/13_pushes_1p6_exported_gallop/model_2400.pt
if [ "$FIRST" -gt 14 ]; then p=$((FIRST - 1)); PREV=$(ls $OUTROOT/${DIR[$p]}/model_*.pt | head -1); fi
for s in $(seq "$FIRST" "$LAST"); do
  src=gallop_chain/stages/${DIR[$s]}
  knobs=$(awk '/Exact knobs/{f=1} f&&/^```$/{n++; next} f&&n==1{print; exit}' "$src/STAGE.md")
  [ -n "$knobs" ] || { echo "[idh] no knob line in $src/STAGE.md"; exit 1; }
  extra=$(echo "$knobs" | tr ' ' '\n' | grep -v '^XT16_ANCHOR_CKPT=' | paste -sd+ -)
  it=${ITERS[$s]}; [ "$SMOKE" = 1 ] && it=${SMOKE_ITERS:-5}
  tag=IDHV5_${s}${SUF}; out=$OUTROOT/${DIR[$s]}
  echo "[idh] stage $s (${DIR[$s]}) parent=$PREV iters=$it envs=$ENVS idh=$IDH"
  env XT_IDH=$IDH XT_IDH_RHO=0.02 XT_QUIET_OVERFLOW=1 CHAIN_TAG=$tag EXTRA_KNOBS="$extra" \
      XT_PY_ENTRY="iterations/idh_run.py iterations/train.py" \
      bash scripts/chain/chain_stage.sh it17_a "$PREV" "$ENVS" "$DEV" "$it"
  run=$(cat logs/chain/$tag/it17_a.run)
  mkdir -p "$out"; cp logs/chain/$tag/it17_a.pt "$out/model_$((it - 1)).pt"; cp -R "$run/params" "$out/"
  echo "$run" > "$out/run.txt"
  PREV=$out/model_$((it - 1)).pt
  echo "[idh] stage $s done -> $PREV"
done
}
main "$@"
