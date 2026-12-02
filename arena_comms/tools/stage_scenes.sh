#!/bin/bash
# Copy the scenes the arena levels use next to a symlink of the robot model, so every <include file="dhav1w.xml">
# resolves. Needs ARENA_REPO = a checkout of PR #44 or #50 (it has realism_backtest/ and outer_policy_training/).
set -euo pipefail
R=${ARENA_REPO:?set ARENA_REPO to a PR #44/#50 checkout}
D=$R/arena_comms/work/scenes/xmls; mkdir -p "$D"
ln -sfn "$R/xterra_loco/mjlab/assets/dhav1w/meshes" "$R/arena_comms/work/scenes/meshes"
ln -sf "$R/xterra_loco/mjlab/assets/dhav1w/xmls/dhav1w.xml" "$D/dhav1w.xml"
X=$R/outer_policy_training/xterra_loco/mjlab/assets/dhav1w/xmls
cp "$R/xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml" "$X/scene_drop.xml" "$X/scene_competition_slope_up_20.xml" \
   "$R/realism_backtest/scenes/scene_adv_curb_10cm.xml" "$R/realism_backtest/scenes/scene_adv_root_6cm.xml" \
   "$R/realism_backtest/scenes/scene_stride_it30v2_rubble0.08.xml" "$D/"
echo "staged scenes in $D"
