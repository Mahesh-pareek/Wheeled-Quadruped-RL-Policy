# Model card — DHAV-Hy sprint policy, S1 seed 3, iteration 700

A blind forward-sprint policy for DHAV-Hy, from stage S1 of the sprint training
campaign. S1 teaches fast rolling on flat ground. This checkpoint is the one the
campaign picked as S1's best. It is a first-stage policy with real gaps: see
**Known limitations**.

## Overview

- **Task:** `xTerra-Mjlab-Velocity-Sprint-Dhav1w-S1`
- **Run:** `2026-11-04_12-21-26_mahesh_sprint1_s1_seed3`, checkpoint `model_700.pt`
- **Robot:** DHAV-Hy wheeled quadruped, 16 DoF: 12 leg joints
  (FL/FR/RL/RR × hip/thigh/calf) and 4 driven wheels
- **Algorithm:** `rsl_rl` PPO with an asymmetric actor-critic; actor and critic
  MLP `[512, 256, 128]`, ELU, adaptive-KL learning rate
- **Control:** 50 Hz. Leg joints take position targets, wheels take velocity
  targets. Action scales: hip 0.125, thigh/calf 0.25, wheel 5.0.

## Interfaces

**Actor observation: 360 dims.** A 6-frame history, **term-major**: each term
holds its own 6 frames contiguously, oldest first. Per frame, 60 dims:

| term | dims |
|---|---|
| velocity command | 3 |
| base angular velocity | 3 |
| projected gravity | 3 |
| joint positions (rel. to default) | 16 |
| joint velocities | 16 |
| last action | 16 |
| base-pose command (height, pitch, roll) | 3 |

**Action: 16 dims**, interleaved per leg in order FL, FR, RL, RR; within each leg
hip, thigh, calf, wheel. The first three are position targets, the fourth is a
wheel velocity target.

**Critic observation: 426 dims**, privileged: actor data plus simulator data.
Not available at deploy time, and not part of `final.pt`.

The authoritative machine-readable version of all of this is `deploy.yaml`.

**Velocity limits in `deploy.yaml` are stale.** Its `twist_command` block says
`lin_vel_x` ±0.5 m/s, `lin_vel_y` ±1.0 m/s and `ang_vel_z` ±1.0 rad/s, which are the
task's ranges at the start of training. The curriculum raised the forward speed limit
during training, to 1.25 m/s at this checkpoint, and the results below use commands up
to 5 m/s. The file is shipped exactly as the trainer wrote it.

## Training

- **Stage:** S1, 750 iterations; this checkpoint is iteration 700
- **Scale:** 4096 robots, about 69 million samples up to this checkpoint
- **Seed:** 3 · **num_steps_per_env:** 24 · **LR:** 1e-3 adaptive-KL
  (`desired_kl` 0.01) · **epochs:** 5 · **minibatches:** 8 · **γ** 0.99 ·
  **λ** 0.95 · **entropy** 0.01 · **clip** 0.2
- **Scene:** flat ground, 20 s episodes
- **Randomisation:** wheel friction 0.5–1.0, rolling resistance `crr` 0.02–0.12, base
  centre of mass ±0.02 m, leg delay 5–20 ms. No payload and no pushes.
- **Commands:** mostly straight (`speed_yaw_scale` 0.3).
- **Curriculum:** per-level forward speed limits starting at 0.5 m/s.
- **Rewards:** 27 terms, set in `sprint_env_cfg.py`. Self-contact is penalised but
  doesn't end an episode. `straight_line_drift`, `yaw_rate_error` and
  `cross_body_clearance` are not in this policy's training.
- **Stack, from the training log:** mjlab 1.5.3, mujoco-warp 3.10.0.3, warp-lang 1.15.0,
  rsl-rl-lib 5.4.0
- **Hardware:** NVIDIA A100 on PARAM Pragya, node `amilan012`, one of three seeds
  trained in parallel. The full 750-iteration run took about 28 minutes, with no
  crashes or restarts.

## Artifacts

| File | Purpose | SHA256 |
|---|---|---|
| `final.pt` | TorchScript actor, iteration 700 | `c924097f296332bb5e0bc180ad48b54db9d87d0cdab8a5cbfca2fb19e4a8f6c8` |
| `final_weights.pt` | Raw checkpoint: unmodified `model_700.pt`, with critic and optimizer state | `bbbbc65d2bf049d2d36fc0fa1cd26d3e1b6cced9ee5396ce6b8526fcfdad5c6e` |
| `deploy.yaml` | Action/observation/gain contract (schema v2), from the run | `11751284c85db48be28552a188909b3ec36ebf4948e5fa5f5444260ce7f57a57` |
| `agent.yaml` | Runner config, incl. the activation function, from the run | `71b3bc0ce08ee4fc008e4c7eeac4c7f86abbec805b1219af0b1bf5a4a5227ada` |

`final.pt` was made with `scripts/export_final.py`. Its outputs match the checkpoint's
actor exactly: the maximum difference is 0.0 over 100,000 random observations.

## Evaluation

All results are from MuJoCo simulation, using the robot model this policy trained on
(see **Known limitations** for the later wheel change).

### Campaign test on the cluster

25 flat 100 m dashes at full stick, the test that selected this checkpoint:

| Measure | Result | S1 target |
|---|---|---|
| Finished | 100% | 100% |
| Falls | 0 of 25 | 0 |
| Self-contact runs | 0 | 0 |
| Median time | 39.2 s | none |
| Flat speed | 2.63 m/s | 3.0 m/s, missed |
| Yaw RMS at 3 m/s | 0.67 rad/s | none for S1 |

### Command sweep

