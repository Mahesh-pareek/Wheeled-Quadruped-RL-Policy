# riskfix round 4 (27 Nov 19:40): reward weights alone left R11 (front wheel strikes the same-side rear wheel on the
# 10 cm curb, real contact 57 N): b4's 0.30 m axle gap hurt realistic (19/21), b5 (no wheel-hip) is 21/21 realistic but
# still collides on hard. Add a graded gap penalty on the 32 same-side calf / wheel pairs, from 5 cm before contact.
B3="$BASE $RISK STRIDE_CARVE_FRAC=0.3 STRIDE_NAN_GUARD=1 STRIDE_STEPS=0.3 STRIDE_AIR_DWELL=0.5 STRIDE_W_flat_orientation=-10"
B5="$B3 STRIDE_CLEARANCE_MIN=0.30 STRIDE_CLEARANCE_WEIGHT=1000 STRIDE_WHEEL_HIP=0"
declare -A KNOBS=(
  [b6]="$B5 XTC_W_SS=-2"   # same-side gap penalty
  [b7]="$B5 XTC_W_SS=-8"   # same, 4x
)
declare -A SRC=([b6]=rf3_b5:1497 [b7]=rf3_b5:1497)
