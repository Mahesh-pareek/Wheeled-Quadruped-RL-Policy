# trot_rollbank_100_cmdramp_cap7: free-wheel trot net, rolling-bank fine-tune (checkpoint 100), command ramp 1.0 m/s/s, forward command capped at 7, wheel clip 33

Network: 1024-512-256 ELU free-wheel trot net (Stride observation layout, 360 inputs per step, 16 actions), fine-tuned 100
iterations from trot_track_100 with one change: 30 % of resets start from recorded slow-net rolling states (1.8-3.4 m/s, wheels
spinning) with a forward command of 4.5-7 m/s, so the net learns to leave the ~2.35 m/s rolling lock. Everything else as
trot_track_100 (payload up to 12 kg on 35 % of resets, 0-300 N shoves every 4-8 s, bench leg-motor model, wheel penalty from 31 rad/s).
Wrappers inside policy.pt (debug info stripped): forward command capped at 7.0 m/s; forward command rise limited to 1.0 m/s/s.
deploy.yaml: wheel clip +-33 rad/s. Raw checkpoint: arena_comms/training/trot_rollbank_100/.

Laptop checklist (8 cases; bench leg motors, mirrored braking, IMU noise off, encoder noise on, 5 ms delays):

| criterion | result | bar | pass |
|---|---|---|---|
| falls (steps 1-7 + brake, 3 sudden 0 -> 7, 12 kg sudden 0 -> 7, 7 -> 3 -> 6, turn, sideways) | none | none | yes |
| pitch (start and steps) | <= 7.5 deg | <= 10 deg | yes |
| leg motor saturation | 9.5 % of steps | <= 15 % | yes |
| no lock, dips | no lock (12 kg sudden start 5.64 m/s), dips <= 0.22 | no lock, <= 0.5 | yes |
| speed tracking at cmd 3 / 4 / 5 | 3.13 / 4.30 / 5.40 m/s (error 0.40) | error <= 0.3 | no |
| cmd 7 (mean over the hold) | 5.63 m/s | >= 6.0 | no |
| time to 5 m/s after a sudden cmd 7 | 6.0-6.2 s | <= 5 s | no |

Cmd 6 in the step test: max 5.76, held 5.63 m/s; cmd 7: max 5.85. 7 -> 3 -> 6: 3.13 / 5.55. Turn 0.49 rad/s at 4.13 m/s.
Versus trot_payload_299: tracking error 0.40 (was 0.75), cmd 7 5.63 (5.58), saturation 9.5 % (12 %); slower to 5 m/s (6.0-6.2 s vs 5.2-5.8 s).
Not run yet: push/payload suite and the full DriveLab report.
