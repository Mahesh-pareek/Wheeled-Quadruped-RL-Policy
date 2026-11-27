# Model card: riskfix v1 (PR #27 package with a retrained sprint actor and a retrained baseline actor)

`final.pt` is PR #27's `final.pt` (stride-hwfaith v1, `ffae78d`; card kept at
[`risk_fixes/PR27_MODEL_CARD.md`](../risk_fixes/PR27_MODEL_CARD.md)). Exactly two of its networks are replaced by
[`risk_fixes/build/swap.py`](../risk_fixes/build/swap.py):

| Network in `final.pt` | Drives | Replaced by |
|---|---|---|
| `fast.m.sprint.expert` (4-layer MLP) | requests above the sprint hand-off (about 6–7 m/s) | `final_weights_sprint.pt` = `rf2_s3/model_3996.pt` |
| `fast.m.baseline.nominal` (4-layer MLP) | from the slow net's hand-off (2.5 m/s rising, 2.0 m/s falling) up to the sprint hand-off (7–7.5 m/s), and reverse and pose commands at any speed: every turn, curb and slalom above 2.5 m/s and the end of every stop | `final_weights.pt` = `rf4_b6/model_1996.pt` |

Nothing else changes: same 177 tensors, and the other 175 are bit-identical to PR #27. The router, classifiers, open
sprint gate, InputClip, heading filters, guards and the command ramp (5 m/s² up, 3 m/s² down) are all PR #27's.
`agent.yaml` is byte-identical to PR #27's. `deploy.yaml` is too, except for the measured best-2-s speed in its header comment. The observation and action contract is PR #17's:
360 inputs (60 per frame × 6 frames), 16 actions, 50 Hz, no privileged inputs.

The whole tree is written out in [`policy/`](../policy/README.md): each of its 12 networks once in `policy/nets/`, the
switching in `policy/blocks.py`, every setting in `policy/tree.py`. `python -I policy/build.py /tmp/out --check
submission/final.pt` rebuilds it with action difference 0.

## Why: the sim-to-real risks in PR #27's videos

On 26–27 Nov we filmed PR #27 on a 7-case risk suite (`risk_fixes/eval/suites/risk.json`: brake from 8.5 m/s,
5 kg off-centre payload, turns at 5 and 6 m/s, a slalom, a 10 cm curb at 5 m/s, a tussock dash). We listed every
behaviour that would worry us on hardware: turns on one or two wheels, leg flings while braking, galloping at speed,
tucked hips, payload roll, motors past the measured corner speed, brake drift, and curb roll. The full list, with
evidence and status, is [`risk_fixes/RISK_REGISTER.md`](../risk_fixes/RISK_REGISTER.md).

The register showed that two different networks are responsible. The sprint actor handles the dash and the start of
braking. PR #17's baseline actor, which PR #27 never retrained, handles every turn, curb and low-speed case. So
riskfix retrains both.

## Training

rsl_rl PPO in mjlab on the Stride task, 4096 environments per link on an A100, resumed link by link. The training code
is PR #27's, with the riskfix knobs added in place (`motor_curve_sprint/training/iterations/`, plus `commands.py` in
`stride_v3/iterations/stride_control/`; every knob is off unless set). Each link's settings are in
`risk_fixes/training/runs/<run>/experiment.json` (`campaign_variables`, and the sha256 of every task file it ran with) and
`it28_dynamics.txt`; the two shipped links (rf2_s3, rf4_b6 21:16) also keep their resolved `params/`. The full run folders
(source snapshots, logs, every checkpoint) stay in the campaign's cluster folder. Every link also keeps PR #27's full recipe: 60 % of episodes on a measured-motor-curve
blend, realistic sensing (IMU filter, gyro bias, actuator and observation delay), mixed surfaces, the thigh /
trunk-corner clearance term, and smoother actions.

**Sprint actor** (arms and the SPRINT recipe in `risk_fixes/training/hpc/launch_rf.sh`):

| Link (run folder) | Iterations | What changed |
|---|---|---|
| start | – | PR #27's `final_weights.pt` (`r6_a/model_2998.pt`) |
| `2026-11-27_01-15-36_rf1_s1` | 2998 → 3497 | brake lanes: 25 % of forward episodes ramp the command down at 3 m/s² after 2–10 s, like the deploy ramp (`STRIDE_BRAKE_FRAC=0.25`); wheel touches down under the hip (`STRIDE_WHEEL_HIP=20`); hips near zero (`joint_deviation_hip −0.5`) |
| `2026-11-27_02-01-10_rf2_s3` | 3497 → 3996 | the risk terms scaled up about 10×, because in round 1 they were about 3 % of the reward: four-wheel support penalty 5 (`STRIDE_AIR_DWELL=5`), wheel-under-hip 100, hips −2, joint speed margin from 0.6 × no-load (measured corner + 10 %) at −2, flat orientation −10, NaN guard |

