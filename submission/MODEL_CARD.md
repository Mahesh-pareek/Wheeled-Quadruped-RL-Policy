# Model card — DHAV-Hy legs-only high-speed policy (v6)

A blind, single-policy velocity tracker for DHAV-Hy that runs a **pure leg gait
with the wheels commanded to zero velocity**. It is a stage-1 policy: the wheels
are not used for propulsion.

## Overview

- **Task:** `xTerra-Mjlab-Velocity-LegsOnly-Dhav1w-Phase0` (registered by
  `legs_only/register.py` on top of the shared high-speed recipe; no shared file
  is edited)
- **Robot:** DHAV-Hy, 16 DoF (12 leg joints + 4 wheels)
- **Algorithm:** `rsl_rl` PPO (rsl-rl-lib 5.4.0), stock `MLPModel` actor and
  critic `[512, 256, 128]`, ELU
- **Control:** 50 Hz (sim dt 0.005 s, decimation 4). Legs: position targets,
  scales hip 0.125, thigh/calf 0.25. **Wheels: action scale 0.0**, so the wheel
  velocity target is always 0 rad/s.

## Interfaces

Unchanged from the stock contract; `deploy.yaml` is authoritative.

- **Actor observation, 360 dims:** 6-frame history, term-major, oldest first.
  Per frame (60): velocity command 3, base angular velocity 3 (×0.25),
  projected gravity 3, joint positions rel. default (wheels zeroed) 16, joint
  velocities 16 (×0.05), last action 16, base-pose command 3.
- **Action, 16 dims:** FL, FR, RL, RR × (hip, thigh, calf, wheel). The four
  wheel outputs have no effect (scale 0).
- **Critic observation, 414 dims:** privileged; training only.

## Training

- **Changes from the shared recipe** (all in `legs_only/`):
  - `register.py`: wheel action scale 0; wheel armature 20.0 during training
    (immobilises the wheel so the policy learns stepping); 35% flat / 65% random
    rough terrain up to 10 cm with a terrain curriculum; joint-limit, self-collision
    and yaw-stability reward terms.
  - `acs_command.py`: adaptive command scheduling — the next forward command is
    sampled within ±1 m/s of the robot's current speed.
  - `speed_curriculum.py`: forward speed cap raised or lowered from pooled
    relative tracking error (start 1.0 m/s, ceiling 6.0 m/s; reached 4.75 m/s).
  - `yaw_rewards.py`: yaw-rate, yaw-hold and hip-abduction-mirror penalties.
- **Run:** from scratch, 4000 iterations, 4096 envs, seed 42,
  `num_steps_per_env` 24, LR 1e-3 adaptive-KL (`desired_kl` 0.01), 5 epochs,
  8 minibatches, γ 0.99, λ 0.95, entropy 0.01, clip 0.2. The trainer was
  restarted three times from its own latest checkpoint after simulator NaN
  crashes (iterations 200, 400 and 2400); `scripts/train_legs_only.sh` does this
  automatically.
- **Hardware / time:** 1× NVIDIA A100 80 GB, ~2.2 s per iteration, ~2.5 h total.
- **Stack:** mjlab 1.5.3, mujoco-warp 3.10.0.3, warp-lang 1.15.0, rsl-rl-lib 5.4.0,
  Python 3.12.
- **Checkpoint used:** `model_3999.pt` (final iteration).

## Artifacts

| File | Purpose | SHA256 |
|---|---|---|
| `final.pt` | TorchScript actor, 360 → 16 | `b68c7a835909410ee2a631b0a9c8f1c1de83f9f1d770256e1e78ac5e8d4cba69` |
| `final_weights.pt` | raw rsl_rl checkpoint, iteration 3999 | `7c18a41247a825a090fec06c279d0510a250f2b49e99a9f004d33410fd803077` |
| `deploy.yaml` | action/observation/gain contract | `6b29a6353ae032a3ec5868bf3f5f4f07a30d6726bae029e9fb42796ee6273800` |
| `agent.yaml` | runner config | `a08d3cd88575fd3b34cd39c68abcf813098fd0f75214fefda0562be7349cbb65` |

The full run (`model_3999.pt` + `params/env.yaml`, `agent.yaml`, `deploy.yaml`)
is in `legs_only/runs/2026-11-04_20-01-37_legs_v6/`.

## Evaluation

All numbers below use **stock physics** (stock wheel armature), as the shared
evaluator and the robot do, unless marked otherwise. Steady-state means after
the stated transient.

**1. Full command sweep, flat** — `scripts/eval_hs_dhav1w.sh submission/final.pt`
(8 s per command, 2.5 s transient): 41 runs, **0 falls**.

