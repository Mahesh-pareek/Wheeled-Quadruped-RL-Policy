#!/usr/bin/env bash
# Full headless evaluation of ONE legs-only checkpoint, through the SHARED evaluator.
#
#   legs_only/scripts/eval_full.sh <tag> <run_dir_name> [model_N]
#   e.g. legs_only/scripts/eval_full.sh v5lim 2026-11-04_13-53-18_legs_v5lim
#
# Three passes, results in legs_only/eval/final_<tag>/ :
#   1. flat sweep      scripts/eval_hs_dhav1w.sh   forward 0..6 m/s, 8 s each
#   2. uneven sweep    scripts/eval_policy_dhav1w.py   forward 0..2.5 m/s, 6 s each
#   3. --analyze       scripts/sim2sim_mujoco_dhav1w.py at 4 m/s (self-contact, actuator
#                      saturation, joint-stop margin)
#
# Every pass runs through scripts/python-locked so the wheel armature the policy trained
# with (read from its own params/env.yaml) is reproduced; see wheel_lock.py.
# Headless on purpose: a viewer run stops as soon as its window is closed.
set -uo pipefail

TAG="${1:?usage: eval_full.sh <tag> <run_dir_name> [model_N]}"
RUN="${2:?usage: eval_full.sh <tag> <run_dir_name> [model_N]}"
MODEL="${3:-model_3999}"

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"      # repo root
CK="$REPO/legs_only/ckpt_local/$RUN/$MODEL.pt"
OUT="$REPO/legs_only/eval/final_$TAG"
SHIM="$REPO/legs_only/scripts/python-locked"
export REAL_PY="${REAL_PY:-$REPO/.venv/bin/python}" PYTHONDONTWRITEBYTECODE=1
cd "$REPO"

# A truncated download evaluates "successfully" and reports wrong numbers, so refuse it.
# Every checkpoint of this network is the same size.
SZ=$(stat -c %s "$CK" 2>/dev/null || echo 0)
[ "$SZ" = "8756149" ] || { echo "[$TAG] ABORT: $CK is $SZ bytes, expected 8756149"; exit 1; }
[ -f "$(dirname "$CK")/params/env.yaml" ] || { echo "[$TAG] ABORT: no params/env.yaml next to the checkpoint"; exit 1; }

rm -rf "$OUT"

echo "[$TAG] pass 1: flat, forward 0..6 m/s"
PY=$SHIM OUT=$OUT scripts/eval_hs_dhav1w.sh "$CK" --axes forward \
  --vx 0.0 1.0 2.0 3.0 4.0 5.0 6.0 --duration 8 2>&1 \
  | grep -E "wheel-lock|runs done|ABORT|Error|Traceback"

echo "[$TAG] pass 2: uneven, forward 0..2.5 m/s"
"$SHIM" scripts/eval_policy_dhav1w.py --policy "$CK" --terrain uneven --axes forward \
  --vx 0.0 0.5 1.0 1.5 2.0 2.5 --duration 6 --transient 2.0 --out "$OUT/uneven" 2>&1 \
  | grep -E "wheel-lock|runs done|Error|Traceback"

echo "[$TAG] pass 3: --analyze at 4 m/s"
"$SHIM" scripts/sim2sim_mujoco_dhav1w.py \
  -m "$REPO/xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml" -p "$CK" \
  --cmd-vel 4.0 0 0 --duration 8 --analyze --analyze-dir "$OUT/analyze" 2>&1 \
  | grep -E "wheel-lock|Analysis written|Error|Traceback"

echo "[$TAG] DONE -> $OUT"
