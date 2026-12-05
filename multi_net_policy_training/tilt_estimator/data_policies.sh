#!/bin/bash
# data_policies.sh: rebuild the policies that generated the estimator's training data, into data_policies/ (run from this folder).
# They are version 4: version 4's gallop (gallop chain stage 13), slow nets (slow_net_sideways stage 09, hh400) and robust and
# sprint nets (heading filter: time constant 4 s on the body-z gyro), version 4's tree settings (no gyro calibration, rise
# ramp, heading hold or torque clamp), with or without an estimator in front at every speed:
#   v4_nofix            no estimator                                   round 1, and the "truth" batches
#   v4_attitude_sprint  no estimator, attitude-filter sprint net       round 1 (more variety at speed)
#   v4_e0               round-1 estimator (checkpoints/round1_e0.pt)   round 2 (DAgger)
#   v4_e1               round-2 estimator (checkpoints/round2_e1.pt)   round 3 (DAgger)
set -e
H=$(pwd); R=$(cd ../.. && pwd); SV=$R/multi_net_policy_training/stride_v3
RB=$R/multi_net_policy_training/gallop_robust
SP=$R/multi_net_policy_training/gallop_sprint/02_sprint_longer_calf_free_exported_stride_sprint
N=$H/data_policies/nets_v4; mkdir -p $N/sprint_params
python $R/gallop_chain/restore_params.py 13 > /dev/null   # gallop stage 13's params
bash $R/scripts/restore_copies.sh multi_net_policy_training/slow_net_sideways/09_ > /dev/null   # its deploy.yaml
cp $SP/params/*.yaml $N/sprint_params/
[ -f $N/sprint_params/deploy.yaml ] || cp $R/multi_net_policy_training/gallop_sprint/01_sprint_from_sideways_gallop/params/deploy.yaml $N/sprint_params/
(cd $SV && python scripts/stride_control/export.py $RB/model_599.pt $RB/params $N/robust_raw --symmetry 0 --tau-i 4 > /dev/null)
(cd $SV && python scripts/stride_control/export.py $SP/model_1999.pt $N/sprint_params $N/sprint_raw --symmetry 0.5 --tau-i 4 > /dev/null)
python $R/final_policy/hip_clamp.py $N/robust_raw $N/robust 25 > /dev/null; python $R/final_policy/hip_clamp.py $N/sprint_raw $N/sprint 25 > /dev/null
(cd $R && python iterations/it10_heading/make_submission.py gallop_chain/stages/13_pushes_1p6_exported_gallop/model_2400.pt \
    gallop_chain/stages/13_pushes_1p6_exported_gallop/params v4data_gallop --sym 0 --vx 8.5 > /dev/null)
S9=$R/multi_net_policy_training/slow_net_sideways/09_hip_tuck_exported_slow_calm
(cd $R && python iterations/it10_heading/make_submission.py $S9/model_400.pt $S9/params v4data_slow_calm --add_gI 12 --vx 7.0 > /dev/null)
(cd $R && python iterations/it10_heading/make_submission.py final_policy/training/slow_shove_02_final/model_400.pt \
    final_policy/training/slow_shove_02_final/params v4data_hh400 --add_gI 12 --vx 7.0 > /dev/null)
python $R/final_policy/hip_clamp.py $R/submissions/final/v4data_gallop $N/gallop 25 > /dev/null
python $R/final_policy/hip_clamp.py $R/submissions/final/v4data_slow_calm $N/slow_calm 25 > /dev/null
mkdir -p $N/slow_shove; python $R/iterations/it10_heading/strip_debug.py $R/submissions/final/v4data_hh400/policy.pt $N/slow_shove/policy.pt
rm -rf $R/submissions/final/v4data_{gallop,slow_calm,hh400}{,.zip}; rmdir -p $R/submissions/final 2>/dev/null || true
python $R/gallop_chain/restore_params.py --clean 13 > /dev/null
bash $R/scripts/restore_copies.sh --clean multi_net_policy_training/slow_net_sideways/09_ > /dev/null
python export.py checkpoints/round1_e0.pt $N/tilt_est_round1.pt > /dev/null
python export.py checkpoints/round2_e1.pt $N/tilt_est_round2.pt > /dev/null
V4="--net gallop_3_to_6p5_ms=$N/gallop/policy.pt --net slow_rolling_below_3_ms=$N/slow_calm/policy.pt --net slow_shove_recovery_below_3_ms=$N/slow_shove/policy.pt"
V4="$V4 --net stride_robust_6_to_6p25_ms=$N/robust/policy.pt --net stride_sprint_above_6p25_ms=$N/sprint/policy.pt"
# version 4's tree settings where the current defaults changed since (slow band, hand-overs, rise ramp, heading hold, clamp)
T4='"slow_net": {"on_lo": 1.4, "on_hi": 2.2}, "slow_or_stride": {"sw_lo": 2.5, "sw_hi": 3.0}, "speed_bands": {"lo_up": 2.5, "lo_dn": 2.2, "decel": 3.0, "turn_wz": 99.0}, "rise_ramp_on": false, "head_hold_on": false, "clamp_on": false'
ALL='"tilt_fix": {"gate_lo": -99.0, "gate_hi": -98.0}'     # estimator at every speed (no command band)
python -I $R/final_policy/build.py data_policies/v4_nofix --variant "{$T4, \"tilt_fix_on\": false, \"gyro_cal_on\": false}" $V4
python -I $R/final_policy/build.py data_policies/v4_attitude_sprint --variant "{$T4, \"tilt_fix_on\": false, \"gyro_cal_on\": false}" \
    $V4 --net stride_sprint_above_6p25_ms=checkpoints/stride_sprint_attitude_filter.pt
python -I $R/final_policy/build.py data_policies/v4_e0 --variant "{$T4, \"gyro_cal_on\": false, $ALL}" $V4 --net tilt_est=$N/tilt_est_round1.pt
python -I $R/final_policy/build.py data_policies/v4_e1 --variant "{$T4, \"gyro_cal_on\": false, $ALL}" $V4 --net tilt_est=$N/tilt_est_round2.pt
