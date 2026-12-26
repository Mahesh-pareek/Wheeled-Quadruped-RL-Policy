# B3h_r41_tnh800_sGhh: three-band capped build (4 Dec): slow = r41, mid = free-wheel trot tnh800, sprint = sG_cr_hh

Whole-tree switch on the newest forward command (all three tick every step, 0.4 s linear cross-fade):
- below 3.3 m/s (back at 3.0): full_r41_clip33 (pc-e r41, sha 59c136ea)
- 3.3-5.75 m/s (back at 5.25): trot_tnh800 (Stride control net fine-tuned under the wheel cap + hip band, checkpoint 800)
- from 5.75 m/s: v8clip_scm_sG_cr_hh (sha 029b3f24)
- brake hold: after the command drops, the sprint tree keeps control until wheel-rim speed < 3.5 m/s.
deploy.yaml wheel clip +-33.

Viewer (bench motors, realistic sensing, steps 1..7 then 8.5, brake): no falls; 3.12/4.29/4.87 m/s at cmd 3/4/5 (wheels <= 35.5),
7.46 at 8.5 (peak 8.65), brake pitch 3.2 deg; hip tuck <= 0.09 below 5.75. KNOWN ISSUE: the trot->sprint hand-over at cmd 6
stumbles (cmd 6 mean 4.11, tilt peak ~30 deg, hip tuck 0.31, +9 m sideways).
