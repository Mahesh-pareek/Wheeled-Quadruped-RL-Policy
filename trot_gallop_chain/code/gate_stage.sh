#!/bin/bash
# Review-meet gate runs on the Stride stack (24 Nov): calm, smooth, safe-gap, VY-tracking gait.
#   bash gate_stage.sh <control|robust|scratch> <iters> <num_envs> <device>
#   control  fine-tune of Stride v3's nominal actor (drives below 7 m/s), warm/control_model_239.pt
#   robust   fine-tune of Stride v3's robust expert (drives from 7 m/s), warm/robust_model_100.pt
#   sprint   fine-tune of Stride v3's sprint expert, warm/sprint_model_400_folded.pt (build_candidate.py --sprint expects this)
#   recovery fine-tune of Stride v3's terrain-recovery expert, warm/recovery_model_200.pt
#   ft       fine-tune of checkpoint SG_WARM (27 Nov, gl fixes)
#   warm     fine-tune of checkpoint SG_WARM with Stride's own fine-tune PPO settings (no STRIDE_SCRATCH; 28 Nov, lineage-A
#            Stride): profile/anchor/speed cap from STRIDE_* in the environment, else the control recipe
#   scratch  new policy from random weights on the control recipe, speed cap STRIDE_SPEED_CAP (default here 5.0)
# Recipe = the expert's recorded campaign variables (warm/<expert>_experiment.json; scratch uses control's).
# GATE_* knobs (iterations/gate.py) and any STRIDE_* already in the environment win over the recipe.
set -euo pipefail
main() {
EXP=$1 ITERS=$2 ENVS=$3 DEV=$4
case "$EXP" in
  control) WARM=warm/control_model_239.pt REC=control ;;
  robust) WARM=warm/robust_model_100.pt REC=robust ;;
  sprint) WARM=${SG_WARM:-warm/sprint_model_400_folded.pt} REC=sprint ;;       # 28 Nov: Stride v3's sprint expert (folded warm start)
  recovery) WARM=${SG_WARM:-warm/recovery_model_200.pt} REC=recovery ;;        # 28 Nov: Stride v3's terrain-recovery expert
  scratch) WARM="" REC=control
           export STRIDE_SCRATCH=1 STRIDE_SPEED_CAP=${STRIDE_SPEED_CAP:-5.0} STRIDE_ANCHOR=${STRIDE_ANCHOR:-0} STRIDE_LR=${STRIDE_LR:-0.001} ;;
  locked)  WARM="" REC=control      # from random weights, wheels locked (STRIDE_WHEEL_ARMATURE, default 20)
           export STRIDE_SCRATCH=1 STRIDE_SPEED_CAP=${STRIDE_SPEED_CAP:-5.0} STRIDE_ANCHOR=${STRIDE_ANCHOR:-0} STRIDE_LR=${STRIDE_LR:-0.001} \
                  STRIDE_WHEEL_ARMATURE=${STRIDE_WHEEL_ARMATURE:-20} ;;
  free)    REC=control                # continues the newest checkpoint of this tag's locked run, wheels free
           WARM=$(ls -1 logs/him_rsl_rl/mjlab/stride_control/*_"${SG_TAG:-gate}"_locked/model_*.pt 2>/dev/null | sed -E 's/.*model_([0-9]+)\.pt/\1 &/' | sort -n | tail -1 | cut -d' ' -f2)
           [ -n "$WARM" ] || { echo "no locked checkpoint for tag ${SG_TAG:-gate}"; exit 1; }
           export STRIDE_SCRATCH=1 STRIDE_SPEED_CAP=${STRIDE_SPEED_CAP:-5.0} STRIDE_ANCHOR=${STRIDE_ANCHOR:-0} STRIDE_LR=${STRIDE_LR:-0.0003} ;;
  warm)    REC=${SG_REC:-control}     # recipe: control | robust | recovery | sprint (warm/<rec>_experiment.json)
           WARM=${SG_WARM:?set SG_WARM to the warm-start checkpoint} ;;
  ft)      REC=control                # 27 Nov: fine-tune of a finished checkpoint SG_WARM (e.g. gl free model_2999), wheels free
           WARM=${SG_WARM:?set SG_WARM to the checkpoint to fine-tune}
           export STRIDE_SCRATCH=1 STRIDE_SPEED_CAP=${STRIDE_SPEED_CAP:-5.0} STRIDE_ANCHOR=${STRIDE_ANCHOR:-0} STRIDE_LR=${STRIDE_LR:-0.0003} ;;
  *) echo "unknown run $EXP"; exit 1 ;;
esac
RECV=$(python - "$REC" <<'PY'
import json, sys
d = json.load(open(f"warm/{sys.argv[1]}_experiment.json"))["campaign_variables"]
skip = {"STRIDE_ITERATIONS", "STRIDE_ENVS", "STRIDE_SOURCE", "STRIDE_PARENT_STAGE", "STRIDE_TRIAGE", "STRIDE_MODE", "STRIDE_NAME"}
print(" ".join(f"{k}={v}" for k, v in sorted(d.items()) if k not in skip))
PY
)
KN=""
for kv in $RECV; do k=${kv%%=*}; case "$k" in STRIDE_ANCHOR|STRIDE_SAVE_INTERVAL) continue ;; esac; [ -n "${!k:-}" ] || KN="$KN $kv"; done
KN="$KN STRIDE_ANCHOR=${STRIDE_ANCHOR:-0.005} STRIDE_SAVE_INTERVAL=${STRIDE_SAVE_INTERVAL:-50}"
for v in $(env | grep -oE '^(STRIDE|GATE)_[A-Z_0-9]+' || true); do case " $KN " in *" $v="*) ;; *) KN="$KN $v=${!v}" ;; esac; done
SIMDT=$(echo "$KN" | grep -oE 'STRIDE_SIM_DT=[^ ]+' | cut -d= -f2); DEC=$(echo "$KN" | grep -oE 'STRIDE_DECIMATION=[^ ]+' | cut -d= -f2)
RUN="${SG_TAG:-gate}_${EXP}"
echo "[gate] $EXP warm=${WARM:-none} iters=$ITERS envs=$ENVS dev=$DEV sim_dt=${SIMDT:-0.005} decimation=${DEC:-4}"
echo "[gate] knobs:$KN"
START=""; [ -n "$WARM" ] && START="--warm_start $WARM"
last=$(ls -1 logs/him_rsl_rl/mjlab/stride_control/*_"$RUN"/model_*.pt 2>/dev/null | grep -E 'model_[0-9]+\.pt$' | sed -E 's/.*model_([0-9]+)\.pt/\1 &/' | sort -n | tail -1 | cut -d' ' -f2 || true)
if [ -n "$last" ]; then
  n=$(basename "$last" .pt); n=${n#model_}
  if [ "$n" -ge $((ITERS - 1)) ]; then echo "[gate] already at model_$n"; ITERS=0
  else START="--resume true --load_run $(basename "$(dirname "$last")") --checkpoint $(basename "$last")"; ITERS=$((ITERS - n))
       KN="$KN STRIDE_RESUMED=1"; echo "[gate] resuming $last"; fi
fi
if [ "$ITERS" -gt 0 ]; then
  env $KN python -u scripts/stride_control/train.py --task xTerra-StrideControl-Dhav1w-v1 $START \
    --num_envs "$ENVS" --max_iterations "$ITERS" --run_name "$RUN" --sim_dt "${SIMDT:-0.005}" \
    --decimation "${DEC:-4}" --headless --logger tensorboard --device "$DEV"
fi
echo "[gate] DONE $EXP -> $(ls -1d logs/him_rsl_rl/mjlab/stride_control/*_"$RUN" | tail -1)"
}
main "$@"
exit $?