**Baseline actor** (arms and the BASE recipe in `launch_rf.sh`):

| Link (run folder) | Iterations | What changed |
|---|---|---|
| start | – | PR #17's baseline actor, extracted into a training checkpoint by `risk_fixes/build/extract_baseline.py` (`training/ckpts/baseline_warm.pt`) |
| `2026-11-27_01-18-16_rf1_b1`, `2026-11-27_01-51-03_rf1_b1` | 0 → 200 → 499 | carving lanes: 30 % of moving episodes get a forward command with a 1 rad/s turn (`STRIDE_CARVE_FRAC=0.3`); four-wheel support 0.5; wheel-under-hip 20; hips −0.5 |
| `2026-11-27_02-16-24_rf2_b3` | 499 → 998 | + curb-like terrain: 30 % of tiles are 2–10 cm box grids (`STRIDE_STEPS=0.3`); flat orientation −10 |
| `2026-11-27_02-57-47_rf3_b5` | 998 → 1497 | wheel-under-hip off (it caused R11, below); same-side axle distance at least 0.30 m, weight 1000 |
| `2026-11-27_21-16-27_rf4_b6`, `2026-11-27_22-17-49_rf4_b6` | 1497 → 1996 (+ 1 iteration) | **same-side clearance** (`XTC_W_SS=-2`): a graded penalty on the 32 front/rear calf and wheel geom pairs of each side (FL–RL, FR–RR), starting 5 cm before contact |

`XTC_W_SS` is new in `motor_curve_sprint/training/iterations/self_clearance.py`. It reuses that file's batched gap code, which was
already checked against `mj_geomDistance`, on the same-side subset of the pairs. `risk_fixes/tests/test_same_side_clearance.py`
checks two things: the subset gives exactly the full computation's values on random poses, and a hand-built 2.8 cm
wheel gap gives a penalty of 2.2 while a clear pose gives 0. The term is off unless `XTC_W_SS` is set, so rounds 1–3
ran unchanged. In training it averages −0.001 per step, so it shapes the few near-strikes rather than the gait.

Notes on the records:
- In resumed links, `experiment.json` records the launcher's default `warm_start` (PR #14's model_400). A resume
  ignores it and loads the previous link's checkpoint (the chunk log line "continuing from model_N").
- The identity scan removed a person's name from one comment in `env_cfg.py`,
  so that file's sha256 differs from the value in `experiment.json`. The code is unchanged.
- rf4_b6 was trained once (21:16, 1497 → 1996). A queue-retry mistake then started three more links of the same run.
  They wrote to separate folders, and the one used here (22:17) trained a single iteration from the 21:16
  `model_1996`. `training/ckpts/rf4_b6_link1_model_1996.pt` is that starting checkpoint.

**What did not help** (same evaluation): training the sprint longer from s3 (rf3_s7: +0.3 s per 100 m, no safer);
stronger braking and speed-margin terms on the sprint (rf3_s6: hard 20/21); a stronger baseline wheel-under-hip
push, weights 20–50 (fewer one-wheel turns, but the front wheel strikes the same-side rear wheel on the curb, R11); a
wider axle-distance target, 0.30 m at weight 1000 (rf3_b4: realistic 19/21); a 4× stronger same-side clearance
(rf4_b7: no better than −2 on hard); retraining the baseline without the risk terms (rf1_b0: 40° nose dive at the
curb, R10).

## Evaluation

All numbers come from PR #22's back-tester at the organisers' physics (`--physics organisers`), using
`risk_fixes/eval/eval_rf.sh` on the shipped package. Suites:
- `real`: 21 cases with realistic sensing (Mahony attitude, sensor noise, 5 ms delays).
- `hard`: `real` with 10 ms delays, a 5 ms observation delay and Mahony kp 1.
- `ideal`: the same 21 cases without realism.
- `risk` / `risk_real`: the 7-case risk suite with ideal / realistic sensing.

`vx` is the mean forward speed over cases, with unsafe cases counted as 0. The flat 100 m dash uses ideal sensing.

