#!/bin/bash
# Rebuild submission/final.pt from the two input policies (repo root, mjlab venv). Writes to stride_handoff/out/.
#   bash stride_handoff/build/build.sh [--check]     # --check: compare the rebuild with submission/final.pt
set -eu
H=stride_handoff; O=$H/out; I=$H/inputs
# champion = PR #12 (it21_b m1600) + Euler heading rate into its trained integrator (low-pass 1 s) + stick calibration
python iterations/it26_allin/euler_heading.py $I/champion_pr12 $O/champion_eulp1 --tau_i 4 --lp_tau 1
python iterations/it26_allin/deploy_wrap.py $O/champion_eulp1 $O/champion_eulp1_cal_r3 --calib champion --ramp 3
# PR #17 sprints above 7 m/s; the champion drives plain 1-7 m/s requests and the first 1 s of a standing launch
python $H/build/handoff.py $I/pr17_f2v3 $O/champion_eulp1_cal_r3 $O/final --all --mid_only --ramp 3 --launch_s 1.0
# the shipped final.pt is this output with its *.debug_pkl members removed (iterations/it10_heading/strip_debug.py)
[ "${1:-}" = --check ] && python $H/build/compare.py $O/final/policy.pt submission/final.pt
exit 0
