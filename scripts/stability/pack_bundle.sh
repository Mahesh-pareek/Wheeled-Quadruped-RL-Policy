#!/bin/bash
# Assemble the cluster bundle on the Mac (the cluster has no git and no tar on the login node):
#
#   PY=<python with torch> bash scripts/stability/pack_bundle.sh <bundle_dir> <checkout of main>
#
# <bundle_dir>/trees/{gallop,slow,stride}   build_trees.py
#             ck/<net>_start.pt              the four start checkpoints, exactly as stored in #37 (sha256 printed)
#             policy/ submission/deploy.yaml #37's tree, for export.sh
#             scripts/stability/             stage.sh, arms.sh, job.pbs, launch.sh, container.sh, export.sh
# Then copy it with rsync into your own work folder on the cluster (nothing else is touched there).
set -euo pipefail
REPO=$(cd "$(dirname "$0")/../.." && pwd)
B=$1 MAIN=$2
[ -e "$B" ] && { echo "$B exists; pick a new folder (nothing is deleted)"; exit 1; }
mkdir -p "$B/ck" "$B/submission" "$B/scripts"
python3 "$REPO/scripts/stability/build_trees.py" "$B/trees" --main "$MAIN"
cd "$REPO"
git show HEAD:submission/final_weights.pt > "$B/ck/gallop_start.pt"
git show HEAD:outer_policy_training/slow_net_sideways/07_pushes_1p6_exported_slow_calm/model_600.pt > "$B/ck/slow_start.pt"
git show HEAD:outer_policy_training/gallop_sprint/02_sprint_longer_calf_free_exported_stride_sprint/model_1999.pt > "$B/ck/sprint_start.pt"
mkdir -p "$B/policy"; git archive HEAD policy | tar -x -C "$B"          # tar runs here, on the Mac
cp submission/deploy.yaml "$B/submission/"
"${PY:-python3}" -I scripts/stability/robust_ckpt.py "$B/policy/nets/stride_robust.pt" "$B/ck/sprint_start.pt" "$B/ck/robust_start.pt" \
  || { echo "robust_ckpt needs torch: run it with the project venv"; exit 1; }
cp -R scripts/stability "$B/scripts/stability"
shasum -a 256 "$B"/ck/*.pt
echo "expected: gallop fd636ec7... (submission/final_weights.pt), slow 1f26f086... (07 STAGE.md), sprint 33bbee6b... (02 STAGE.md)"
du -sh "$B"
