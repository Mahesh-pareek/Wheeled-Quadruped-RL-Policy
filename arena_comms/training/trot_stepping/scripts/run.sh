#!/bin/bash
# run.sh <time|full> [iterations] [envs]
#   time: 30 iterations at the real env count, prints the iteration times
#   full: the stepping run (400 iterations, 2048 envs by default); restarting it resumes from the newest checkpoint
# WORK (default /workspace/trot_stepping, or /content/drive/MyDrive/trot_stepping on Colab) holds a copy of code/ and the logs.
set -e
HERE=$(cd "$(dirname "$0")/.." && pwd)
WORK=${WORK:-/workspace/trot_stepping}
MODE=${1:-time}; IT=${2:-400}; EN=${3:-2048}
mkdir -p "$WORK"
[ -d "$WORK/code" ] || cp -r "$HERE/code" "$WORK/code"
cd "$WORK/code"
sha256sum warm/RT_model_100.pt | cut -c1-16    # 309bcdc972c75dd4
BASE="STRIDE_ACS=1 STRIDE_HEADING_TAU=20 GATE_W_GAP=-1.0 GATE_W_HIP=-0.5 GATE_W_HIPACC=-5e-6 GATE_W_HIPVEL=-0.025 GATE_W_VY=4.0 GATE_W_ACC=-1e-6 STRIDE_BENCH_MOTOR=1 STRIDE_W_TRQ90=-1.0 XTWC_TARGET=33 XTWC_START=31 XTWC_MAX=33 XTWC_W=-3 XTWC_W2=-20 STRIDE_ANCHOR=0 STRIDE_HIDDEN=1024x512x256 STRIDE_ROLL_V=2.0:7.0 STRIDE_ROLL_WMAX=30 STRIDE_CMD_MIX=1 GATE_W_FREACH=-2.0 GATE_FREACH_MIN=0.10 GATE_W_HEADING_HI=-20 GATE_HEADING_VMIN=4.0 GATE_W_ROLL=-2.0"
TRACK="GATE_W_HEADING=-3.0 STRIDE_W_TRACKX=4.0 STRIDE_SPEED_CAP=7.5 STRIDE_TOP_LO=3.0 STRIDE_ACS_DV=1.5 STRIDE_ROLL_FRAC=0.4 STRIDE_CTRL_PROGRESS=3.0"
ROBUST="STRIDE_PAYLOAD=rigid STRIDE_NOMINAL_FRACTION=0.65 STRIDE_PAY_MAX=12 STRIDE_PAY_XY=0.084 STRIDE_PAY_Z=0.10:0.268 STRIDE_PAY_CORNER=0.3 STRIDE_FORCE_SHOVE=0:300 STRIDE_FORCE_DUR=0.1:0.15 STRIDE_FORCE_EVERY=4:8 STRIDE_FORCE_RAMP=1 STRIDE_FORCE_START=1.0"
STEP="STRIDE_STEP_W=${STEP_W:-5.0} STRIDE_STEP_AIR=${STEP_AIR:-0.05} STRIDE_STEP_VMIN=2.8"   # 1.0 / 0.1 did not make the net step (still rolls at 2.4 m/s on a sudden cmd 7)
if [ "$MODE" = time ]; then IT=30; TAG=stepping_time; else TAG=stepping; fi
env PYTHONPATH="$WORK/code" MUJOCO_GL=egl PYTHONUNBUFFERED=1 LC_ALL=C.UTF-8 $BASE $TRACK $ROBUST $STEP SG_TAG=$TAG SG_WARM=warm/RT_model_100.pt \
  bash gate_stage.sh ft "$IT" "$EN" cuda:0 2>&1 | tee -a "$WORK/$TAG.log" | grep --line-buffered -E '\[gate\]|\[roll\]|\[stride\]|Iteration time|Learning iteration|Traceback|Error'
