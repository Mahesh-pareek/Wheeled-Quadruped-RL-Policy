#!/bin/bash
# Rebuild submission/final.pt from the frozen inputs in speed_bands/inputs/.
#   bash speed_bands/build/build.sh <out_dir>          (repo root, project venv active)
# Steps:
#   1. slow_pair.py      the outer router's slow net (calm) + the same net retrained on the new dhav1w.xml (during shoves)
#   2. stride_retry.py   Stride v3 with a 75-step warm-up and a 1.5 s sprint retry           (as in outer_router/)
#   3. lowspeed_router.py  slow pair below 2.0 m/s, Stride above 2.5 m/s, 0.2 s fade, amend   (as in outer_router/)
#   4. input_clip.py     clips inputs to the deploy ranges                                    (as in outer_router/)
#   5. cmd_shape.py      brake ramp: a brake that starts above 2.5 m/s lowers the forward command at <= 3 m/s^2
#   6. speed_bands.py    the result of 1-5 below 1.5 and above 6.5 m/s, the gallop in between (version 1: 5.5)
#   7. clamp/clamp.py    isolates the result and clamps each leg's PD target to the measured actuator curve (cap 1.0)
#   8. strip_debug.py    drops TorchScript debug members
set -euo pipefail
B=$(cd "$(dirname "$0")" && pwd); I=$B/../inputs; out=$1
T=$(mktemp -d)
python -I $B/slow_pair.py $I/spikepush600 $I/spikepush600_newxml/policy.pt $T/slowpair
python -I $B/stride_retry.py $I/stride_v3 $T/stride_sw --step_warmup 75 --retry_s 1.5
python -I $B/lowspeed_router.py $T/slowpair $T/stride_sw $T/router --amend --switch 2.0,2.5 --fade_s 0.2
python -I $B/input_clip.py $T/router $T/clip
python -I $B/../../iterations/it10_heading/strip_debug.py $T/clip/policy.pt $T/clip/policy_s.pt && mv $T/clip/policy_s.pt $T/clip/policy.pt
python -I $B/cmd_shape.py $T/clip $T/outer --decel 3 --span 2.4 --gate 2.5
python -I $B/speed_bands.py $T/outer $I/gallop $T/bands --lo 1.5,1.2 --hi 6.5,6.0 --decel 3.0 --fade_s 0.2
python -I $B/clamp/clamp.py $T/bands/policy.pt $T/bands/deploy.yaml $B/clamp/consts.json $T/clamped --cap 1.0
mkdir -p "$out"
python -I $B/../../iterations/it10_heading/strip_debug.py $T/clamped/policy.pt "$out/final.pt"
cp $T/clamped/deploy.yaml "$out/deploy.yaml"
rm -rf "$T"
echo "built $out/final.pt"
