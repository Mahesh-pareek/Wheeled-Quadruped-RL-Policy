# riskfix round 2 (27 Nov 02:10): round 1 showed the sprint's risk terms are ~3% of its reward (directional_progress ~41 vs
# ~1.5), so the gallop (R2/R3), knee overspeed (R7) and posture barely moved. Scale them up from rf1_s1 m3497
# (safest of round 1: hard 21/21 5.89). joint_speed_margin onset 0.6 of no-load ~ measured-curve corner + 10 %.
M="STRIDE_BRAKE_FRAC=0.25"
declare -A KNOBS=(
  [s3]="$SPRINT $M STRIDE_AIR_DWELL=5 STRIDE_WHEEL_HIP=100 STRIDE_W_joint_deviation_hip=-2 STRIDE_SPEED_MARGIN_FRAC=0.6 STRIDE_W_joint_speed_margin=-2 STRIDE_W_flat_orientation=-10 STRIDE_NAN_GUARD=1"
  [s4]="$SPRINT $M STRIDE_AIR_DWELL=2 STRIDE_WHEEL_HIP=50 STRIDE_W_joint_deviation_hip=-1 STRIDE_SPEED_MARGIN_FRAC=0.7 STRIDE_W_joint_speed_margin=-1 STRIDE_NAN_GUARD=1"
  [s5]="$SPRINT $M STRIDE_AIR_DWELL=2 STRIDE_WHEEL_HIP=50 STRIDE_W_joint_deviation_hip=-1 STRIDE_SPEED_MARGIN_FRAC=0.7 STRIDE_W_joint_speed_margin=-1 STRIDE_NAN_GUARD=1 STRIDE_PROGRESS=6.0"
)
declare -A SRC=([s3]=rf1_s1:3497 [s4]=rf1_s1:3497 [s5]=rf1_s1:3497)
# baseline arms from rf1_b1 m499 (curb tilt fixed vs b0, turns still on one or two wheels: wheels-down was -0.24 vs progress 3.7)
KNOBS[b2]="$BASE $RISK STRIDE_CARVE_FRAC=0.3 STRIDE_NAN_GUARD=1 STRIDE_STEPS=0.3 STRIDE_AIR_DWELL=4 STRIDE_WHEEL_HIP=50 STRIDE_W_joint_deviation_hip=-1 STRIDE_W_flat_orientation=-10"
KNOBS[b3]="$BASE $RISK STRIDE_CARVE_FRAC=0.3 STRIDE_NAN_GUARD=1 STRIDE_STEPS=0.3 STRIDE_AIR_DWELL=0.5 STRIDE_W_flat_orientation=-10"
SRC[b2]=rf1_b1:499; SRC[b3]=rf1_b1:499