`scripts/eval_policy_dhav1w.py`, flat terrain, 8 s per command, 2.5 s transient
discarded. Nominal stance height 0.44049 m. No falls in any run.

| Command | Measured | Height (m) |
|---|---|---|
| vx −1.00 | vx −0.998 (err 0.003) | 0.429 |
| vx −0.50 | vx −0.444 (err 0.056) | 0.435 |
| vx 0.00 | vx 0.000 (err 0.000) | 0.441 |
| vx +0.50 | vx +0.461 (err 0.039) | 0.451 |
| vx +1.00 | vx +0.930 (err 0.071) | 0.455 |
| vx +2.00 | vx +1.811 (err 0.189) | 0.448 |
| vx +3.00 | vx +2.447 (err 0.553) | 0.451 |
| vy −0.50 | vy 0.000 (err 0.500) | 0.431 |
| vy +0.50 | vy 0.000 (err 0.500) | 0.440 |
| ωz −0.50 | yaw err RMS 0.712 | 0.435 |
| ωz +0.50 | yaw err RMS 0.585 | 0.435 |

### 100 m dash with payloads

Local backtester `dash` tune suite, nominal mode, seeds 42, 1, 2, 3, 4, with a fixed
straight command and no steering. Each cell is runs finished out of 5, with the median
time. A finish means crossing 100 m along the start direction.

| Command | 0 kg | 2 kg | 5 kg |
|---|---|---|---|
| 2.0 m/s | 5/5, 57.2 s | 5/5, 60.3 s | 0/5 |
| 3.5 m/s | 5/5, 40.3 s | 0/5 | 0/5 |
| 4.5 m/s | 0/5 | 0/5, self-collision | 0/5, self-collision |
| 5.0 m/s | 0/5, self-collision | 0/5, self-collision | 0/5, self-collision |

### Long scorecard

Local backtester `long` tune suite, 21 cases, nominal mode, seed 42 only: local score
44.46/100, mission success 57% (12 of 21), safety pass 81% (17 of 21), 2 falls. The
local score is a diagnostic, not the official challenge score.

## Known limitations

- **It does not hold a straight line.** Its heading drifts with no fall, and the size
  of the drift changes with speed and payload. At 3.5 m/s with 5 kg it turned 496° in
  total over 100 s, and at 4.5 m/s with 0 kg it turned 730° (seed 42). Finishing or
  failing repeats across seeds, so this looks like a bias in the policy rather than
  noise. It is the main reason unsteered dashes fail. A driver could steer against it,
  but yaw tracking is also weak.
- **Trained on the earlier wheel model.** A later `dhav1w.xml` lowers wheel inertia
  from `0.0012008 0.00220646 0.0012008` to `0.0007 0.0012 0.0007`. This policy was
  trained and tested on the earlier values and has not been tested on the new ones.
- **Payload is not handled.** S1 trained without one, and only one loaded dash case,
  2 m/s with 2 kg, finishes.
- **Commands of 4.5 m/s and above are unsafe.** With a payload, or at 5 m/s, runs end
  in self-collision about 4–6 s in, at around 30° tilt.
- **Top speed is about 2.6 m/s** on flat ground with no payload, below S1's 3.0 m/s
  target and the 3.44 m/s rolling limit.
- **Lateral commands are not tracked at all:** ±0.5 m/s produces 0.000 m/s.
- **Yaw tracking is poor.** In the sweep the yaw error is larger than the ±0.5 rad/s
  command. In the long suite, the 2 m/s left turn has a yaw error of 0.82 rad/s.
- **Not robust to pushes or slopes.** It falls about 1 s after a 250 N standing push
  and falls on the 10° uphill at 13.3 s.
- **No terrain ability.** It stalls at the 10 cm steps with 8% progress.
- **Not hardware-validated.** Robot, motor and contact parameters are not calibrated
  against hardware.

## Reproducing

```bash
# Retrain S1 seed 3, the settings campaign.py used. About 28 minutes on one A100.
# On Pragya, run inside run_dhav.sh on a GPU node.
TASK=xTerra-Mjlab-Velocity-Sprint-Dhav1w-S1 RUN_NAME=mahesh_rebuild_s1_seed3 \
  NUM_ENVS=4096 MAX_ITER=750 EXPERIMENT=mjlab/dhav1w/sprint DEVICE=cuda:0 \
  bash scripts/pragya/train_resilient.sh --seed 3

# Export iteration 700 to a new folder. Never use submission/final.pt as the input.
python scripts/export_final.py \
  logs/him_rsl_rl/mjlab/sprint/sprint/<run>_mahesh_rebuild_s1_seed3/model_700.pt \
  --out rebuild_model_700/final.pt

# Evaluate the policy in this folder.
scripts/eval_hs_dhav1w.sh submission/final.pt
```

Use a new `RUN_NAME`: `train_resilient.sh` resumes when it finds a checkpoint with the
same name, so the original name could continue the old run.

The rebuild uses the same code, config and seed. GPU training isn't fully deterministic,
so expect similar performance, not identical weights. `final_weights.pt` is the original
result. A byte-identical rebuild has not been attempted.

## Provenance

The run started before its code was committed, so this code was restored from file
history saved on the development machine:

- **Version:** each file as it stood at the last copy to the cluster, at 10:21:56 on
  4 Nov 2026. The session log shows no edits or copies between then and the run's start
  at 12:21:26. The first later copy was at 12:26, after the run had loaded its code.
- **Config:** the restored code rebuilds the run's saved `env.yaml` (2192 lines) and
  `agent.yaml` byte for byte.
- **Function source:** the saved config doesn't cover the source of the reward, event
  and curriculum functions, so those rest on the file history and session log. The
  sprint test suite of that time passed on the restored code.

Robot description (MJCF/STL/URDF): xTerra Robotics.
