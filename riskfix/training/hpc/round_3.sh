# riskfix round 3 (27 Nov 02:55): s3 (strong risk terms) halved one-wheel time and cut hip/tilt/clip at +0.87 s/100 m,
# hard 21/21; still bounds at speed (R3), knee 2.06x corner (R7: speed margin -0.48 vs progress 43), brake gallop (R2).
S3="$SPRINT STRIDE_W_joint_deviation_hip=-2 STRIDE_WHEEL_HIP=100 STRIDE_W_flat_orientation=-10 STRIDE_SPEED_MARGIN_FRAC=0.6 STRIDE_NAN_GUARD=1"
declare -A KNOBS=(
  [s6]="$S3 STRIDE_BRAKE_FRAC=0.4 STRIDE_AIR_DWELL=10 STRIDE_W_joint_speed_margin=-6"   # push wheels-down, knee speed, braking
  [s7]="$S3 STRIDE_BRAKE_FRAC=0.25 STRIDE_AIR_DWELL=5 STRIDE_W_joint_speed_margin=-2"   # s3 continued (control)
)
declare -A SRC=([s6]=rf2_s3:3996 [s7]=rf2_s3:3996)
# baseline arms from rf2_b3 m998 (turn roll 14.8 -> 9.6, curb tilt 23.6 -> 11.3 realistic) but every wheel-under-hip
# baseline self-collides on the 10 cm curb: front wheel strikes the same-side rear wheel (R11). b0 (no wheel-hip) did not.
B3="$BASE $RISK STRIDE_CARVE_FRAC=0.3 STRIDE_NAN_GUARD=1 STRIDE_STEPS=0.3 STRIDE_AIR_DWELL=0.5 STRIDE_W_flat_orientation=-10"
KNOBS[b4]="$B3 STRIDE_CLEARANCE_MIN=0.30 STRIDE_CLEARANCE_WEIGHT=1000"                    # wider same-side wheel gap
KNOBS[b5]="$B3 STRIDE_CLEARANCE_MIN=0.30 STRIDE_CLEARANCE_WEIGHT=1000 STRIDE_WHEEL_HIP=0"  # b4 without wheel-under-hip
SRC[b4]=rf2_b3:998; SRC[b5]=rf2_b3:998
