# Model card: stride-hwfaith v1 (PR #17 router + hardware-faithful sprint actor + command ramp)

`final.pt` is PR #17's F2 router v3 (`b61dcc2`, card kept at
[`motor_curve_sprint/PR17_MODEL_CARD.md`](../motor_curve_sprint/PR17_MODEL_CARD.md)) with three changes, made by
`motor_curve_sprint/build/build.py` (not kept; the same tree is now rebuilt by [`policy/`](../policy/README.md)):

1. **Sprint actor.** The 4-layer MLP of PR #17's sprint expert (PR #14's `selected_sprint` model_400) is replaced by
   `final_weights.pt` (`model_2998.pt`, below). The adapter, the other 4 actors, the classifiers and every wrapper
   (InputClip, heading filters, tilt / body-rate / innovation guard) are unchanged.
2. **Sprint gate open.** `traction_gate.threshold` 0.9 -> 0 and `recovery_confidence_threshold` 0.35 -> 0. PR #17's
   sprint-confidence classifiers reject this actor's gait even with ideal sensing (PR #23 found the same for its
   sprint).
3. **Command ramp** (`motor_curve_sprint/build/ramp.py`, `policy_state.command_ramp` in `deploy.yaml`). The forward command
   the networks see starts at 0 at episode start and rises at most 5 m/s²; a release falls at most 3 m/s². This
   follows the organisers' 22 Nov note ("smooth start"). On full-strength motors most launch self-collisions
   disappear with it.

Observation and action contract are PR #17's: 360 inputs (60 per frame × 6 frames, `num_one_step_obs` 60), 16 actions,
50 Hz, no privileged inputs. `deploy.yaml` and `agent.yaml` are PR #17's files with the two gate values, the ramp block
and the header lines changed.

## Why: the measured motor curve

On 21 Nov the organisers shared the bench-measured leg motor curve (P50): hip/thigh
τ = min(38.71, 53.34 − 0.9759ω − 0.04997ω²) N·m, zero at 24.3 rad/s; knee ×2 torque, ½ speed. The evaluator keeps the
linear simulator law (40 N·m, 19.03 rad/s; knee 80 / 9.52), which is **weaker** than the measured motor at every speed.
With realistic sensing on the measured curve, PR #17, PR #26 and PR #23's sprint self-collide in 13–14 of 21 cases.
The usual failure is a front thigh hitting a trunk-corner box at speed. The robot is physically stronger than the
simulator, and those gaits were tuned to the weaker law.

## Training

rsl_rl PPO in mjlab on the Stride task (`motor_curve_sprint/training/iterations/stride_control`, PR #17's task with the
files below changed), A100, resumed link by link from the newest checkpoint. Every link's exact settings are in
`motor_curve_sprint/training/runs/<run>/experiment.json` (`campaign_variables`), `it28_dynamics.txt` and `params/`, with a
source snapshot.

| Link (run folder) | Iterations | Envs | What changed |
|---|---|---|---|
| warm start | – | – | PR #14 `selected_sprint` model_400 (= PR #17's sprint actor), `training/ckpts/pr14_sprint_model_400.pt` |
| `2026-11-23_01-49-42_hw_g` | 0 → 699 (fresh counter) | 1024 | flat, ideal sensing; 50 % of episodes blend each leg motor towards the measured curve (`STRIDE_HW_LAW=0.5`) |
| `2026-11-23_03-51-00_r3_a` | 700 → 1599 | 4096 | 60 % of episodes at 60–100 % of the way to the measured curve (`STRIDE_HW_LAW=0.6 STRIDE_HW_LO=0.6`); smoother actions (action_rate −0.04, smoothness −0.02) |
| `2026-11-23_05-11-18_r4_e` | 1600 → 2499 | 4096 | + realistic sensing: IMU tilt filter τ 0.3–2 s, gyro bias 0.02, actuator delay ≤ 4 physics steps, observation delay |
| `2026-11-23_08-14-48_r6_a` | 2500 → 2998 | 4096 | + mixed surfaces (level 0.7, 65 % nominal ground) + thigh / trunk-corner clearance penalty (`XTC_W_ST=-0.5`, `iterations/self_clearance.py`) |

Stage checkpoints are in `motor_curve_sprint/training/ckpts/`; launchers in `motor_curve_sprint/training/hpc/` (`launch_hw2.sh`
g, `launch_r3.sh` a, `launch_r4.sh` e, `launch_r6.sh` a).

Training code changes against PR #17's `stride_v3/iterations/stride_control`:
- `events.py`: `actuator_law_reset` draws a per-episode blend u of each leg DcMotor's saturation effort, no-load speed
  and effort limit, from the evaluator's law (u = 0) towards a linear fit of the measured curve (65.32 N·m stall,
  24.3 rad/s, 38.71 N·m plateau; knee ×2 / ½).
