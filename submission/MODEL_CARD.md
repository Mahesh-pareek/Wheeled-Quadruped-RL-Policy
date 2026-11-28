# stride-cpg-idh/version-1: stride-cpg sprint actor + Intrinsic Dynamics Head

## What it is

stride-cpg/version-1's sprint stage (PR #29) retrained from the same S0 base with one change: an **Intrinsic Dynamics
Head (IDH)** auxiliary loss. Everything that runs at deploy time is the same as stride-cpg/version-1:

- **Action space:** each leg runs an oscillator (CPG). The policy sets the oscillator's amplitude, frequency and leg
  length; analytic inverse kinematics turns that into a foot path; the policy adds small bounded joint residuals
  (hip ±0.08 rad, thigh / calf ±0.6 rad). That gives 28 actions (6 per leg plus 1 wheel × 4), wrapped by `deploy.py`
  into the evaluator's 16 joint targets.
- **Leg motors:** the measured o40 torque-speed curve, τ = min(38.71, 53.34 − 0.9759ω − 0.04997ω²) N·m, doubled with
  half the speed for the knee; Kp 40, Kd 1.
- **Wheels:** DC model, 14 N·m, rated 40 rad/s.
- **Network:** actor MLP 512-256-128, ELU, 444 training inputs, of which `deploy.py` computes the heading features
  and oscillator state internally, so the deployed contract is 360 in / 16 out.

## The IDH change (`iterations/stride_cpg/idh.py`, reusing `iterations/stride_rmaid`)

- The **head** is a linear layer (128 → 16) on the actor's last hidden layer. Every step it predicts the 16 joint
  torques the simulator actually applied (legs and wheels).
- **Loss:** `PPO + symmetry · |π(x) − M_a π(M_o x)|² + α · Σ_j (τ̂_j − τ_j)²`, with the CPG actor's own mirror loss
  kept unchanged.
- **α schedule:** α starts at 0.1 during a 10-iteration calibration, then settles at 0.003, with ρ = 0.05 (settings
  in `runs/.../rmaid_variant.json`).
- **Purpose:** to make the hidden layer encode the robot's dynamics (load, contact, motor saturation), which should
  help the actor react to payload and pushes.
- **Training only:** the head is not part of `final.pt`. `deploy.py` reads only the `mlp.*` weights, so the
  deployed network has the same shape as stride-cpg/version-1's.

## Lineage (all checkpoints in `runs/stride-cpg-idh_v1/`)

| stage | run | checkpoint | how it started |
|---|---|---|---|
| S0 base (from scratch) | `2026-11-27_03-35-56_s0_base` | model_200 | random weights |
| S0 base (resumed) | `2026-11-27_04-34-31_s0_base` | model_2999 | resumed model_200 (`params/agent.yaml`) |
| **sprint_idh** | `2026-11-27_21-48-06_sprint_idh` | **model_1999** | warm start from S0 model_2999, sha256 `597b33e57f27936f…` |

S0 is shared with stride-cpg/version-1 (PR #29). sprint_idh uses the same recipe as PR #29's sprint stage:
- speed cap 9.5 m/s, grid edges 2/4/6/7.5/8.5/9.5 m/s;
- payload 0–12 kg on 80 % of episodes;
- velocity-kick pushes every 8–14 s;
- latency 0–20 ms, gain and effort randomisation;
- 2048 envs, 2000 iterations, seed 42.

It adds `XT_VARIANT=IDH`. The exact variables are in `experiment.json` (`campaign_variables`).

`final_weights.pt` is byte-identical to `model_1999.pt` (sha256 `10833c0f2d2c2037…`).

## Evaluation

DriveLab with the organisers' evaluator physics, 14 scenarios, run on both the evaluator's motor model and the
measured o40 curve. Full tables and how to re-run them are in the top-level `README.md`. Per-scenario scores and
metrics are in `docs/stride-cpg-idh_v1/evaluation/`.

| | stride-cpg-idh v1 | stride-cpg v1 |
|---|---|---|
| overall score, evaluator / measured motor | 42.6 / 41.9 | 53.4 / 42.3 |
| scenarios passing all gates, evaluator / measured | 1 / 1 of 14 | 5 / 1 of 14 |
| 100 m flat, ideal / realistic (evaluator motor) | 18.9 / 19.3 s | 18.0 / 18.1 s |
| drift per 100 m, ideal / realistic | 14.7 / 23.2 m | 4.9 / 9.6 m |
| knee end-stop impact, flat dash (evaluator / measured) | 10.1 / 16.3 rad/s | none / 12.0 rad/s |
| time on ≤ 1 loaded wheel, flat dash | 43.5 % | 52.7 % |
| yaw tracking error at 1 rad/s | 0.24 rad/s | 0.42 rad/s |

## Known limitations

- **IDH did not improve forward driving.** It is about 1 s slower per 100 m and drifts 2-3× more on straight dashes.
  It hits the knee end stops in every forward scenario, including the flat ones that stride-cpg/version-1 passes.
- It spends somewhat less time on one loaded wheel or none (43 % against 53 %), and tracks yaw better (0.24 against
  0.42 rad/s RMS at 1 rad/s), but neither passes a gate.
- Sideways motion is not trained (0.5 m/s commanded gives about 0.0 m/s), as in stride-cpg/version-1.
- On grass with the measured motor curve it falls, as stride-cpg/version-1 does.
- Legs lean inward under load: peak hip abduction is 0.26–0.36 rad across the forward scenarios (stride-cpg v1:
  0.24–0.35), although the commanded hip residual is capped at 0.08 rad.
- One seed, no real-robot test.
