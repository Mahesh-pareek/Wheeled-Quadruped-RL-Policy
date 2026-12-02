#!/bin/bash
# Export a gallop checkpoint the way stage 17 exported policy/nets/gallop.pt (gallop_chain/stages/17_*/STAGE.md):
#   bash scripts/chain/idh_export.sh <model.pt> <out gallop.pt>
# make_submission (stage 13's params, --sym 0 --vx 8.5) -> hip_clamp 25 -> euler_gallop 1.0 1.5 -> strip_debug.
set -euo pipefail
CK=$1 OUT=$2 W=$(mktemp -d)
python iterations/it10_heading/make_submission.py "$CK" gallop_chain/stages/13_pushes_1p6_exported_gallop/params \
  gallop --sym 0 --vx 8.5 --out_root "$W/sub"
python policy/hip_clamp.py "$W/sub/gallop" "$W/hc" 25
python policy/euler_gallop.py "$W/hc" "$W/eu" 1.0 1.5
python iterations/it10_heading/strip_debug.py "$W/eu/policy.pt" "$OUT"
echo "[idh_export] $CK -> $OUT"
