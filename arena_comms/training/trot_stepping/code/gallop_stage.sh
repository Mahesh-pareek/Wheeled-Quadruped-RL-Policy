#!/bin/bash
# stride-gallop: fine-tune one Stride v3 actor with the gallop terms (iterations/stride_control/gallop.py).
#   bash gallop_stage.sh <control|sprint> <iters> <num_envs> <device>
# Recipe = the expert's recorded campaign variables (warm/<expert>_experiment.json) with
#   warm start = the shipped expert checkpoint (warm/<expert>_model_N.pt)
#   STRIDE_GALLOP=1, STRIDE_W_PAIR / STRIDE_W_GALLOP   gallop weights (defaults 1.0 / 2.0)
#   STRIDE_ANCHOR                  pull towards the warm-start actor (default here 0.005, recipes used 0.02)
# Knob overrides: any STRIDE_* already in the environment wins over the recipe.
set -euo pipefail
main() {
EXP=$1 ITERS=$2 ENVS=$3 DEV=$4
case "$EXP" in
  control) WARM=warm/control_model_239.pt ;;        # cmd < 7 m/s
  sprint) WARM=warm/sprint_model_400_folded.pt ;;   # cmd >= 7; adapter output scale 0.98/1.06 folded in
  *) echo "unknown expert $EXP"; exit 1 ;;
esac
# recorded recipe -> KEY=VALUE list (skip bookkeeping keys)
REC=$(python - "$EXP" <<'EOF'
import json, sys
d = json.load(open(f"warm/{sys.argv[1]}_experiment.json"))["campaign_variables"]
skip = {"STRIDE_ITERATIONS", "STRIDE_ENVS", "STRIDE_SOURCE", "STRIDE_PARENT_STAGE", "STRIDE_TRIAGE", "STRIDE_MODE", "STRIDE_NAME"}
print(" ".join(f"{k}={v}" for k, v in sorted(d.items()) if k not in skip))
EOF
)
KN=""
for kv in $REC; do k=${kv%%=*}; case "$k" in STRIDE_ANCHOR|STRIDE_SAVE_INTERVAL) continue ;; esac; [ -n "${!k:-}" ] || KN="$KN $kv"; done
KN="$KN STRIDE_GALLOP=1 STRIDE_ANCHOR=${STRIDE_ANCHOR:-0.005} STRIDE_SAVE_INTERVAL=${STRIDE_SAVE_INTERVAL:-50}"
for v in $(env | grep -oE '^STRIDE_[A-Z_]+' || true); do case " $KN " in *" $v="*) ;; *) KN="$KN $v=${!v}" ;; esac; done
SIMDT=$(echo "$KN" | grep -oE 'STRIDE_SIM_DT=[^ ]+' | cut -d= -f2); DEC=$(echo "$KN" | grep -oE 'STRIDE_DECIMATION=[^ ]+' | cut -d= -f2)
RUN="${SG_TAG:-gallop}_${EXP}"
echo "[sg] $EXP warm=$WARM iters=$ITERS envs=$ENVS dev=$DEV sim_dt=${SIMDT:-0.005} decimation=${DEC:-4}"
echo "[sg] knobs:$KN"
START="--warm_start $WARM"
last=$(ls -1 logs/him_rsl_rl/mjlab/stride_control/*_"$RUN"/model_*.pt 2>/dev/null | grep -E 'model_[0-9]+\.pt$' | sed -E 's/.*model_([0-9]+)\.pt/\1 &/' | sort -n | tail -1 | cut -d' ' -f2 || true)
if [ -n "$last" ]; then
  n=$(basename "$last" .pt); n=${n#model_}
  if [ "$n" -ge $((ITERS - 1)) ]; then echo "[sg] already at model_$n"; ITERS=0
  else START="--resume true --load_run $(basename "$(dirname "$last")") --checkpoint $(basename "$last")"; ITERS=$((ITERS - n)); fi
fi
if [ "$ITERS" -gt 0 ]; then
  env $KN python -u scripts/stride_control/train.py --task xTerra-StrideControl-Dhav1w-v1 $START \
    --num_envs "$ENVS" --max_iterations "$ITERS" --run_name "$RUN" --sim_dt "${SIMDT:-0.005}" \
    --decimation "${DEC:-4}" --headless --logger tensorboard --device "$DEV"
fi
echo "[sg] DONE $EXP -> $(ls -1d logs/him_rsl_rl/mjlab/stride_control/*_"$RUN" | tail -1)"
}
main "$@"
exit $?
