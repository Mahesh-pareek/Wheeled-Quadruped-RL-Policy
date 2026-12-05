# speedbands_76_trot_wn100_below_6_gallop_h4h_ckpt100_6_to_6p5_no_trot_map

The PR build's tree (`speedbands_74`: slow nets below 2.8 m/s, Stride sprint above 6.25-6.5 m/s, no direct hand-up) with **one change in the 2.8-6 m/s slot**: trot_19 is replaced by **WN_100**, a fine-tune of H4h_100, and the trot command map is off (WN_100 sees the stick command directly). H4h checkpoint 100 still drives 6-6.5 m/s (same weights as `speedbands_74`, checked), command split at 5.9 / 6.0. Everything else identical.

WN_100: H4h_100 -> tracking fine-tune with trot_19 as teacher below 6 m/s and forward-tracking weight 8 (TC, checkpoint 150) -> one more fine-tune with fewer no-payload episodes (share 0.4 -> 0.2), checkpoint 100. Wheel cap 33 rad/s, bench leg-motor curve, 0-300 N shoves, 0-12 kg payloads, mixed terrain.

WN_100 on its own, our 31-case robustness set (payloads 0/6/12 kg with CoM +-8.4 cm, 300 N shoves, 8 terrains at commands 4 and 6.5) + gait steps 3 -> 7 -> 5 m/s, organisers' floor:
- 1 fall (10 cm curb at command 4); H4h_100 alone: 3.
- mean |v - cmd| 0.48 at <= 6 m/s (H4h_100 0.58), 1.17 above 6 (H4h_100 0.75: WN_100 still trots and slows at 6-6.5, which is why H4h_100 keeps that band here).
- leg saturation 0.156 (<= 6) / 0.228 (> 6), hip tuck-in p95 0.30, wheel time > 35 rad/s 0.54 %.

Watch: the slow-net -> WN_100 hand-over at 2.8-3.5 m/s (roll lock), the WN_100 -> H4h_100 switch at 6, braking from 8 with a sideways input.

The two middle nets are kept as their baseline (nominal + pose) only: Stride's robust / sprint / recovery experts and classifiers inside them get weight 0 below a 7 m/s command and are not shipped (same actions, checked to 0 difference on the PR build).

sha256 final.pt 3aaa59adc7dba1108bd3e486f00d780f980777c551ee5c7ebfdf7ab177e9acb6, deploy.yaml f0b74406 (unchanged). 5,025,190 parameters.
