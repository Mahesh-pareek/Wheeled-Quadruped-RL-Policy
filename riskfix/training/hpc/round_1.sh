# riskfix round 1 (27 Nov): risks R1-R6 from PR #27's videos (see results/research_loop/riskfix/RISKS.md)
declare -A KNOBS=(
  [s1]="$SPRINT $RISK STRIDE_BRAKE_FRAC=0.25"                       # sprint: brake lanes + wheel-under-hip + hips
  [s2]="$SPRINT $RISK STRIDE_BRAKE_FRAC=0.25 STRIDE_AIR_DWELL=0.5"  # s1 + keep four wheels down
  [b1]="$BASE $RISK STRIDE_CARVE_FRAC=0.3 STRIDE_AIR_DWELL=0.5"     # baseline: carving turns + four wheels down + posture
  [b0]="$BASE"                                                       # baseline control: same training, no risk terms
)
declare -A SRC=([s1]=r6_a:2998 [s2]=r6_a:2998 [b1]=warm [b0]=warm)