| Policy | Flat 100 m (s) / best 2 s (m/s) | real: safe, vx (s42 / s7) | hard: safe, vx (s42 / s7) | ideal: safe, vx | risk / risk_real |
|---|---|---|---|---|---|
| PR #27 | 13.76 / 8.48 | 21/21, 6.09 | 19/21, 4.64 / – | 21/21, 6.19 | 7/7 / 7/7 |
| s3 sprint + b5 baseline | 14.65 / 7.80 | 21/21, 6.05 / 21/21 | 19/21, 5.54 / 20/21 | 21/21, 6.19 | 7/7 / 7/7 |
| **this (s3 + b6)** | **14.64 / 7.81** | **21/21, 6.09 / 21/21** | **21/21, 6.01 / 20/21** | **21/21, 6.22** | **7/7 / 7/7** |

The only unsafe case left in any suite is the 10 cm curb at 3 m/s on `hard`, seed 7: front-left wheel against
rear-left wheel. It shows on the cluster's container only: the same run on a Mac (arm64, MuJoCo 3.10.0) is 21/21.
Cross-machine runs agree closely but not bit for bit (see `risk_fixes/RISK_REGISTER.md`). Raw `summary.csv` files are in `risk_fixes/eval/results/`. Per-risk numbers from the filmed risk suite are
in `risk_fixes/RISK_REGISTER.md`; the read-outs (`risk_fixes/eval/risk_report.py`) are in `risk_fixes/eval/risk_film/`.

## Known limitations

- **It is slower at the top end than PR #27.** Flat 100 m is 14.64 s against 13.76 s, and best 2 s speed is 7.81 m/s
  against 8.48 m/s. That is the price of the sprint's posture, wheels-down and speed-margin terms.
- **Still open:** motors past the measured corner speed (knee about 2.1×, R7, unchanged); 5 kg payload roll of about
  22° (R5); brake drift with realistic sensing of 1.8 m (R8); turns still on one or two wheels 13–26 % of the time
  (R1); a 19° nose-down pitch at the curb with realistic sensing (R9, worse than PR #27's 14°).
- The same-side clearance fix (R11) passes on seed 42 and fails once on seed 7. Hard-preset safety moves by 1–2 cases
  between seeds, so two seeds are a small sample.
- Not run: PR #17's arena levels, the scorecard, `real_p50` (measured-curve back-test), the hardware.

## Checksums (sha256)

- `final.pt` bc9a1ed9be8ff7bfea96f609cf2ffb4f7104b06e6c2c63bd800a33db64f01aec
- `final_weights.pt` eecb3f6ec98711169744d8a018d9032aa5480c59d7d62487247546f64991bdfc (`rf4_b6/model_1996.pt`, baseline)
- `final_weights_sprint.pt` 3bef83a4e9d5be6c12e9cc5814b9e8c6633ee08a9086b6cb1ff4652f79d3ca8c (`rf2_s3/model_3996.pt`, sprint)
- `risk_fixes/training/ckpts/baseline_warm.pt` 2d662cac8c91a1a0412a204d8231b82cea850e32b4ed9888f9523261151309a6
- `risk_fixes/training/ckpts/rf1_s1_model_3497.pt` e41438ea8ebaba9030bfcf178c7c9d0f7cc29900d1421638595b5f5cba99bb50
- `risk_fixes/training/ckpts/rf1_b1_model_200.pt` c35f66e662a4a9b4bcb079ffddcf4a5259c4b8152255182130709a2c7d1b2471
- `risk_fixes/training/ckpts/rf1_b1_model_499.pt` 0ff3f6bd6934f84f06ef35df702a8b9af1b0cf083f252359024f92560c4d5754
- `risk_fixes/training/ckpts/rf2_b3_model_998.pt` fd09d41fb9f88eef80ab591ed1f9fd0fb0f54f6f06a5f9b2ae0e98ee1ce4163e
- `risk_fixes/training/ckpts/rf3_b5_model_1497.pt` 779915249d5f61ae0833c7337660f80aa692f3d2008b7d0fbbd44fbfda166364
- `risk_fixes/training/ckpts/rf4_b6_link1_model_1996.pt` 99d134bbe66e59c65420590b6b7bf93d1fe913a963f32d8548df0c024c6b6848
- `risk_fixes/training/ckpts/r6_a_model_2998.pt` bffd0dff4d2e6cf68968317ece85cbafc12158759dc6bd4466d430ccd8ec8ac4 (PR #27's `final_weights.pt`, the sprint's start)
