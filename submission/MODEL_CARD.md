# Model card: it16_c model_1500, DHAV-Hy high-speed locomotion

A forward-speed policy for the DHAV-Hy wheeled quadruped. It is **it16_c model_1500**, a PPO fine-tune of it11_b model_600 (the previous submission). The fine-tune trains full-stick sprints from standing, anchors the actor to the donor early on, and adds a wheel pre-spin term. The export is the same as for it11_b600: a heading integrator inside the TorchScript, a +12 boost to the integral gain, and exact left/right mirror symmetrization. The deploy forward limit is raised to 6.0 m/s.

## Overview

- **Task:** `xTerra-Mjlab-Velocity-Sprint-Dhav1w-Phase1`, registered by `iterations/it16_sprint/register.py`. The env is it14_hwlimits's, which is it10_heading's env plus the it14 reward terms. Only the stance term is switched on.
- **Robot:** DHAV-Hy, 16 DoF: 12 leg joints (FL/FR/RL/RR × hip, thigh, calf) and 4 driven wheels.
- **Algorithm:** rsl_rl PPO (rsl-rl-lib 5.4.0) with a mirror-symmetry loss (coefficient 0.5) and an anchor loss toward the donor actor (`iterations/it16_sprint/rl.py`).
  - Actor and critic are MLPs `[512, 256, 128]` with ELU activation.
  - Initial learning rate is 1e-4, with the adaptive-KL schedule (`desired_kl` 0.01).
  - 5 epochs, 8 minibatches, γ 0.99, λ 0.95, clip 0.2, entropy 0.002. The action std is capped at 0.9 and is not reset from the donor.
- **Control:** 50 Hz. Leg joints take position targets with scales of 0.125 for the hip and 0.25 for the thigh and calf. Wheels take velocity targets at 10 rad/s per unit, clipped to ±45 rad/s.

## What changed from it11_b600

Gait analysis of it11_b600 found two things. It holds a 6.2 m/s flying trot, and it loses about 1.5 s of the 100 m to accelerating from standing. Training never showed it that start. Commands resample every 2.5 s, 75% of them come within ±1 m/s of the current speed, and episodes last 14 s. it16 (`iterations/it16_sprint/README.md`) changes that:

| Component | Setting | Purpose |
|---|---|---|
| Sprint lane | `XT16_SPRINT=0.3`, band 1.0, 20 s episodes | 30% of envs hold a full-stick command from standing |
| Anchor to the donor | `XT16_ANCHOR_W=1.0`, decaying to 0 over 1500 iterations | Every earlier fine-tune drifted into a slower gait |
| Initial learning rate 1e-4 | `XT16_LR` | At 1e-3, the first update moved the donor's action mean by an MSE of 0.074 |
| Wheel pre-spin | `XT16_W_SPIN=-0.1` | Penalizes (hub speed − rim speed)² while a wheel is airborne and within 4 cm of the ground, to remove braking at touchdown |
| Forward ceiling 6.5 m/s | `XT10_X_MAX=6.5` | Trains above the deploy command |
| Stance term | `XT14_W_STANCE=-2` | Fixes the zero-command crouch |
| **No calf constraint** | `XT15_ENABLED=0` | This is variant c. Variants a and b add CaT on the calf, and both collapsed into a slow gait of about 21 s |

The rest of the env and rewards are it11_b's: heading hold, yaw-rate error, wheel clearance, self-collision and lateral collision terms, the relative progress cap, ±4 cm COM randomization and pushes up to 1.1 m/s. `iterations/it16_sprint/launch.sh` has the full knob set.

### Lineage

```
it9_e model_1499 --> it10_sfw model_500 --> it11_b model_600   (as in PR #8; code and checkpoints under iterations/it10_heading/)
  --raw warm start, also the anchor target-->
it16_c: run 2026-11-05_19-34-47, model_1500 (sprint lane, anchor, pre-spin, stance, no CaT)
  --make_submission: +12 gI, mirror symmetry, vx [-0.5, 6.0]; strip_debug-->
submission/final.pt
```

## Training

- **Env:** 4096 parallel envs. Episodes last 20 s, with 0.005 s physics steps and decimation 4. Procedural terrain comes from mjlab's generator, configured in `env.yaml`. There are no terrain asset files.
- **Run:** one 4 h job (`iterations/it16_sprint/train_sprint.pbs`), seed 42, budget 7000 iterations. It reached about iteration 3000 and saved every 100.
- **Why model_1500:** the anchor reaches zero at iteration 1500. Every 500 iterations the in-job eval ran a 100 m full-stick dash from standing at 5.5 m/s. model_1500 was the fastest 0 kg checkpoint. Later checkpoints collapsed into the slow gait: model_3000 ran 20.41 s.
- **Stack (`requirements.txt`):** mjlab 1.5.3, MuJoCo 3.10.0, MuJoCo-Warp 3.10.0.3, Warp 1.15.0, rsl-rl-lib 5.4.0, PyTorch 2.13.0, NumPy 2.4.6, Python 3.12.

