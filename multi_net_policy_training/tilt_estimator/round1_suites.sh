#!/bin/bash
# Round 1, first 200 episodes: the five imu_train_101_0[0-4] suites, whole-suite runs, seed 11, IMU filter, v4 without the tilt fix.
H=$(cd "$(dirname "$0")" && pwd)
for k in 0 1 2 3 4; do bash "$H/run_suite.sh" "$H/imu_data_collection_scenarios/imu_train_101_0$k.json" "$H/data_policies/v4_nofix" "$H/data/r1_101_0$k" 11 real 4; done
