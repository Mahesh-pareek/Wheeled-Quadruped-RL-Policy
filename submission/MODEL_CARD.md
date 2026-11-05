# Model card: it11_b600_heading, DHAV-Hy high-speed locomotion

A forward-speed policy for the DHAV-Hy wheeled quadruped. It runs a leg gait with wheel assist and holds its heading on long straight dashes. It is it11_b model_600, a PPO fine-tune of an earlier legs-only policy. At export, three things are added: a heading integrator inside the TorchScript, a +12 boost to the integral gain, and exact left/right mirror symmetrization.

## Overview

- **Task:** `xTerra-Mjlab-Velocity-Heading-Dhav1w-Phase1`, registered by `iterations/it10_heading/register.py`.
- **Robot:** DHAV-Hy, 16 DoF: 12 leg joints (FL/FR/RL/RR × hip/thigh/calf) and 4 driven wheels.
- **Algorithm:** rsl_rl PPO (rsl-rl-lib 5.4.0) with a mirror-symmetry loss (coefficient 0.5). Actor and critic are MLPs `[512, 256, 128]` with ELU activation. Learning rate 1e-3 with the adaptive-KL schedule (`desired_kl` 0.01), 5 epochs, 8 minibatches, γ 0.99, λ 0.95, clip 0.2, entropy 0.003, and the action std capped at 1.0.
- **Control:** 50 Hz. Leg joints take position targets with scales hip 0.125 and thigh/calf 0.25. Wheels take velocity targets at **10 rad/s per unit** ("wheel assist"), clipped to ±45 rad/s.

## How it works

1. **Real wheel physics.** The earlier legs-only policies trained with wheel armature 20, which locks the wheel. This run uses the eval model's 0.01 (`LEGS_WHEEL_ARMATURE=0.01`), so the stance wheels roll as they do in evaluation.
2. **Wheel assist.** The wheel actions drive a velocity target. The warm start zeroes the actor's wheel output rows (`pad_ckpt.py --zero_wheel_out`), so training starts from the donor's exact gait. The legs are calf-limited (p95 8.7 of 9.52 rad/s at 5 m/s), so the extra speed comes from the wheels turning forward during the stride.
3. **Heading integrator** (`iterations/it10_heading/features.py`). A 6-frame MLP cannot see a 0.03 rad/s yaw bias under 0.8 rad/s of within-stride wobble. Two signals are built from e = ω_z(gyro) − ω_z(cmd): a leaky integral I (τ 4 s) and a low-pass E (τ 0.5 s). Both are gated off below 0.3 m/s commanded speed and ramp to full at 0.8 m/s, so turning in place keeps its earlier behaviour. In training they are an observation term (12 extra dims: 2 × 6 frames). In deployment, `HeadingWrapper` computes them inside `final.pt` from the standard 360-d input, so the observation contract is unchanged.
4. **Seeded PI prior.** Before training, the feature input columns are set to the yaw-rate columns × 6 (`seed_feat.py --gI 6`). The actor's existing yaw damping then acts as heading hold. At export, `--add_gI 12` adds a further 12 on top of the learned weights.
5. **Exact mirror symmetry at export:** a(x) = ½[π(x) + M π(M x)], where M is the left/right mirror and the heading features flip sign under it.
6. **Reward changes on top of the donor env** (`iterations/it9_straight`, `iterations/it10_heading/rewards.py`):
   - heading hold −2.5 (τ 8 s) and yaw-rate error −1.0
   - same-side wheel clearance −2.0 and self-collision −5.0 per pair
   - left/right wheel contact −5.0 per pair, with lateral wheel clearance shaping −1.0
   - directional progress capped at 1.15·|cmd| + 0.2, so low commands are not overshot

### Lineage

```
it9_e model_1499 (legs-only, circles)
  --pad_ckpt: wheel rows zeroed, std 0.6/0.3, +12/+2 input columns-->
it10_sfw: 500 iterations (real wheel, heading feature, wheel assist x10)
  --seed_feat gI 6-->
it11_b: run 2026-11-05_05-07-07, model_600 (gate, lateral collision terms, progress cap, COM +-4 cm, mirror 0.5)
  --make_submission: +12 gI, mirror symmetry, vx [-0.5, 5.5]; strip_debug-->
submission/final.pt
```

## Training

- **Env:** 4096 parallel envs. Episodes last 14 s, with 0.005 s physics steps and decimation 4. Commands resample every 2.5 s. A speed curriculum raises the forward cap from 4.5 to 6.0 m/s, and 0.5 m/s reverse is allowed.
- **Terrain:** procedural from mjlab's terrain generator: 10 × 10 tiles, 35% flat and 65% random rough (noise 0.005–0.10 m), with a terrain-level curriculum. There are no terrain asset files; the generator config is in `env.yaml`.
- **Randomization:** pushes up to 1.1 m/s in x/y, wheel friction 0.04–1.5, encoder bias ±0.015 rad, and a trunk payload (pseudo-inertia α −0.07 to 0.43, COM ±4 cm in x/y and −3 to +10 cm in z, resampled every 4–6 s, with 20% of envs kept at nominal).
- **Seed:** 1201. The run was configured for 1,800 iterations; the submission uses **model_600**. Later checkpoints slow down as the action std grows past about 0.8 (18.0 s at model_700, 21.0 s at model_1100).
- **Hardware:** one GPU per job, on a debug-queue chain of 29-minute jobs (`iterations/hpc/train_chunk.pbs`).
- **Stack (`requirements.txt`):** mjlab 1.5.3, MuJoCo 3.10.0, MuJoCo-Warp 3.10.0.3, Warp 1.15.0, rsl-rl-lib 5.4.0, PyTorch 2.13.0, NumPy 2.4.6, Python 3.12.