- `rewards.py`: `torque_saturation` (unused here) and a configurable `joint_speed_margin` onset (unused here).
- `env_cfg.py`: knobs above; `nan_detection` termination (a diverged env used to abort PPO); wires
  `iterations/self_clearance.py`.
- `observations.py`, `runner.py`: an optional privileged critic input with the motor blend (`STRIDE_LAW_CRITIC`, off
  for this policy); the it30 critic padding.
- `surfaces.py`: as in PR #23.
- `iterations/self_clearance.py`: newer than PR #17's copy; adds `spike_thigh_clearance` (`XTC_W_ST`), a penalty on
  the gap between every thigh geom and the 4 trunk-corner boxes, which is the measured-curve failure above.

Source snapshot note: the identity scan removed a person's name from one comment in `env_cfg.py`, so that file's
sha256 differs from the value recorded in `experiment.json`; the code is unchanged.

**What did not help** (all evaluated the same way): a penalty on torque past the curve; posture terms; a corner-speed
reward (organisers' "don't exceed corner speed", 9.9 rad/s hip/thigh, tried as a reward); a deploy-side torque clamp
on the simulator curve (21/21 safe but −1.3 m/s); more training on flat ground (faster, but safety on the measured
curve drifts down to 7–15/21); stronger clearance on flat ground; the motor-blend critic input (no better than plain
surfaces). Surfaces are what made the fast gait safe: the same checkpoint went from 15/21 to 20/21 on the measured curve
after 500 iterations on mixed surfaces, without losing flat speed.

## Evaluation

PR #22's back-tester at the organisers' physics (`--physics organisers`), `motor_curve_sprint/eval/eval_inner2.sh`. Suites:
`look` (9 cases from the 22 Nov notes, ideal sensing, includes the flat 100 m dash at 8.5 m/s), `real` (21 cases,
realistic sensing: Mahony attitude, sensor noise, 5 ms delays), `real_p50` (`real` with the leg motors on the measured
curve, `XT_ACT_LAW=p50`), `ideal` (the 21 cases without realism). `vx` = mean forward speed, unsafe cases count 0.

| Policy | Flat 100 m (s) / best 2 s (m/s) | real: safe, vx | real_p50: safe, vx (seed 42 / 7) | ideal: safe, vx |
|---|---|---|---|---|
| PR #17 v3 | 13.59 / 8.48 | 21/21, 4.70 | – | – |
| PR #26 | 13.55 / 8.48 | 21/21, 4.70 | 8/21, 2.10 | – |
| PR #26 + the same ramp | 14.00 / 8.48 | 21/21, 4.67 | 13/21, 3.02 / 14/21, 3.34 | 21/21, 5.64 |
| **this** | **13.76 / 8.48** | **21/21, 6.04** (both seeds) | **20/21, 4.85 / 19/21, 4.66** | **21/21, 6.28** |

Look suite: 9/9 safe on both seeds. Peak wheel force ≤ 3177 N (limit 4000). Raw `summary.csv`:
`motor_curve_sprint/eval/results/`.

## Known limitations

- Joint speeds still exceed the measured corner speed (worst 2.4× on `real`, 4.6× on `real_p50`), as for every policy
  on the board; calf peak 1.25–1.46× the simulator no-load speed.
- Remaining measured-curve failures: front-right / rear-right wheel contact on grass with 5 kg (seed 42); front-right
  thigh vs trunk-corner box on wet patches and a 6 cm root (seed 7).
- Without the ramp, PR #26 is 0.21 s faster over flat 100 m; best 2 s speed is the same.
- Braking side of the motor, battery sag, heating and the wheel motor curve are not modelled (no data).
- Not run: PR #17's arena levels, the scorecard, videos, hardware.

## Checksums (sha256)

- `final.pt` 4d3f5aed83228f16551841584e97624dd708c6f1ac577cb27575eb767ef440d8
- `final_weights.pt` bffd0dff4d2e6cf68968317ece85cbafc12158759dc6bd4466d430ccd8ec8ac4 (`r6_a/model_2998.pt`)
- `training/ckpts/pr14_sprint_model_400.pt` 5fff60e63af7a7b78fd13646476b85887de6d2ac290959db44a03129ca3a0894
- `training/ckpts/hw_g_model_699.pt` 9d3de31b2643756d6ec0d61c6eb82ac3c11d3db56dab23d8820a5de23de6eb47
- `training/ckpts/r3_a_model_1599.pt` fbf16c0a56b547fd0db4ee9e8b022851c729273cb8a3bd8ff49acb9dd21812c0
- `training/ckpts/r4_e_model_2499.pt` fcb31b7a0c30122058bad94084881d7e4763e3662ad90489e3cfdc1d7d45de69