The run folder `iterations/it16_sprint/runs/2026-11-05_19-34-47_it16_c/` holds model_1500 and its `params/`. The warm start is `iterations/it10_heading/runs/2026-11-05_05-07-07_it11_b/model_600.pt`, byte-identical to the file used in training.

## Interfaces

These are unchanged from it11_b600.

- **Actor input:** 360 dims, the stock contract in `deploy.yaml`.
- **Action:** 16 dims, interleaved per leg (FL, FR, RL, RR; hip, thigh, calf, wheel).
- **The policy is stateful.** `final.pt` keeps the heading integrator state as TorchScript buffers. It must be called exactly once per 50 Hz control step, in order, at batch size 1. This is declared under `policy_state` in `deploy.yaml`. A converter that drops module buffers loses heading hold silently.
- **Network inside `final.pt`:** a 372-input rsl_rl MLP (360 inputs plus 12 heading-feature columns), wrapped by `HeadingWrapper` and the symmetrizer. `final_weights.pt` is that MLP's checkpoint with +12 gI.
- **Deploy velocity limits:** vx [−0.5, 6.0] m/s, vy ±0.5, ω_z ±1.0. Training covered vx up to 6.5. At 6.0 the 0 kg dash is 0.25 s faster than at 5.5 (17.05 s against 17.30 s), and the 5 kg dash is also faster (18.81 s against 18.95 s).

## Artifacts

| File | What | SHA-256 |
|---|---|---|
| `final.pt` | TorchScript policy, stateful, debug members removed | `0e661b739f39bd249b55d86d60e60e5ce76bc3a535368cddada8c9eca6915b1e` |
| `final_weights.pt` | model_1500 with +12 gI, optimizer state removed | `9e7b251a47f42bbcd6ba2c6e936048a7b3384075afc7ac4b6004474e4879961c` |
| `deploy.yaml` | deploy contract (schema v2) | `fe338a9a61ef270bba6a90e4de10b2ebfd949b0d5cabe4f4ad6ee8c45f4fd6c3` |
| `agent.yaml` | runner config, identical to the run's `params/agent.yaml` | `4dad99b3a5d7273534531c3215b5bf71d9b8811ed4fe838014b671cf152ad4b2` |
| run `model_1500.pt` | raw training checkpoint | `c5dcfbd32f0cbd4359c4fc2e844fc036b1b77a5cc2abb56dd89b404258ece216` |

The run's `params/deploy.yaml` and this `deploy.yaml` differ only through export:

- `heading_feat` moves inside `final.pt`, so the per-frame observation goes from 62 to 60.
- vx is narrowed from [−6.5, 6.5] to [−0.5, 6.0].
- `policy_state` is added.

## Evaluation

These results are local simulation with the backtester (seed 42). They are simulator proxies, not official scores. The in-job evals ran 100 m full-stick dashes from standing on flat ground, twice each: once with the training motor law, and once with `--overspeed-torque coast` (no torque above no-load speed).

| Dash | it11_b600 | **it16_c m1500** |
|---|---|---|
| 0 kg, command 5.5 | 17.66 s | 17.30 s |
| 5 kg, command 5.5 | 21.18 s | 18.95 s |
| 0 kg, command 6.0 (deploy) | — | **17.05 s** (coast 17.03 s) |
| 5 kg, command 6.0 (deploy) | — | **18.81 s** (coast 18.45 s) |
| Calf peak / no-load, training motor law, command 6.0 | 1.086 (at 5.5) | 1.086 at 0 kg, 1.095 at 5 kg |
| Knee past the extension stop, training motor law | — | 0.00 rad |
| All dashes safe | yes | yes |

The PR evaluation adds the full scorecard, the terrain holdouts and the hardware audit. Those results are posted on the PR.

## Known limitations

- **Calf overspeed.** The calf peaks about 9% above its 9.52 rad/s no-load speed, all of it in late swing. The calf was not constrained in this variant. Under the coast motor law, the calf reaches 1.32× at 0 kg and 1.47× at 5 kg, and the knee goes up to 0.10 rad past its −0.86 stop.
- **The stateful contract** is carried over from it11_b600 and still needs to be confirmed with the organizers.
- **Gait collapse after the anchor is released.** The run's later checkpoints are slower. Do not substitute them without an eval.
- **Not tested:** slopes, actuator latency beyond one tick, motor-strength or PD-gain randomization, and real hardware.

## Provenance

Config and code are in this repository (`iterations/`). The training code was developed on a fork of the challenge repository whose robot model is identical to this `main`. Robot description (MJCF/STL/URDF): xTerra Robotics.
