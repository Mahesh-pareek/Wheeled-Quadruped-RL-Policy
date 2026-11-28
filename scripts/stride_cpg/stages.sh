#!/bin/bash
# stride-cpg/version-1 stage definitions. Sourced by job.pbs; `stage_env <name>` exports
# that stage's variables, `stage_args <name>` prints its trainer arguments.
#
#   S0  s0_base      from scratch: all speeds/terrain on the grid, full realism
#   S1  control | pose | robust | sprint | recovery   warm-started from S0's last checkpoint
#
# SMOKE=1 shrinks every stage (debug queue, <= 29 min for the whole chain).

common_env() {
  export STRIDE_SIM_DT=0.0025 STRIDE_DECIMATION=8 STRIDE_IMPRATIO=100
  export STRIDE_YAW_RATE=1 STRIDE_HEADING_TAU=20 STRIDE_SYMMETRY=0.1
  export STRIDE_SAVE_INTERVAL=100 STRIDE_CLEARANCE_WEIGHT=200
  export XT_REAL=1 XT_REAL_DELAY_MS=20 XT_REAL_PAYLOAD_KG=12
  export STRIDE_PITCH_LIMIT_DEG=6
}

stage_env() {
  common_env
  case "$1" in
    s0_base)  export STRIDE_PROFILE=mixed    STRIDE_SPEED_CAP=9.5 STRIDE_GRID_EDGES=2,4,6,7.5,8.5,9.5
              export STRIDE_LR=0.0003 STRIDE_LR_SCHEDULE=adaptive STRIDE_ENTROPY=0.005 STRIDE_INIT_STD=0.6 ;;
    control)  export STRIDE_PROFILE=control  STRIDE_SPEED_CAP=7   STRIDE_GRID_EDGES=2,4,6,7 STRIDE_SURFACES=mixed
              export STRIDE_LR=0.0001 STRIDE_ENTROPY=0.001 STRIDE_NOMINAL_FRACTION=0.65 ;;
    pose)     export STRIDE_PROFILE=mixed    STRIDE_SPEED_CAP=7   STRIDE_GRID_EDGES=2,4,6,7 STRIDE_DEFAULT_POSE=0.2
              export STRIDE_LR=0.0001 STRIDE_ENTROPY=0.001 ;;
    robust)   export STRIDE_PROFILE=fast     STRIDE_SPEED_CAP=8.5 STRIDE_GRID_EDGES=2,4,6,7.5,8.5 STRIDE_SURFACES=mixed
              export STRIDE_PROGRESS=3.0 STRIDE_LR=0.0001 STRIDE_ENTROPY=0.001 STRIDE_NOMINAL_FRACTION=0.65 ;;
    sprint)   export STRIDE_PROFILE=fast     STRIDE_SPEED_CAP=9.5 STRIDE_GRID_EDGES=2,4,6,7.5,8.5,9.5 STRIDE_GRID_START_SPEED=2
              export STRIDE_PROGRESS=10.0 STRIDE_STRAIGHT_LANES=18 STRIDE_FAST_BAND=2.0 STRIDE_DEFAULT_POSE=1
              export STRIDE_LR=0.0001 STRIDE_ENTROPY=0.0005 ;;
    gallop_sprint)  # sprint actor with legs coupled into a transverse gallop (gallop-cpg/version-1).
              # Mirror symmetry is off: the mirror of an FL-led transverse gallop is an FR-led one,
              # which the coupling forbids.
              stage_env sprint
              export STRIDE_CPG_GAIT=transverse STRIDE_CPG_COUPLING=5.0 STRIDE_SYMMETRY=0 ;;
    gallop_v2)  # gallop-cpg/version-2: gallop sprint with the gait gate. The oscillator must drive the run:
              # stride amplitude floor and small residuals above 3.5 m/s, gait rewards, and speed promotion only
              # for episodes that really galloped (curriculum.py); knee hard-stop margin penalty.
              stage_env gallop_sprint
              export STRIDE_GAIT_GATE=1 STRIDE_CPG_RES_MOVE=0.15 STRIDE_CPG_MU_FLOOR=0.4 STRIDE_CPG_V_GAIT=3.5
              export STRIDE_GATE_R=0.5 STRIDE_GATE_AGREE=0.65 STRIDE_W_HARDSTOP=-20 STRIDE_GRID_START_SPEED=0 ;;
    sprint_idh)     # stride-cpg-idh/version-1: stride sprint + Intrinsic Dynamics Head (iterations/stride_cpg/idh.py)
              stage_env sprint
              export XT_VARIANT=IDH ;;
    gallop_v2_idh)  # gallop-cpg-idh/version-1: gallop with the gait gate + Intrinsic Dynamics Head
              stage_env gallop_v2
              export XT_VARIANT=IDH ;;
    recovery) export STRIDE_PROFILE=recovery STRIDE_SPEED_CAP=5.5 STRIDE_GRID_EDGES=1,2,3,4,5.5 STRIDE_SURFACES=mixed
              export STRIDE_PROGRESS=0.75 STRIDE_CONTACT_WEIGHT=750 STRIDE_STRAIGHT_LANES=16 STRIDE_DEFAULT_POSE=1
              export STRIDE_LR=0.0001 STRIDE_ENTROPY=0.001 STRIDE_NOMINAL_FRACTION=0.5 ;;
    *) echo "unknown stage $1" >&2; return 2 ;;
  esac
  export STRIDE_STAGE="$1"
}

# envs and iterations per stage (full run)
stage_size() {
  case "$1" in
    s0_base)  echo "4096 3000" ;;
    sprint|gallop_sprint) echo "2048 2000" ;;
    gallop_v2|gallop_v2_idh) echo "2048 3000" ;;
    sprint_idh) echo "2048 2000" ;;
    robust)   echo "2048 2000" ;;
    recovery) echo "1024 1500" ;;
    *)        echo "2048 1500" ;;
  esac
}
