# speedbands_79_wv100_handup_finetune_round1_k2_brake_ramp

`speedbands_78` (WV_100 in the whole 2.8-6.5 m/s middle band, slow nets below 2.8, Stride sprint path above 6.5) with two changes:

1. **Middle-band net = Wr1_99** (both middle slots): WV_100 fine-tuned for one round of 100 iterations, where 30 % of training episodes start from robot states recorded with `speedbands_78` at the 6.5 m/s hand-up to the sprint path (5.8-6.9 m/s, commands 6.3-7.0); WV_100's own reward settings otherwise.
2. **Brake ramp K2:** middle-band brake ramp 2.5 m/s/s (3.0 for the slow-net branch), applied to every brake that starts at 4 m/s or more, including brakes that start on the sprint path; the slow nets drop any shove latch while unused. Everything else is `speedbands_78`.

Our runs (organisers' physics, bench legs with mirrored braking, seed 42, IMU noise off):
- Hand-up suite (66 cases: hold 5.5-6.2 then step / ramp / jump to 6.0-7.0, organisers' floor, 0/6/12 kg), net change alone: falls 9/66 (`speedbands_78` 12/66); sideways drift over 3 s after the 6.5 hand-up mean 0.14 m, max 0.57 m (0.17 / 0.62).
- Brake ramp K2 on `speedbands_78` (27 brake cases): worst nose-down 11.2 deg (15.8), with attitude truth and no action delay 20.7 deg (42.9); falls 1/27 under the realistic sensors (same case as `speedbands_78`: 8.5 -> 0 with a sideways command at 6-7 m/s), 0/27 with attitude truth. Stop from 8.5 m/s 3.5 s (3.0 s).

This exact build has NOT been through our brake, roll-lock or arena suites yet; the numbers above are for its two parts separately.

sha256 final.pt e1310f26211d14c91858fd08c0a819477a73a1a75c2ad7b5349e4a1a1b6e37a3, deploy.yaml f0b744066cc00be03bf3ea3bed86fa3cf79d88e560071a74f61afb9c4df14716 (unchanged). 5,025,190 parameters.
