# Model card: payload-sprint v1 (H2p1r3)

**What it is.** `final.pt` is one TorchScript controller. Input: 360 proprioceptive values (6 frames × 60: commands,
gyro, projected gravity, joint positions and speeds, last action, pose command). Output: 16 actions (12 leg position
targets, 4 wheel speed targets), one call every 20 ms. It has no privileged inputs.

It is PR #28's stability alternative (P5) with three changes:
1. The sprint network is replaced. It is PR #35's sprint (rf2_s3 model 3996) trained for 1,102 more PPO iterations with
   payloads of 0–10 kg (`STRIDE_PAYLOAD_MAX=10`) and every other setting unchanged. The result is run `pl_p1`,
   model 5098, shipped as `final_weights.pt`.
2. The sprint gate is opened as in PR #35: confidence threshold 0.9 → 0, recovery-confidence threshold 0.35 → 0.
3. The sprint fades in over 1 s instead of 0.4 s (`sprint_rise` 0.02).

The other 15 network instances, every switching block, the torque-window clamp and `deploy.yaml` are PR #28's, byte
for byte.

```
P5 tree (PR #28)   ──┐
PR #35 sprint m3996 ─┴─ + 3 debug-queue links, payloads 0–10 kg ─→ pl_p1 m5098 ─→ swap into sprint slot ─→ final.pt
                                                                                  + open gate, 1 s fade
```

| Speed command | What drives |
|---|---|
| below 1.5–2.5 m/s | slow calm / shove nets |
| 1.5–6.5 m/s | gallop net |
| from 6.5 m/s | Stride tree: stop-trained and moving actors, robust net, pose net; the sprint blends in from 7 to 7.5 m/s and drives above that |

Guards (tilt, roll/pitch rate, gravity–gyro mismatch) cap the command and hand over to the recovery net for 3 s. The
outermost clamp keeps every leg target inside the measured motor torque window, 25 ms ahead at speed.

**Training of the new network.** rsl_rl PPO on mjlab:
- 4,096 envs, physics 2.5 ms × 8, seed 42;
- lr 8e-5, clip 0.1, entropy 5e-4, symmetry loss 0.1;
- realistic sensing (IMU filter, gyro bias, actuator and observation delay) on mixed surfaces;
- PR #35's risk terms: brake lanes, wheel under hip, joint-speed margin, flat orientation.

Payload per episode:
- none in 65 % of episodes;
- otherwise 0–10 kg, half of those at exactly 10 kg;
- centre of mass ±7 cm in x/y and +14 cm in z.

The three links ran from iteration 3996 to 4300 (timeout), 4699 and 5098.

**Evaluation.** PR #22 back-tester @ `4cca37f` + PR #32 patch, with the organisers' physics, the measured motor curve
and fall rule "either". Results are on the team's 21-case realistic suite:

| | H2p1r3 (this) | P5 (PR #28 alt.) | H2 (PR #35 sprint in P5) |
|---|---|---|---|
| safe, 6 seeds × real + hard sensing | **252/252** | 252/252 | 251/252 |
| mean speed score, real | **5.39–5.68** | 4.82–4.97 | 5.14–5.47 |
| flat 100 m, real, seed 42 (6-seed mean) | **16.61 s** (17.09 s) | 19.50 s | 16.53 s |
| 10 kg suite, 36 runs | 34/36 | 36/36 | 14/18 (s42) |
| worst tilt | 31.8° | 18.5° | 37.1° |

Sensing presets:
- **real**: hardware noise, Mahony kp 0.5, 5 ms action delay.
- **hard**: 10 ms action delay, 5 ms observation delay, kp 1.0.

Ideal sensing (true attitude, no noise, no delay; seeds 42 and 7): H2p1r3 42/42 safe, score 5.55–5.61, 100 m
15.3–16.8 s. P5: 42/42, 5.18–5.19, 17.4–17.5 s. PR #35: 42/42, 6.14–6.28, 13.6–13.8 s. PR #35 is faster when
sensing is clean, but safe in only 34 of 42 hard-sensing cases. This policy has no failure under any of the three
presets.

**Limits.**
- The sprint gait rolls more than P5's: about 7° RMS against 3°, and a mean worst tilt of about 20° against 13°.
  Tilt-penalty arms of 4–30× did not fix this without failures.
- At 10 kg it fails 2 of 36 runs (−5° slope and 5° cross-slope, seed 42).
- No Raspberry Pi 4 timing yet. It runs 16 network instances per call; Mac single thread mean 5.5 ms, measured while
  the machine was loaded.
- No 250 N push case in the suites.
- It does not export to ONNX (`aten::searchsorted`), like every team candidate.

**Checksums (sha256).**
- `final.pt` `465020ab779253f103a9cf4367041e657f4cf9697e255026bdf7b43e6483081e`: the evaluated file `f8238a56…87f4a1`
  with its `*.debug_pkl` members removed; actions identical.
- `final_weights.pt` `a6b34cb1d9436475c5b96f08b7008467120e2cc76eea2c0248a228cf11ae9bc6`.
- `deploy.yaml` `f230fa8fa4c1ccf98a14efca31ac3cb682fdfbd1e680569513e2ac5be6dbe894`.
- `agent.yaml`: the final link's `params/agent.yaml`.

Everything needed to rebuild, retrain and re-evaluate is in [`payload_sprint/`](../payload_sprint/README.md):
- [`architecture/FINAL_ARCHITECTURE.md`](../payload_sprint/architecture/FINAL_ARCHITECTURE.md);
- [`RECONSTRUCTION_PROCEDURE.md`](../payload_sprint/RECONSTRUCTION_PROCEDURE.md).

The upstream records are at their PR #28 and PR #35 paths in this repository.