| Command vx (m/s) | 0.5 | 1.0 | 1.5 | 2.0 | 2.5 | 3.0 |
|---|---|---|---|---|---|---|
| Measured vx (m/s) | 0.56 | 1.10 | 1.66 | 2.29 | 2.86 | 3.46 |
| CoT | 0.64 | 0.79 | 0.88 | 0.95 | 0.98 | 0.98 |

Zero command: base height 0.453 m (nominal 0.44049 m).

**2. 10 kg payload, flat** —
`python scripts/eval_policy_dhav1w.py --policy submission/final.pt --terrain flat --axes forward --vx 0 1 2 3 3.5 4 4.5 5 --payload-kg 10 --duration 10 --transient 3`:
0 falls.

| Command vx (m/s) | 0 | 1 | 2 | 3 | 3.5 | 4 | 4.5 | 5 |
|---|---|---|---|---|---|---|---|---|
| Measured vx (m/s) | 0.00 | 1.00 | 1.97 | 2.63 | 2.89 | 3.06 | 3.17 | 3.23 |

Top speed with payload is **~3.2 m/s**. Zero-command base height with payload is
0.360 m.

**3. Terrain** —
`python scripts/eval_policy_dhav1w.py --policy submission/final.pt --terrain all --axes forward --vx 0.5 1.0 1.5 2.0 --duration 6 --transient 2`:
0 falls. Uneven (6 cm bumps): 0.53 / 1.09 / 1.58 / 2.23 m/s. Stairs (8 cm): stalls
at the first step (~1.2 m progress at every speed).

**4. Turning and lateral while moving** —
`python legs_only/scripts/eval_yaw_at_speed.py`: 0 falls.

| Command (vx, vy, wz) | Measured (vx, vy, wz) |
|---|---|
| (2.5, 0, +0.5) | (2.83, 0.23, +0.26) |
| (2.5, 0, −0.5) | (2.79, −0.21, −0.24) |
| (2.5, 0, +1.0) | (2.69, 0.39, +0.42) |
| (2.5, 0.5, 0) | (2.88, 0.32, 0.08) |

**5. Training physics (wheel armature 20.0), for reference only** —
`PY=legs_only/scripts/python-locked scripts/eval_hs_dhav1w.sh legs_only/runs/2026-11-04_20-01-37_legs_v6/model_3999.pt`
(or the same flags with `eval_policy_dhav1w.py`): commands 1 / 2 / 3 / 4 m/s give
1.41 / 2.74 / 3.75 / 4.45 m/s. The robot does not have this armature; sections
1–4 are the relevant numbers.

## Known limitations

- **No reverse, lateral or in-place yaw.** Reverse commands (−0.5 to −2 m/s),
  pure lateral commands (±0.5 to ±1.5 m/s) and yaw at zero forward speed
  (±0.5 to ±2 rad/s) produce ~0 motion. Large reverse or yaw commands make the
  base crouch (0.135 m at vx −2, 0.22 m at vx −1, ~0.25 m at |wz| ≥ 1.5 rad/s).
  The driver must not command reverse.
- **Yaw at speed is about half the commanded rate** (section 4).
- **Overshoot:** forward speed is 10–15% above command without payload.
- **Wheels unused:** CoT ~0.8–1.0, higher than a rolling gait would be. The gait
  relies on the wheels being held at 0 rad/s and on ground friction.
- **Trained with modified wheel armature (20.0 vs stock 0.01).** `deploy.yaml`
  cannot express armature; the policy is evaluated above under stock physics and
  still runs without falls, but at lower speed than in training.
- **Stairs / steps not climbed.**
- **Payload sag:** with 10 kg the standing height is 0.36 m vs 0.44 m nominal.
- **Not tested:** 250 N lateral push, payload COM offsets, hardware.

## Reproducing

Training (from the repo root, after the setup in `README.md`):

```bash
LEGS_TERRAIN=mixed LEGS_LIMIT_PEN=1 LEGS_W_POS=-5.0 LEGS_W_VEL=-0.3 LEGS_W_TRQ=-0.15 \
LEGS_YAW_FIX=1 LEGS_W_YAWRATE=-0.5 LEGS_W_YAWHOLD=-1.5 LEGS_W_ABAD=-0.5 \
FOREGROUND=1 NUM_ENVS=4096 MAX_ITER=4000 RUN_NAME=legs_v6 \
legs_only/scripts/train_legs_only.sh --seed 42
```

Checkpoints land in `legs_only/logs/him_rsl_rl/mjlab/dhav1w/phase0/`. Export:

```bash
python scripts/export_final.py legs_only/logs/.../model_3999.pt
python scripts/export_final.py --check submission/final.pt
scripts/eval_hs_dhav1w.sh submission/final.pt
```

## Provenance

Config and code: this repository (`legs_only/` holds all additions). Robot
description (MJCF/STL/URDF) and evaluator: provided with the challenge.
