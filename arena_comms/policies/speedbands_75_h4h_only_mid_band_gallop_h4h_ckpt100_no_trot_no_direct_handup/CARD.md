# speedbands_75_h4h_only_mid_band_gallop_h4h_ckpt100_no_trot_no_direct_handup

The PR build's tree (`speedbands_74`: slow nets below 2.8 m/s, Stride sprint above 6.25-6.5 m/s, no direct hand-up) with **one change: the trot is gone**. H4h checkpoint 100 alone drives the whole middle band, 2.8-6.5 m/s (no trot_19, no command split at 6, no trot command map). Everything else identical.

Why: H4h_100 tracks well on both sides of 6 m/s in our gait-step runs (mean |v - cmd| 0.56 at <= 6, 0.71 above 6; 6.0 -> 5.82, 6.25 -> 6.63, 7.0 -> 6.32 m/s; 0 -> 7 jump 5.17 m/s), so this tests whether one trot-gallop net can replace the trot + gallop pair. Watch the 2.8 m/s hand-over from the slow nets (trot_19 roll-locked at 2.4 m/s there) and the gait below 6 (mixed trot/gallop instead of trot_19's trot).

Known: H4h_100 alone is above the leg-saturation limit at > 6 m/s (0.306 vs 0.21) and hip tuck-in p95 0.294 vs 0.20 in our gait-step runs.

sha256 final.pt 5a45beedfa91aa5264ae4c57e23ef52185a390d56ce878b1995bef1ce8c9659a, deploy.yaml f0b74406 (unchanged). 4,798,140 parameters.
