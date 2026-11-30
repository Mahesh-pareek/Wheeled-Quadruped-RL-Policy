#!/bin/bash
# One stage of one arm on one net, in its training tree (scripts/stability/build_trees.py).
#
#   STAB_ROOT=<bundle> bash stage.sh <arm> <net> <S14|S15|S16> [smoke] [device]
#
# <bundle> holds trees/{gallop,slow,stride}, ck/<net>_start.pt (the four start checkpoints) and gets out/<arm>/<net>/.
# S14 starts from ck/<net>_start.pt, S15 from out/<arm>/<net>/S14.pt, S16 from S15.pt. Output: out/<arm>/<net>/<stage>.pt
# (the stage's last checkpoint) and <stage>.params/ (its run's agent/env/deploy yaml), plus <stage>.knobs (what ran).
# smoke: 30 iterations at 512 envs (256 for robust), its own tags, never mixed with a real run.
# Submitting the same stage again resumes it (the drivers resume their own run by tag).
set -euo pipefail
main() {
ARM=$1 NET=$2 STG=$3 MODE=${4:-run} DEV=${5:-cuda:0}
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$HERE/arms.sh"
ROOT=${STAB_ROOT:?set STAB_ROOT to the bundle folder}
TREE=$ROOT/trees/$(tree_of "$NET")
SUF=""; ITERS=$(iters_of "$NET" "$STG"); ENVS=$(envs_of "$NET")
if [ "$MODE" = smoke ]; then
  SUF=_smoke; ITERS=${STAB_SMOKE_ITERS:-30}; ENVS=${STAB_SMOKE_ENVS:-512}; [ "$NET" = robust ] && ENVS=${STAB_SMOKE_ENVS:-256}
fi
OUT=$ROOT/out$SUF/$ARM/$NET; mkdir -p "$OUT"
case "$STG" in S14) PREV=$ROOT/ck/${NET}_start.pt ;; S15) PREV=$OUT/S14.pt ;; S16) PREV=$OUT/S15.pt ;; *) echo "stage $STG?"; exit 1 ;; esac
[ -f "$PREV" ] || { echo "[stab-stage] missing parent $PREV"; exit 1; }
[ -f "$OUT/$STG.pt" ] && { echo "[stab-stage] $OUT/$STG.pt exists, nothing to do"; exit 0; }
TAG=st${SUF}_${ARM}_${NET}_${STG}
read -r -a KV <<< "$(arm_knobs "$ARM" "$NET" "$STG")"
ENVV=() EXTRA=""
for kv in "${KV[@]}"; do case "$kv" in +*) EXTRA="$EXTRA$kv" ;; *) ENVV+=("$kv") ;; esac; done
cd "$TREE"
export PYTHONPATH=$PWD DHAV_REPO=$PWD
echo "[stab-stage] arm=$ARM net=$NET stage=$STG mode=$MODE iters=$ITERS envs=$ENVS parent=$PREV"
echo "[stab-stage] arm knobs: ${ENVV[*]:-} extra: ${EXTRA:-}"
{ echo "arm=$ARM net=$NET stage=$STG iters=$ITERS envs=$ENVS parent=$PREV"; echo "env: ${ENVV[*]:-}"; echo "extra: $EXTRA"; } > "$OUT/$STG.knobs"
case "$NET" in
  gallop)
    BASE=(HARD=1 ZERO_WHEELS=1 GALLOP=1 MOTOR=1 CLEAR_KNOBS=XTC_W=-1.0 XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0
          XTY_VSCALE=1.0:7.0:0.1 XTY_STOCK_STRAIGHT=1)
    BX="XTS=1+XTS_W_BAND=0+XTG_LAT=1+XT_W_HEADING=-4.0+XT10_X_MAX=8.5+XT_SPEED_X_START=8.5+XTM_W_CALFV=0+XTM_W_SAT=0+XT16_ANCHOR_W=0+XT_DT=0.0025+XT_PUSH_XY=1.6"
    env "${BASE[@]}" ${ENVV[@]+"${ENVV[@]}"} CHAIN_TAG=$TAG EXTRA_KNOBS="$BX$EXTRA" \
      XT_PY_ENTRY="iterations/stability/run.py iterations/train.py" \
      bash scripts/chain/chain_stage.sh it17_a "$PREV" "$ENVS" "$DEV" "$ITERS"
    cp "logs/chain/$TAG/it17_a.pt" "$OUT/$STG.pt"; RUN=$(cat "logs/chain/$TAG/it17_a.run") ;;
  slow)
    BASE=(XTY_W=1.5 XTY_ENVS=0.2 XTY_VSCALE=1.0:7.0:0.1 XTY_STOCK_STRAIGHT=1)
    env "${BASE[@]}" ${ENVV[@]+"${ENVV[@]}"} CHAIN_TAG=$TAG EXTRA_KNOBS="${EXTRA#+}" \
      XT_PY_ENTRY="iterations/stability/run.py iterations/train.py" \
      bash scripts/chain/chain_stage.sh spike_push "$PREV" "$ENVS" "$DEV" "$ITERS"
    cp "logs/chain/$TAG/spike_push.pt" "$OUT/$STG.pt"; RUN=$(cat "logs/chain/$TAG/spike_push.run") ;;
  sprint|robust)
    # Stride's runner needs the warm start inside the tree
    mkdir -p warm/stab; W=warm/stab/${TAG}_parent.pt; [ -f "$W" ] || cp "$PREV" "$W"
    ANCHOR=0.02; SAVE=25; [ "$NET" = robust ] && SAVE=50
    env ${ENVV[@]+"${ENVV[@]}"} SG_TAG=$TAG SG_WARM=$W SG_REC=$NET STRIDE_ANCHOR=$ANCHOR STRIDE_SAVE_INTERVAL=$SAVE \
      STAB_WRAP=iterations/stability/run.py bash gate_stage.sh warm "$ITERS" "$ENVS" "$DEV"
    RUN=$(ls -1d logs/him_rsl_rl/mjlab/stride_control/*_"${TAG}"_warm | tail -1)
    LAST=$(ls -1 "$RUN"/model_*.pt | grep -E 'model_[0-9]+\.pt$' | sed -E 's/.*model_([0-9]+)\.pt/\1 &/' | sort -n | tail -1 | cut -d' ' -f2)
    cp "$LAST" "$OUT/$STG.pt" ;;
esac
mkdir -p "$OUT/$STG.params"; cp "$TREE/$RUN"/params/*.yaml "$OUT/$STG.params/" 2>/dev/null || cp "$RUN"/params/*.yaml "$OUT/$STG.params/"
echo "$TREE/$RUN" > "$OUT/$STG.run"
echo "[stab-stage] DONE $ARM $NET $STG -> $OUT/$STG.pt"
}
main "$@"
