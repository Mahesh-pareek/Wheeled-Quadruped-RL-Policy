# speedbands_ee77A

`speedbands_77` with a braking fix: new switching settings plus three retrained nets (trot, slow calm, slow shove).
Everything else is bit-identical to `speedbands_77`: the gallop at 6-6.5 m/s, the Stride sprint and every other layer.

**1. Switching (`variant.json`).**
- While braking, the speed command now falls at 1.5 m/s² below 6 m/s and 3 m/s² above it. In `speedbands_77` it fell at 6 m/s², much faster than the body actually slows (about 1-2 m/s²).
- A loaded brake no longer starts from the wheel-speed estimate (`load_wheel_margin` -1). That estimate reads 1-2 m/s too low while the legs step; it caused the 68° fall at 6 m/s with 10 kg high at the front-left.
- Result: the trot now hands back to the slow nets at a true speed of 2.4-2.9 m/s. In `speedbands_77` it handed back at 3.2-4.2 m/s.

**2. Brake training.**
- Each net is warm-started from its `speedbands_77` weights. For the trot, the training checkpoint round-trips to 77's export bit for bit.
- Episodes start with a frozen neighbour driving at speed (sprint, 6 m/s gallop or slow net for the trot; the trot for the slow nets), which then hands over in a brake.
- Added rewards: penalise nose-down pitch beyond 8°, penalise deceleration beyond 2.5 m/s², reward steady deceleration near 1.5 m/s².
- Step 2: brake states only (60 % hand-over episodes). Trot 300 iterations, slow nets 200.
- Step 4: all conditions combined, 400 iterations (35 % hand-over episodes; the rest is each recipe's full mix of payloads, ground types, shoves and turns).

| net | in this build |
|---|---|
| trot (2.8-6 m/s) | step 2 + step 4 |
| slow shove | step 2 + step 4 |
| slow calm | step 2 only (its step 4 run finished after this build) |

**Brake tests.** Organisers' floor and physics, bench legs, seed 42, Mahony attitude filter, 5 ms delay. The robot brakes to 0 at 10 s, from 4, 5, 6, 7 and 8.5 m/s, with 5 loads each (0 kg, 5 kg, 10 kg centre-high, 10 kg front-left-high, 12 kg): 25 cases.

| | `speedbands_77` | this build |
|---|---|---|
| falls | 1 (6 m/s, 10 kg front-left high, 68°) | **0** (same case: 9.8°) |
| brakes past 17° nose-down | 4 | **0** |
| worst nose-down | 68° | **16.0°** |
| hand-back speed | 3.0-3.6 m/s | 2.6-2.9 m/s |
| stopping distance from 6 m/s, 0 kg | 6.7 m | 11.8 m (gentler command ramp) |

**Other checks.** pc-b's load suite, 12 roll-lock start-ups and the 0 → 8.5 m/s dash.
- The 0 → 7 m/s jump at 0 kg no longer falls (best 2 s speed 7.3 m/s).
- The 0 → 8.5 m/s dash: best 2 s speed 6.4 m/s, against 3.9 m/s for `speedbands_77`.
- Steady speed at 0, 6 and 12 kg is the same as `speedbands_77` or 0.1-0.2 m/s faster.
- **New regression:** the stick 0 → 4 m/s in 4 s at 0 kg now roll-locks at 2.2 m/s.
- **Still falls:** the stick 0 → 7 m/s in 7 s at 12 kg (it also falls with `speedbands_77`).

**DriveLab, protocol v7, pc-c's 886-case selection.**
- Harness: `drivelab/version-2` @ 934b065, unmodified, run on the cluster.
- This build: 55 tipped, 73 any fall, 56 self-collision.
- Most tips are 25° ramp turns and payloads (blocks A3, B and C).
- `speedbands_77` on the same cases and harness: still running; I'll post its numbers.

sha256: `final.pt` 3ea5bdacfb606c2d868f56eaeaf5c924861986a88311e2c630c45d8902fddafb, `deploy.yaml` f0b744066cc00be03bf3ea3bed86fa3cf79d88e560071a74f61afb9c4df14716 (`speedbands_77`'s, unchanged). 7,370,002 parameters.
