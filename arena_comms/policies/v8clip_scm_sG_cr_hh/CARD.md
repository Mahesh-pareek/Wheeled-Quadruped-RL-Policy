# v8clip_scm_sG_cr_hh: v8clip_scm_sG_cr (clip V8 + slow-command cap 2.6 + sG behind pc-a's remap) with HeadHold kept up to 7.25 m/s (head_hold.hi_v 7.25, as PR 52) instead of 4.0. Kit with the final wheel-clip fix. Gate drift (seed 42): mean |side@100m| 8.3 -> 6.9 m, worst 16 -> 14 m, no falls.

## Deadline evaluation (4 Dec) — picked as the capped build
- pc-c full protocol (11,799 runs, mirrored braking, shoves <= 300 N): tipped 961 (uncapped reference 878); 4-7 m/s block 53/1,127 (ref 35); braking 74/447 (ref 70); payload block 133/960 (ref 133).
- pc-d 16-case dive + payload/brake screen, 6 seeds: 0 falls / 96 (v8hh_wB 2 / 96).
- pc-a load gate 1,056 runs: 13 falls (v8hh_wB 29); 300 N x 0.1 s push screen: 39 falls / 384 (ref 57, v8hh_wB 59); tracking 4-6 m/s within +-0.1 on the rolling floor.
- arena (bench motors, 2 seeds, L2/L4mid/L4midv/L5mid/L5midv): tie with the sG line (~200 falls / 2,032; uncapped ~81-100).
- Gate: no falls, hole 14 cm OK; brake from 8.5 nose-down 23.5 deg (fails 12 deg); drift 3-6 m / 100 m at 4-8 m/s.
- Leg power vs reference: thigh +15 %, calf +8 % overall.
- Wheel on-ground share > 35 rad/s: pc-c all forward 0.39 % (worst wheel 0.60), > 6 m/s 0.93 % (worst 1.41); pc-a rolling floor cmd >= 6 2.2 %; loaded/no-rolling floor ~9-13 %. Does not meet the < 1 % worst-wheel rule above 6 m/s.
- Top speed: cmd 8.5 settles ~6.8 m/s from rest; ramp to 8 reaches ~7.3-7.7.
