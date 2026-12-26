# final_trot_gallop_v3_tw50_h4l100

`final_trot_gallop_v3_tw50` with a different gallop-trot net in the 6-6.5 m/s slot: H4L checkpoint 100, chosen for tracking near 6 m/s with the lowest motor and hip load of our gallop candidates. On its own: 6 -> 5.89, back down to 6 -> 5.95, 6.25 -> 6.65, 7 -> 6.76 m/s, 0 falls, leg motor saturation above 6 m/s 0.285, hip tuck-in p95 0.232 rad (neither yet within our limits 0.21 / 0.20). It was trained under a hard 0.20 rad inward hip limit, so the tree clamps its hip targets the same way.

Ramp as v3: 1 m/s^2 between 3 and 6 m/s. With this ramp every gallop net we tried reaches only about 4.7 m/s sustained at a 6 m/s command in our test, so see also `final_trot_gallop_v3_tw50_h4l100_fastramp`. Our tests are running.

sha256 final.pt 22b3e825b34f732a88f38f00b741ec067f2f6cdb22f07572d8bea3999f9e70a8, deploy.yaml f0b74406 (unchanged).
