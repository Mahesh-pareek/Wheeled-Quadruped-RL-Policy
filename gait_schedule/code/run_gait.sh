#!/bin/bash
# run_gait.sh <GA|GB|GC|smoke> <iters> <envs> [tag]  -- trot -> bound -> gallop schedule (gait_sched.py) from L5surf 299,
# in /workspace/pcb_gait/code; log /workspace/pcb_gait/runs/<tag>.log. EXTRA="KNOB=v ..." overrides.
cd /workspace/pcb_gait/code; mkdir -p /workspace/pcb_gait/runs
NAME=$1; IT=$2; EN=$3; TAG=${4:-$1}
BASE="STRIDE_ACS=1 STRIDE_HEADING_TAU=20 GATE_W_GAP=-1.0 GATE_W_HIP=-0.5 GATE_W_HIPACC=-5e-6 GATE_W_HIPVEL=-0.025 GATE_W_VY=4.0 GATE_W_ACC=-1e-6 STRIDE_BENCH_MOTOR=1 STRIDE_W_TRQ90=-1.0 XTWC_TARGET=33 XTWC_START=31 XTWC_MAX=33 XTWC_W=-3 XTWC_W2=-20 STRIDE_ANCHOR=0 STRIDE_HIDDEN=1024x512x256 STRIDE_ROLL_V=2.0:7.0 STRIDE_ROLL_WMAX=30 STRIDE_CMD_MIX=1 GATE_W_FREACH=-2.0 GATE_FREACH_MIN=0.10 GATE_W_HEADING_HI=-20 GATE_HEADING_VMIN=4.0 GATE_W_ROLL=-2.0"
# L5surf's knobs (its experiment.json)
L5="GATE_W_HEADING=-3.0 STRIDE_W_TRACKX=4.0 STRIDE_SPEED_CAP=7.5 STRIDE_TOP_LO=3.0 STRIDE_ACS_DV=1.5 STRIDE_ROLL_FRAC=0.4 STRIDE_CTRL_PROGRESS=3.0 STRIDE_SURFACES=mixed STRIDE_SURF_MIX=0.15:0.15:0.3:0.2:0.2 STRIDE_PAYLOAD=rigid STRIDE_NOMINAL_FRACTION=0.4 STRIDE_PAY_MAX=12 STRIDE_PAY_XY=0.084 STRIDE_PAY_Z=0.10:0.268 STRIDE_PAY_CORNER=0.3 STRIDE_FORCE_SHOVE=0:300 STRIDE_FORCE_DUR=0.1:0.15 STRIDE_FORCE_EVERY=4:8 STRIDE_FORCE_RAMP=1 STRIDE_FORCE_START=1.0"
GAIT="STRIDE_GAIT_PGAL=0.1 STRIDE_GAIT_STD=0.1 STRIDE_GAIT_VMIN=5.5"  # 5 Dec user: transition inside 6-7 m/s
case $NAME in
  # GA: trot <= 6.0, bound 6.2-6.4, gallop >= 6.6 (transition inside 6-6.5); GB: wider 6-7 and double weights; GC: GA + step reward
  GA|smoke) K="$GAIT STRIDE_GAIT_BANDS=6.0:6.2:6.4:6.6 STRIDE_GAIT_W=2.0 STRIDE_GAIT_FLIGHT=1.0" ;;
  GB)       K="$GAIT STRIDE_GAIT_BANDS=6.0:6.3:6.6:7.0 STRIDE_GAIT_W=4.0 STRIDE_GAIT_FLIGHT=2.0" ;;
  GC)       K="$GAIT STRIDE_GAIT_BANDS=6.0:6.2:6.4:6.6 STRIDE_GAIT_W=2.0 STRIDE_GAIT_FLIGHT=1.0 STRIDE_STEP_W=2.0 STRIDE_STEP_AIR=0.05 STRIDE_STEP_VMIN=5.5" ;;
  # GD (5 Dec 16:30): GB bands, gait weight 12 / flight 4 (GB 50 still trotted: gait terms ~0.1 vs progress ~4.5), p_gal 0 = the paper's run (bound + flight)
  GD)       K="STRIDE_GAIT_STD=0.1 STRIDE_GAIT_VMIN=5.5 STRIDE_GAIT_PGAL=0.0 STRIDE_GAIT_BANDS=6.0:6.3:6.6:7.0 STRIDE_GAIT_W=12.0 STRIDE_GAIT_FLIGHT=4.0" ;;
  # GT (5 Dec 16:45, user: "use the speed-bands version-9 sprint net as teacher"): anchor to the v9 sprint net (stride_sprint_above_6p25_ms.pt)
  # at forward commands >= 6.5 (weight 1.0), plus GD-strength gait schedule with bound at 6.2-6.4
  GT)       K="STRIDE_TEACHER_TS=warm/teacher_sprint_v9.pt STRIDE_ANCHOR=1.0 STRIDE_ANCHOR_VMIN=6.5 STRIDE_GAIT_STD=0.1 STRIDE_GAIT_VMIN=5.5 STRIDE_GAIT_PGAL=0.1 STRIDE_GAIT_BANDS=6.0:6.2:6.4:6.6 STRIDE_GAIT_W=12.0 STRIDE_GAIT_FLIGHT=4.0" ;;
  # 5 Dec 17:10 gait CHAIN (as the gallop chain: one stage at a time, analyse, next stage from the picked checkpoint).
  # User: below 6 the trot stays as it is; bound first, then gallop. Every stage holds L5surf 299 below 6.0 (low teacher,
  # legs + wheels) and pays no gait reward below 6.0. Stage 1 from GT model_100 (first bound: 6-7 m/s, flight 18 %).
  S1a)      K="STRIDE_TEACHER_TS=warm/teacher_sprint_v9.pt STRIDE_ANCHOR=1.0 STRIDE_ANCHOR_VMIN=6.5 STRIDE_GAIT_STD=0.1 STRIDE_GAIT_VMIN=6.0 STRIDE_GAIT_PGAL=0.1 STRIDE_GAIT_BANDS=6.0:6.2:6.4:6.6 STRIDE_GAIT_W=12.0 STRIDE_GAIT_FLIGHT=4.0 STRIDE_LOW_TEACHER=warm/L5surf_model_299.pt STRIDE_LOW_VMAX=6.0 STRIDE_LOW_W=1.0"; WARM=${WARM:-warm/GT_model_100.pt} ;;
  S1b)      K="STRIDE_TEACHER_TS=warm/teacher_sprint_v9.pt STRIDE_ANCHOR=0.5 STRIDE_ANCHOR_VMIN=6.5 STRIDE_GAIT_STD=0.1 STRIDE_GAIT_VMIN=6.0 STRIDE_GAIT_PGAL=0.1 STRIDE_GAIT_BANDS=6.0:6.2:6.4:6.6 STRIDE_GAIT_W=12.0 STRIDE_GAIT_FLIGHT=4.0 STRIDE_LOW_TEACHER=warm/L5surf_model_299.pt STRIDE_LOW_VMAX=6.0 STRIDE_LOW_W=3.0"; WARM=${WARM:-warm/GT_model_100.pt} ;;
  # 5 Dec ~17:45 stage 2 (user: "take the current checkpoints of S1b and GT and change their rewards to the gallop thing"):
  # same knobs as the parent run, plus the gallop reward: left/right lag target 0.15 with tolerance 0.06 in the gallop band
  # (a pure bound no longer pays) and flight paid only in proportion to the measured lag (a flying bound earns no flight).
  S2b)      K="STRIDE_TEACHER_TS=warm/teacher_sprint_v9.pt STRIDE_ANCHOR=0.5 STRIDE_ANCHOR_VMIN=6.5 STRIDE_GAIT_STD=0.1 STRIDE_GAIT_VMIN=6.0 STRIDE_GAIT_PGAL=0.15 STRIDE_GAIT_STD_GAL=0.06 STRIDE_GAIT_FLIGHT_GATE=1 STRIDE_GAIT_BANDS=6.0:6.2:6.4:6.6 STRIDE_GAIT_W=12.0 STRIDE_GAIT_FLIGHT=4.0 STRIDE_LOW_TEACHER=warm/L5surf_model_299.pt STRIDE_LOW_VMAX=6.0 STRIDE_LOW_W=3.0"; WARM=${WARM:-warm/S1b_latest.pt} ;;
  S2g)      K="STRIDE_TEACHER_TS=warm/teacher_sprint_v9.pt STRIDE_ANCHOR=1.0 STRIDE_ANCHOR_VMIN=6.5 STRIDE_GAIT_STD=0.1 STRIDE_GAIT_VMIN=5.5 STRIDE_GAIT_PGAL=0.15 STRIDE_GAIT_STD_GAL=0.06 STRIDE_GAIT_FLIGHT_GATE=1 STRIDE_GAIT_BANDS=6.0:6.2:6.4:6.6 STRIDE_GAIT_W=12.0 STRIDE_GAIT_FLIGHT=4.0"; WARM=${WARM:-warm/GT_latest2.pt} ;;
  # 5 Dec gait LOOP (user: trot below 6 as the initial trot, sprint-net gallop above 6, good tracking above 6, motor limits,
  # hip tuck-in; one change per run; <= 5 trainings). Generic: K comes from $KX, warm start from $WARM; ledger kept with the loop results.
  X)        K="$KX"; : ${WARM:?set WARM} ;;
  *) echo "unknown $NAME"; exit 1 ;;
esac
env PYTHONPATH=/workspace/pcb_gait/code MUJOCO_GL=egl PYTHONUNBUFFERED=1 LC_ALL=C.UTF-8 $BASE $L5 $K $EXTRA SG_TAG=$TAG SG_WARM=${WARM:-warm/L5surf_model_299.pt} \
  bash gate_stage.sh ft $IT $EN cuda:0 > /workspace/pcb_gait/runs/$TAG.log 2>&1
echo "EXIT $? $(date)" >> /workspace/pcb_gait/runs/$TAG.log
