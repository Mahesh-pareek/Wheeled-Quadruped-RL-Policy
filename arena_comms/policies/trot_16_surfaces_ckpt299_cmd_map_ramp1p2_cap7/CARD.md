# trot_surf299_map_r1.2: free-wheel trot net, surface-mix fine-tune (checkpoint 299), command map, command ramp 1.2 m/s/s, forward command capped at 7, wheel clip 33

Network: 1024-512-256 ELU free-wheel trot net (372 inputs = 6 steps x 62, 16 actions, about 1.04 M actor parameters).

Training:
- fine-tuned 300 iterations from trot_payload_299;
- same knobs (payload on 60 % of resets, up to 12 kg) plus one change: a grass/gravel surface mix;
- 0-300 N shoves, bench leg-motor model, wheel-speed penalty from 31 rad/s.

Wrappers inside policy.pt (debug info stripped), outermost first:
1. **Command map** (fixes tracking without retraining). A piecewise-linear map of the forward command, fitted to the net's measured speed curve: 0->0, 1->0.79, 2->1.66, 3->2.48, 4->3.26, 5->4.1, 6->6.0. It is the identity at or above 6 and for commands <= 0.
2. Forward command capped at 7.0 m/s.
3. Forward command rise limited to 1.2 m/s/s.

deploy.yaml: wheel clip +-33 rad/s.

sha256: policy.pt 8fa803edf6236f29e25fd4138717a1a1cef1d17f38d7bafd187d30ce90ca1c97, deploy.yaml f0b744066cc00be03bf3ea3bed86fa3cf79d88e560071a74f61afb9c4df14716

Laptop scorecard (same 8 cases and settings as trot_payload_299; `zz_view_roll.xml`, bench leg motors, mirrored braking, IMU noise off). **All 7 pass.**

| criterion | result | bar | pass |
|---|---|---|---|
| falls | none | none | yes |
| pitch (start and steps) | <= 6.6 deg (brake 10.9) | <= 10 deg | yes |
| leg motor saturation | 14.1 % of steps | <= 15 % | yes (borderline) |
| no lock, dips | no lock (12 kg sudden start reaches 5.82 m/s), dips <= 0.18 | no lock, <= 0.5 | yes |
| speed tracking at cmd 3 / 4 / 5 | 2.93 / 4.05 / 5.04 m/s (error 0.07) | error <= 0.3 | yes |
| cmd 7 | 6.03 m/s held (sudden starts 6.16-6.18, peak 6.4); cmd 6 gives 5.80 | >= 6.0 | yes |
| time to 5 m/s after a sudden cmd 7 | 4.5-4.8 s | <= 5 s | yes |

Other tests:
- 7 -> 3 -> 6 gives 2.92 / 5.76 m/s.
- Turn 0.5 rad/s at 5 m/s tracks 0.49.
- Sideways 0.5 m/s gives 0.53 m/s.
- Grass / gravel at cmd 7: 6.10 / 5.84 m/s, no fall.
- Slope + push suite (54 cases, IMU noise off): 1 fall (25 deg downhill at 5 m/s); 2 unsafe (25 deg downhill at 3 m/s on low grip; 300 N push standing with 12 kg offset). Every push at speed survives.
- 9-case turn suite (+-0.5 / 1.0 rad/s at 3 / 5 / 6.5 m/s, 12 kg at 1.0, turn reverses at 15 s): **1 fall**, at 6.5 m/s and 1.0 rad/s with 12 kg. The 5 m/s 12 kg case tilts 23.9 deg. trot_rollbank_100 had 0 falls on this suite. Turns at speed with payload are the known weakness.
