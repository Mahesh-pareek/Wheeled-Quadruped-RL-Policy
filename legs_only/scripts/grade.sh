#!/usr/bin/env bash
# Grade ONE legs-only checkpoint against the problem statement's policy expectations,
# using only the SHARED evaluators (through the wheel-lock shim).
#
#   legs_only/scripts/grade.sh <tag> <run_dir_name> <model_N>
#
# Output: legs_only/eval/grade_<tag>/
#   flat/        forward 0..6 m/s                      (PS 1 speed, PS 2 CoT, PS 6 yaw at speed)
#   track/       lateral +-0.5/1.0, yaw +-0.5/1.0      (PS 3 low-speed lateral / yaw tracking)
#   uneven/      forward 0..2.5 m/s on the bump field  (PS: flat + uneven terrain)
#   payload/     forward 0,2,4 m/s with 10 kg on top   (PS 7 payload >= 10 kg)
#   push/        250 N lateral for 0.1 s at 3 m/s      (PS 4 minor disturbances, op. cond. 3)
#   analyze/     --analyze at 4 m/s                    (PS 4/5 + the repo's PASS/WARN/FAIL)
set -uo pipefail
TAG="${1:?tag}"; RUN="${2:?run dir}"; MODEL="${3:?model_N}"
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
CK="$REPO/legs_only/ckpt_local/$RUN/$MODEL.pt"
OUT="$REPO/legs_only/eval/grade_$TAG"
SH="$REPO/legs_only/scripts/python-locked"
SCENE="$REPO/xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml"
export REAL_PY="${REAL_PY:-$REPO/.venv/bin/python}" PYTHONDONTWRITEBYTECODE=1
cd "$REPO"
SZ=$(stat -c %s "$CK" 2>/dev/null || echo 0)
[ "$SZ" = "8756149" ] || { echo "[$TAG] ABORT: $CK is $SZ bytes"; exit 1; }
rm -rf "$OUT"
EV="$SH scripts/eval_policy_dhav1w.py --policy $CK"

echo "[$TAG] 1/6 flat forward";   $EV --terrain flat --axes forward --vx 0.0 1.0 2.0 3.0 4.0 5.0 6.0 --duration 8 --transient 2.5 --out "$OUT/flat"    2>&1 | grep -E "wheel-lock|runs done|Error|Traceback"
echo "[$TAG] 2/6 lateral + yaw"; $EV --terrain flat --axes lateral yaw --vy -1.0 -0.5 0.5 1.0 --wz -1.0 -0.5 0.5 1.0 --duration 6 --transient 2.0 --out "$OUT/track" 2>&1 | grep -E "runs done|Error|Traceback"
echo "[$TAG] 3/6 uneven";        $EV --terrain uneven --axes forward --vx 0.0 0.5 1.0 1.5 2.0 2.5 --duration 6 --transient 2.0 --out "$OUT/uneven"       2>&1 | grep -E "runs done|Error|Traceback"
echo "[$TAG] 4/6 payload 10 kg"; $EV --terrain flat --axes forward --vx 0.0 2.0 4.0 --payload-kg 10 --payload-com-z 0.10 --duration 8 --transient 2.5 --out "$OUT/payload" 2>&1 | grep -E "runs done|Error|Traceback"
echo "[$TAG] 5/6 push 250 N";    $SH scripts/sim2sim_mujoco_dhav1w.py -m "$SCENE" -p "$CK" --cmd-vel 3.0 0 0 --duration 8 \
      --push-force-n 250 --push-dir 0 1 0 --push-start-s 4.0 --push-dur-s 0.1 --analyze --analyze-dir "$OUT/push" 2>&1 | grep -E "Analysis written|Error|Traceback|fell|FALL"
echo "[$TAG] 6/6 analyze 4 m/s"; $SH scripts/sim2sim_mujoco_dhav1w.py -m "$SCENE" -p "$CK" --cmd-vel 4.0 0 0 --duration 8 \
      --analyze --analyze-dir "$OUT/analyze" 2>&1 | grep -E "Analysis written|Error|Traceback"
echo "[$TAG] DONE -> $OUT"
