#!/bin/bash
# run.sh <time|full> [iterations] [envs] [tag]: fine-tune from trot_payload_299 (model_299.pt here) with its exact recipe.
#   time: 30 iterations at the real env count; full: IT iterations (default 300), 2048 envs, checkpoint every 50.
#   EXTRA="KNOB=value ..." overrides or adds knobs (one change per run), e.g.
#     EXTRA="STRIDE_W_TRACKX=8.0" bash scripts/run.sh full 300 2048 track8
# Uses the trot_stepping code tree (../trot_stepping/code) with this folder's overlay/ on top (surfaces.py: STRIDE_SURF_MIX).
# WORK (default /workspace/trot_payload_299) holds a copy of the code and the logs.
set -e
HERE=$(cd "$(dirname "$0")/.." && pwd)
WORK=${WORK:-/workspace/trot_payload_299}
MODE=${1:-time}; IT=${2:-300}; EN=${3:-2048}; TAG=${4:-payload_ft}
mkdir -p "$WORK"
if [ ! -d "$WORK/code" ]; then cp -r "$HERE/../trot_stepping/code" "$WORK/code"; cp -r "$HERE/overlay/." "$WORK/code/"; fi
mkdir -p "$WORK/code/warm"; cp -n "$HERE/model_299.pt" "$WORK/code/warm/trot_payload_299.pt"
cd "$WORK/code"
sha256sum warm/trot_payload_299.pt | cut -c1-16
BASE="STRIDE_ACS=1 STRIDE_HEADING_TAU=20 GATE_W_GAP=-1.0 GATE_W_HIP=-0.5 GATE_W_HIPACC=-5e-6 GATE_W_HIPVEL=-0.025 GATE_W_VY=4.0 GATE_W_ACC=-1e-6 STRIDE_BENCH_MOTOR=1 STRIDE_W_TRQ90=-1.0 XTWC_TARGET=33 XTWC_START=31 XTWC_MAX=33 XTWC_W=-3 XTWC_W2=-20 STRIDE_ANCHOR=0 STRIDE_HIDDEN=1024x512x256 STRIDE_ROLL_V=2.0:7.0 STRIDE_ROLL_WMAX=30 STRIDE_CMD_MIX=1 GATE_W_FREACH=-2.0 GATE_FREACH_MIN=0.10 GATE_W_HEADING_HI=-20 GATE_HEADING_VMIN=4.0 GATE_W_ROLL=-2.0"
TRACK="GATE_W_HEADING=-3.0 STRIDE_W_TRACKX=4.0 STRIDE_SPEED_CAP=7.5 STRIDE_TOP_LO=3.0 STRIDE_ACS_DV=1.5 STRIDE_ROLL_FRAC=0.4 STRIDE_CTRL_PROGRESS=3.0"
ROBUST="STRIDE_PAYLOAD=rigid STRIDE_NOMINAL_FRACTION=0.4 STRIDE_PAY_MAX=12 STRIDE_PAY_XY=0.084 STRIDE_PAY_Z=0.10:0.268 STRIDE_PAY_CORNER=0.3 STRIDE_FORCE_SHOVE=0:300 STRIDE_FORCE_DUR=0.1:0.15 STRIDE_FORCE_EVERY=4:8 STRIDE_FORCE_RAMP=1 STRIDE_FORCE_START=1.0"
[ "$MODE" = time ] && { IT=30; TAG=${TAG}_time; }
env PYTHONPATH="$WORK/code" MUJOCO_GL=egl PYTHONUNBUFFERED=1 LC_ALL=C.UTF-8 $BASE $TRACK $ROBUST $EXTRA SG_TAG=$TAG SG_WARM=warm/trot_payload_299.pt \
  bash gate_stage.sh ft "$IT" "$EN" cuda:0 2>&1 | tee -a "$WORK/$TAG.log" | grep --line-buffered -E '\[gate\]|\[roll\]|\[stride\]|Iteration time|Learning iteration|Traceback|Error'
