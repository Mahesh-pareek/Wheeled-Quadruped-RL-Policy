# it16: sprint start, anchor and wheel pre-spin on it11_b600

**Goal:** raise the raw 100 m dash speed while keeping the calf within the hardware envelope. The donor is it11_b model_600, not it15. it11_b600 holds the 6.2 m/s gait, and its flat-dash overspeed sits in one place: the late-swing knee extension. it15 model_2000 changed gait entirely, to a compact wheel-rolling one at 5.1 m/s with the wheels torque-limited near no-load.

## What the gait analysis showed (5.5 m/s dash, 0 kg, telemetry at 200 Hz)

| | it11_b600 | it15 model_2000 |
|---|---|---|
| Steady speed / 100 m | 6.22 m/s / 17.64 s | 5.10 m/s / 20.62 s |
| Stride frequency / length | 3.32 Hz / 1.87 m | 3.41 Hz / 1.50 m |
| Duty factor / flight share | 0.13 / 51% (a flying trot) | 0.20 / 38% |
| Calf speed p95 / peak, as a multiple of no-load | 0.90 / 1.04 | 0.90 / 1.00 |
| Calf overspeed location | All of it in swing, while extending, peaking 40 ms before touchdown | Same |
| Thigh peak / hip peak, as a multiple of no-load | 0.73 / 0.40 | 0.58 / 0.39 |
| Wheel rim speed in stance | 2.2 m/s, which is 36% of body speed | 3.1 m/s (61%), with the wheel at its torque–speed limit |
| Time to reach 6 m/s from standing | About 5 s; about 1.5 s of the 100 m goes to accelerating | — |

## Design

| Component | Knob | Why |
|---|---|---|
| **Sprint lane** | `XT16_SPRINT=0.3`, `XT16_EPISODE_S=20` | The dash is a held full-stick sprint from standing. Training never shows one: commands resample every 2.5 s, 75% go through ACS (within ±1 m/s of the current speed), and episodes are 14 s. KAIST Hound starts 75% of its episodes from rest. |
| **Anchor to the donor** | `XT16_ANCHOR_W=1.0` decaying to 0 over 1500 iterations | Kickstarting. Every fine-tune from it12 to it15 drifted into a slower gait. |
| **Initial learning rate 1e-4** | `XT16_LR` | The adaptive schedule starts at 1e-3, and the first update moved the donor's action mean by MSE 0.074. |
| **Wheel pre-spin** | `XT16_W_SPIN=-0.1` | This prices (hub speed − rim speed)² while the wheel is airborne and within 4 cm of the ground. Matching rim speed to ground speed at touchdown removes the braking at each step; it is the wheeled version of swing-leg retraction. |
| CaT on the calf | `XT15_ENABLED` | Same as it15: above 1.05× no-load, plus the knee stop. |
| Std cap 0.9, no reset | `XT_STD_MAX=0.9` | it11_b600's hip std is 0.89–0.91. it15's 0.8 cap clipped it. |
| Forward ceiling 6.5 | `XT10_X_MAX=6.5` | Trains above the 5.5 deploy command. |
| Stance term | `XT14_W_STANCE=-2` | Fixed the zero-command crouch in every run that used it. |

## Variants (`launch.sh long a b c`)

| Run | Anchor | CaT | Answers |
|---|---|---|---|
| it16_a | on | on | The full recipe |
| it16_b | off | on | Does the anchor keep the speed? |
| it16_c | on | off | What speed do the sprint lane and pre-spin give with no calf constraint? |

## In-training evaluation and early exit

`eval_loop.py` packages the warm start first (`eval_ref.json`), then every 250th checkpoint, exactly as a submission is packaged. Each one runs `eval_suite.json`: a full-stick 100 m from standing at 0 and 5 kg. It runs twice, once with the training motor law and once with `--overspeed-torque coast`.

`best.json` tracks the fastest 0 kg checkpoint that meets all of:

- safe in both runs;
- calf at or below 1.05× no-load.

The warm start's reference results, run locally: 17.66 s / 21.18 s, calf 1.086×, coast 17.69 s. It does not qualify.

`monitor.py` (from it15) adds `eval_regression`. It fires when the last three evals from iteration 1000 on are all unfinished, or more than 1 s slower than the reference.

## Choosing a checkpoint

Start from `best.json`. Then run `results/it14_eval/run.sh` and the handover §4 checklist on it, including the turn-in-place and reverse self-collision checks.
