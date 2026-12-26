# trot_payload_299_cmdramp_cap7: free-wheel trot net, payload fine-tune (checkpoint 299), command ramp 1.0 m/s/s, forward command capped at 7, wheel clip 33

Network: 1024-512-256 ELU free-wheel trot net (372 inputs = 6 steps x 62, 16 actions, about 1.04 M actor parameters),
fine-tuned 300 iterations from trot_track_100 with one change: payload on 60 % of resets (was 35 %; up to 12 kg, CoM within
+-8.4 cm x/y, 0.10-0.268 m z). Everything else as trot_track_100: 0-300 N shoves every 4-8 s, bench leg-motor model in
training, wheel-speed penalty from 31 rad/s.
Wrappers inside policy.pt (debug info stripped): forward command capped at 7.0 m/s; forward command rise limited to 1.0 m/s/s.
deploy.yaml: wheel clip +-33 rad/s.

Laptop scorecard (8 cases; bench leg motors, mirrored braking, IMU noise off, encoder noise on, 5 ms delays):

| criterion | result | bar | pass |
|---|---|---|---|
| falls (steps 1-7 + brake, 3 sudden 0 -> 7 starts, 12 kg sudden start, 7 -> 3 -> 6, turn 0.5 rad/s at 5 m/s, sideways 0.5 m/s at 3) | none | none | yes |
| pitch (start and steps) | <= 7.4 deg (brake 10.0) | <= 10 deg | yes |
| leg motor saturation | 12 % of steps | <= 15 % | yes |
| no lock, dips | no lock (12 kg sudden start reaches 5.53 m/s), dips <= 0.15 | no lock, <= 0.5 | yes |
| speed tracking at cmd 3 / 4 / 5 | 3.33 / 4.75 / 5.19 m/s (error 0.75) | error <= 0.3 | no |
| cmd 7 | 5.58 m/s (peak 6.07) | >= 6.0 | no |
| time to 5 m/s after a sudden cmd 7 | 5.2-5.8 s | <= 5 s | no |

Other: 7 -> 3 -> 6 gives 3.33 / 5.71 m/s; turn tracks 0.49 rad/s at 4.56 m/s; sideways 0.48 m/s; lateral drift 0.6 m.
Versus trot_track_100: fixes the 12 kg sudden-start lock (was 2.29 m/s); overshoots more at 3-5 and is ~0.15 m/s slower at cmd 7.
Not run yet: push/payload suite (54 cases) and the full DriveLab report.
