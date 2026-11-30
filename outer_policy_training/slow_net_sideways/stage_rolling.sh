#!/bin/bash
# Stages 08-11 of the sideways slow net (10 = policy/nets/slow_calm.pt, 11 = policy/nets/slow_shove.pt). Run from the root of the
# tree of slow_net/05_pushes_1p6_exported_slow_calm (bash slow_net/rebuild_tree.sh 05_pushes_1p6_exported_slow_calm <tree>),
# with these files added (see slow_net_sideways/README.md, "Code"):
#   iterations/side_track.py      = gallop_chain/sideways_retrain/side_track.py
#   iterations/posture_guard.py   = outer_policy_training/slow_net_sideways/posture_guard.py
#   git apply outer_policy_training/slow_net_sideways/rolling_hooks.patch   (hard_conditions.py and chain_stage.sh)
# and the parent checkpoints in logs/warm/.
#
# Stage 11 also needs outer_policy_training/slow_net_sideways/shove_hooks.patch (the XTH_SHOVE force-shove event).
#
#   bash stage_rolling.sh roll|tuck|roll4|shoves <envs> <device> [iters]
# roll: stage 07's model_600 (logs/warm/slowcalm_model_600.pt) + the spike_push stage it was trained with, forward
#       commands capped at 3 m/s, wheel-rolling terms on (no wheel off the ground, track the forward command), sideways
#       commands on 30 % of moving envs (a sideways command frees the wheels to step). 801 iterations, model_800 picked.
# tuck: roll's model_800 (logs/warm/roll800.pt) + the same recipe + the hip tuck-in penalty (hip side angle inward past
#       5 deg, only without a sideways command), weight -1.5. 401 iterations, model_400 picked.
# roll4: tuck's model_400 (logs/warm/tuck400.pt) + the tuck recipe with the forward cap and the rolling band raised from
#       3 to 4 m/s and rolling tracking -5, so the rolling net drives 3 m/s instead of the gallop. 601 iterations, model_600.
# shoves: roll4's model_600 (logs/warm/r4b600.pt) + the roll4 recipe + force shoves on the trunk (XTH_SHOVE 100-300 N,
#       every 2-4 s, held 0.1-0.2 s). 601 iterations, model_600 picked.
set -euo pipefail
STEP=$1 ENVS=$2 DEV=$3
SIDE="XTY_W=1.5 XTY_ENVS=0.3 XTY_STOCK_STRAIGHT=1 XTP_W_KNEE=-2.0 XTP_W_PITCH=-2.0 XTP_W_HFLOOR=-2.0"   # XTP_*: posture guard (no dive, knees off the ground)
CAP="LEGS_X_CEIL=3.0 XT10_X_MAX=3.0"
ROLL="XTY_W_ROLL=-2.0 XTY_W_ROLLTRK=-3.0 XTY_ROLL_VX=3.0 XTY_ROLL_VY_FREE=0.2"
case "$STEP" in
  roll) export $SIDE; HARD=1 CHAIN_TAG=roll_v1 CLEAR_KNOBS=XTC_W=-1.0 CHAIN_EXTRA="$CAP $ROLL" \
          bash scripts/chain/chain_stage.sh spike_push logs/warm/slowcalm_model_600.pt "$ENVS" "$DEV" "${4:-801}" ;;
  tuck) export $SIDE XTP_W_TUCK=-1.5 XTP_TUCK_DEG=5; HARD=1 CHAIN_TAG=tuckB_v1 CLEAR_KNOBS=XTC_W=-1.0 CHAIN_EXTRA="$CAP $ROLL" \
          bash scripts/chain/chain_stage.sh spike_push logs/warm/roll800.pt "$ENVS" "$DEV" "${4:-401}" ;;
  roll4) export $SIDE XTP_W_TUCK=-1.5 XTP_TUCK_DEG=5; HARD=1 CHAIN_TAG=r4b_v1 CLEAR_KNOBS=XTC_W=-1.0 \
          CHAIN_EXTRA="LEGS_X_CEIL=4.0 XT10_X_MAX=4.0 XTY_W_ROLL=-2.0 XTY_W_ROLLTRK=-5.0 XTY_ROLL_VX=4.0 XTY_ROLL_VY_FREE=0.2" \
          bash scripts/chain/chain_stage.sh spike_push logs/warm/tuck400.pt "$ENVS" "$DEV" "${4:-601}" ;;
  shoves) export $SIDE XTP_W_TUCK=-1.5 XTP_TUCK_DEG=5; HARD=1 CHAIN_TAG=ssA_v1 CLEAR_KNOBS=XTC_W=-1.0 \
          CHAIN_EXTRA="LEGS_X_CEIL=4.0 XT10_X_MAX=4.0 XTY_W_ROLL=-2.0 XTY_W_ROLLTRK=-5.0 XTY_ROLL_VX=4.0 XTY_ROLL_VY_FREE=0.2 XTH_SHOVE=100:300" \
          bash scripts/chain/chain_stage.sh spike_push logs/warm/r4b600.pt "$ENVS" "$DEV" "${4:-601}" ;;
  *) echo "unknown step $STEP"; exit 2 ;;
esac