The commands for every step are in `iterations/it10_heading/README.md` ("Reproduce"). The run folder `iterations/it10_heading/runs/2026-11-05_05-07-07_it11_b/` holds model_600 and its `params/`, and both warm starts are in `iterations/it10_heading/warm/`.

## Interfaces

**Actor input: 360 dims**, exactly the stock contract in `deploy.yaml`. It is a 6-frame term-major history of command (3), base angular velocity (3), projected gravity (3), joint positions relative to default with wheels zeroed (16), joint velocities (16), last action (16), and base-pose command (3).

**Action: 16 dims**, interleaved per leg (FL, FR, RL, RR; hip, thigh, calf, wheel).

**The policy is stateful.** `final.pt` keeps the heading integrator state as TorchScript buffers. It must be called exactly once per 50 Hz control step, in order, at batch size 1. It resets on the first call, whenever the observation history is backfilled (episode start), or on `policy.reset()`. This is declared under `policy_state` in `deploy.yaml`. A converter that drops module buffers loses heading hold silently.

**Network inside `final.pt`:** a stock rsl_rl MLP with 372 inputs (360 plus 12 heading-feature columns), wrapped by `HeadingWrapper` (`features.py`) and the symmetrizer (`export_it10.py`). `final_weights.pt` is the checkpoint of that 372-input MLP. On its own, without the wrapper, it has no heading hold.

**Deploy velocity limits:** vx [−0.5, 5.5] m/s, vy ±0.5, ω_z ±1.0. Training covered vx up to 6.0 m/s. 5.5 was chosen because with a centred 5 kg payload, vx 6.0 is 1.1 s *slower* over 100 m.

## Artifacts

| File | What | SHA-256 |
|---|---|---|
| `final.pt` | TorchScript policy, stateful, debug members removed | `b866f3f9ba44f17d0dc73b33253a3716c10c21e4223b8f5d579f572468cfe9ce` |
| `final_weights.pt` | model_600 with +12 gI, optimizer state removed | `58545bb7fa60e38667422711725fc99899052011c5217897bb632629ed9e9c49` |
| `deploy.yaml` | deploy contract (schema v2) | `e3a4a649cb7e20c4712370e292eb35205c00e409e4052b34d15525eeab43479e` |
| `agent.yaml` | runner config, identical to the run's `params/agent.yaml` | `9eba5df4de0787b2eae126951527a7a79daac0162905f4c42ca2bf922c172069` |
| run `model_600.pt` | raw training checkpoint | `6f43df6c551e38e5f3c154cccf7791088462e3cedf370a40ed544166f97e2ba0` |

The run's `params/deploy.yaml` and this `deploy.yaml` differ in only three places, all from export:

- `heading_feat` moves inside `final.pt`, so the per-frame observation size goes from 62 to 60.
- vx is narrowed from the training range [−6, 6] to [−0.5, 5.5].
- `policy_state` is added.

Joint order, PD gains, action scales and clips are unchanged.

## Evaluation

Local simulation on the 4 Nov 22:40 robot model, using the repository's v3 technical scorecard and the backtester (seed 42). These are simulator proxies, not official challenge scores.

| Metric | it9_e (previous) | **this policy** |
|---|---|---|
| Scorecard, full battery (41 runs) | 73.25, 2 falls | **91.80, 0 falls** |
| Nominal 100 m (scorecard driver, 5 m/s) | 23.16 s | **18.78 s** |
| 5 kg payload: centred / front-left / rear-right | — | 21.38 / 20.23 / 21.85 s |
| μ 0.4, 10 cm bump lane, 10 kg + noise + delay | — | 19.33 / 23.19 / 24.41 s |
| Backtester vxmax (15 cases, 3.5–5.5 m/s × 0/2/5 kg) | drifts 10–11 m | 15/15 safe, lateral ≤ 2.5 m |
| Backtester bad terrain at high speed (36 cases) | — | 36/36 safe, lateral mean 0.7 m |
| Yaw tracking / command tracking (scorecard) | 0.30 / 0.66 | **0.98 / 0.74** |
| Heading change, unsteered 100 m at full stick | +44° (circles) | +0.1° |
| Within-stride yaw wobble | 0.79 rad/s | 0.27 rad/s |
| CoT over the 100 m dashes | 0.215 | 0.213 |

The full scorecard had 0 falls and 0 self-collisions. That includes reverse, turn-in-place at ±1 rad/s, lateral 0.5 and 1 m/s, and pushes at 50% and 100% speed. Standing 250 N pushes passed from all four sides at 0 and 5 kg. With a zero command, the robot stands still. Inference p95 is 0.11 ms on CPU.

## Known limitations

- **Stateful contract.** See Interfaces. This is the main submission risk, and it needs to be confirmed with the organizers.
- **Asymmetric payloads still turn the robot.** A 5 kg payload 7 cm off-centre turns it 10–13° over 100 m (about 0.01 rad/s). A leaky integrator leaves a steady-state error.
- **Speed falls with payload:** 6.25 m/s steady with no payload, 5.1–5.2 m/s with 5 kg.
- **The bump lane is the weakest case:** 23.2 s, CoT 0.29.
- **Calf/trunk contact was never penalized in training.** model_600 passed 36/36 on bad terrain, but model_700 of the same run had one 1745 N calf/trunk contact in a swerve.
- **Not tested:** slopes, actuator latency beyond one tick, motor-strength or PD-gain randomization, and real hardware.

## Provenance

Config and code: this repository (`iterations/`). The training code was developed on a fork of the challenge repository whose robot model is identical to this `main`. Robot description (MJCF/STL/URDF): xTerra Robotics.
