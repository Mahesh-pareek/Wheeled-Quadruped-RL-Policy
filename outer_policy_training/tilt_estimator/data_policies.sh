#!/bin/bash
# data_policies.sh: rebuild the policies that generated the estimator's training data, into data_policies/ (run from this folder).
# They are version 4 (robust and sprint nets with version 4's heading filter: time constant 4 s on the body-z gyro; no gyro
# calibration), with or without an estimator in front at every speed:
#   v4_nofix            no estimator                                   round 1, and the "truth" batches
#   v4_attitude_sprint  no estimator, attitude-filter sprint net       round 1 (more variety at speed)
#   v4_e0               round-1 estimator (checkpoints/round1_e0.pt)   round 2 (DAgger)
#   v4_e1               round-2 estimator (checkpoints/round2_e1.pt)   round 3 (DAgger)
set -e
H=$(pwd); R=$(cd ../.. && pwd); SV=$R/outer_policy_training/stride_v3
RB=$R/outer_policy_training/gallop_robust/01_robust_from_sideways_gallop_exported_stride_robust
SP=$R/outer_policy_training/gallop_sprint/02_sprint_longer_calf_free_exported_stride_sprint
N=$H/data_policies/nets_v4; mkdir -p $N/sprint_params
cp $SP/params/*.yaml $N/sprint_params/
[ -f $N/sprint_params/deploy.yaml ] || cp $R/outer_policy_training/gallop_sprint/01_sprint_from_sideways_gallop/params/deploy.yaml $N/sprint_params/
(cd $SV && python scripts/stride_control/export.py $RB/model_599.pt $RB/params $N/robust_raw --symmetry 0 --tau-i 4 > /dev/null)
(cd $SV && python scripts/stride_control/export.py $SP/model_1999.pt $N/sprint_params $N/sprint_raw --symmetry 0.5 --tau-i 4 > /dev/null)
python $R/policy/hip_clamp.py $N/robust_raw $N/robust 25 > /dev/null; python $R/policy/hip_clamp.py $N/sprint_raw $N/sprint 25 > /dev/null
python export.py checkpoints/round2_e1.pt $N/tilt_est_round2.pt > /dev/null
V4="--net stride_robust=$N/robust/policy.pt --net stride_sprint=$N/sprint/policy.pt"
ALL='"tilt_fix": {"gate_lo": -99.0, "gate_hi": -98.0}'     # estimator at every speed (no command band)
python -I $R/policy/build.py data_policies/v4_nofix --variant '{"tilt_fix_on": false, "gyro_cal_on": false}' $V4
python -I $R/policy/build.py data_policies/v4_attitude_sprint --variant '{"tilt_fix_on": false, "gyro_cal_on": false}' \
    --net stride_robust=$N/robust/policy.pt --net stride_sprint=checkpoints/stride_sprint_attitude_filter.pt
python -I $R/policy/build.py data_policies/v4_e0 --variant "{\"gyro_cal_on\": false, $ALL}" $V4 --net tilt_est=checkpoints/tilt_est_round1.pt
python -I $R/policy/build.py data_policies/v4_e1 --variant "{\"gyro_cal_on\": false, $ALL}" $V4 --net tilt_est=$N/tilt_est_round2.pt
