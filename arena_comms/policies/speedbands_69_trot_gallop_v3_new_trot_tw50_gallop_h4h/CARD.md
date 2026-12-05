# final_trot_gallop_v3_tw50_h4h

`final_trot_gallop_v3_tw50` with one change: a different gallop-trot net in the 6-6.5 m/s slot. The previous one undershot at 6-6.2 m/s. This one tracked best at 6-6.25 m/s of our gallop-type candidates (on its own: 6 -> 5.98, 6.25 -> 6.41, back down to 6 -> 5.88 m/s, 0 falls). It was not trained under the hard hip limit, so the tree's hip clamp for this slot is off. Cost: leg motor saturation above 6 m/s 0.35 and hip tuck-in p95 0.28 rad (previous net 0.31 / 0.24); neither meets our limits yet.

Note: in the v3 tree a 6 m/s command was reached slowly with both earlier gallop nets (about 4.6 m/s sustained), so part of the shortfall at 6 may come from the tree's 3-6 m/s ramp rather than the net. Our tests on this build are running.

sha256 final.pt a1b5f94eca03d0f307a589daa7c8b05af6df37b1e8f28d2794aee03788a56005, deploy.yaml f0b74406 (unchanged).
