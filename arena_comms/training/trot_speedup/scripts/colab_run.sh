#!/bin/bash
# colab_run.sh <time|full> [iterations] [envs]
#   time: 30 iterations at the real env count, prints the iteration times
#   full: the speed-up run (600 iterations, 4096 envs by default); resumes from its newest checkpoint if restarted
# WORK (default /content/drive/MyDrive/trot_speedup) holds a copy of code/ and the logs, so a disconnect keeps checkpoints.
set -e
HERE=$(cd "$(dirname "$0")/.." && pwd)
WORK=${WORK:-/content/drive/MyDrive/trot_speedup}
MODE=${1:-time}; IT=${2:-600}; EN=${3:-4096}
mkdir -p "$WORK"
[ -d "$WORK/code" ] || cp -r "$HERE/code" "$WORK/code"
cd "$WORK/code"
sha256sum warm/br_model_1499.pt | cut -c1-16    # 42b46933c43d6e34
BASE="STRIDE_ACS=1 STRIDE_HEADING_TAU=20 GATE_W_GAP=-1.0 GATE_W_HIP=-0.5 GATE_W_HIPACC=-5e-6 GATE_W_HIPVEL=-0.025 GATE_W_HEADING=-3.0 GATE_W_VY=4.0 GATE_W_ACC=-1e-6 STRIDE_BENCH_MOTOR=1 STRIDE_W_TRQ90=-1.0 XTWC_TARGET=33 XTWC_START=31 XTWC_MAX=33 XTWC_W=-3 XTWC_W2=-20 STRIDE_ANCHOR=0 STRIDE_HIDDEN=1024x512x256 STRIDE_ROLL_V=2.0:7.0 STRIDE_ROLL_WMAX=30 STRIDE_CMD_MIX=1 STRIDE_ACS_LO=0 GATE_W_FREACH=-2.0 GATE_FREACH_MIN=0.10 GATE_W_HEADING_HI=-20 GATE_HEADING_VMIN=4.0 GATE_W_ROLL=-2.0"
SPEED="STRIDE_SPEED_CAP=7.5 STRIDE_TOP_LO=5.0 STRIDE_ACS_DV=1.5 STRIDE_ROLL_FRAC=0.4 STRIDE_CTRL_PROGRESS=3.0"
if [ "$MODE" = time ]; then IT=30; TAG=speedup_time; else TAG=speedup; fi
env PYTHONPATH="$WORK/code" MUJOCO_GL=egl PYTHONUNBUFFERED=1 $BASE $SPEED SG_TAG=$TAG SG_WARM=warm/br_model_1499.pt \
  bash gate_stage.sh ft "$IT" "$EN" cuda:0 2>&1 | tee -a "$WORK/$TAG.log" | grep --line-buffered -E '\[gate\]|\[roll\]|Iteration time|Learning iteration|Traceback|Error'
