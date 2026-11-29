#!/bin/bash
# run_suite.sh <suite json> <policy dir> <out dir> <seed> <sensing real|truth|hard|dtruth|dtruthb|dreal> [workers 4]
# One back-tester run over the whole suite with one seed (round 1, the five imu_train_101_0[0-4] suites).
# BT = a checkout of the arena/version-1 branch (its back-tester has the organisers' physics, the bench leg curve,
# the Mahony filter and the hardware noise file). Keeps only streams/ep.npz per case (compact.py).
set -u
s=$1 d=$2 out=$3 seed=$4 sens=$5 w=${6:-4}; H=$(cd "$(dirname "$0")" && pwd); BT=${BT:?set BT to an arena/version-1 checkout}
PH="--physics organisers --leg-curve bench"; N="--sensor-noise-json backtester/examples/sensors_hardware.json"
case $sens in
  truth) S="--attitude-estimator truth"; D="--action-delay-s 0.005 --wheel-action-delay-s 0.005";;
  hard) S="--attitude-estimator mahony --mahony-kp 1.0 --obs-delay-s 0.005"; D="--action-delay-s 0.010 --wheel-action-delay-s 0.010";;
  # round 3: the arena's conditions (the back-tester's default 5 ms physics, true tilt, no sensor noise), on the simulator
  # and the bench leg curve, and the default physics with the Mahony filter and noise
  dtruth) PH=""; N=""; S="--attitude-estimator truth"; D="";;
  dtruthb) PH="--leg-curve bench"; N=""; S="--attitude-estimator truth"; D="";;
  dreal) PH="--leg-curve bench"; S="--attitude-estimator mahony --mahony-kp 0.5"; D="--action-delay-s 0.005 --wheel-action-delay-s 0.005";;
  *) S="--attitude-estimator mahony --mahony-kp 0.5"; D="--action-delay-s 0.005 --wheel-action-delay-s 0.005";;
esac
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
cd "$BT" && python -m backtester --policy "$d/final.pt" --deploy-cfg "$d/deploy.yaml" --suite "$s" --seed "$seed" --out "$out" \
  $PH --workers $w --analyze-decim 10 $D $S $N --fall-rule either > "$out.log" 2>&1
echo "exit $?"
find "$out/cases" -type f ! -path "*/streams/policy.csv" ! -name case_summary.json -delete 2>/dev/null
python "$H/compact.py" "$out"
