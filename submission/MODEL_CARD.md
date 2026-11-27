# stride-cpg/version-1: sprint actor

## What it is

A single sprint actor for DHAV-1W trained with a **central pattern generator (CPG) action space** and a
**measured actuator model**. It is the sprint actor of a five-actor stride-cpg family (control, pose,
robust, sprint, recovery), all trained from the same S0 base checkpoint. Only the sprint actor is packaged here;
the router that would combine the five actors is not built yet.

```
S0 base (from scratch, 3000 it, all speeds and terrains)   ->   sprint stage (2000 it, fast profile, cap 9.5 m/s)
        runs/stride-cpg_v1/*_s0_base                               runs/stride-cpg_v1/2026-11-27_08-17-10_sprint
                                                                          |
                         iterations/stride_cpg/deploy.py  ->  submission/final.pt  (360 in / 16 out TorchScript)
```

## Approach

- **Action space (iterations/stride_cpg/cpg.py).** Per leg the policy sets an oscillator amplitude mu, frequency f
  (0-5 Hz), leg-length offset dz and three joint residuals (gains 0.05/0.25/0.25, bounded +-0.08 hip, +-0.6
  thigh/calf), plus the wheel velocity: 28 actions. Each leg runs an oscillator (amplitude r with a 0.05 s time
  constant, phase theta). The foot target is x = -0.16 m * r * cos(theta), with lift on the swing half, y fixed
  under the shoulder; analytic IK gives hip/thigh/calf targets, the residuals are added and the targets are clipped
  to 0.95 x the joint range. Joint PD: Kp 40, Kd 1 (legs); wheels are velocity-controlled.
  Follows the CPG-RL design of arXiv 2411.04787.
- **Measured actuator (actuator.py, measured_envelope.py).** Leg motoring torque is clipped to the host's measured
  o40 curve tau(w) = min(38.71, 53.34 - 0.9759 w - 0.04997 w^2) for 0 <= w <= 24.3 rad/s (hip and thigh); the
  knee has twice the torque at half the speed. Braking keeps the +-40/80 N m clamp (no braking-side data).
- **Observations.** PR #14's 360-value actor frame (command, gyro, gravity, joint pos/vel, previous action, pose
  command; 6 frames), PR #14's 12 heading-filter features, and the oscillator state (cos theta, sin theta, r per
  leg, 6 frames): 444 inputs. The previous-action term is expressed in the evaluator's units
  ((q_target - default) / scale), so the deployed 360-value frame is the evaluator's own.
- **Rewards.** PR #14's stride-control terms plus: pitch beyond +-6 deg (doubled in the first 3 s of a launch),
  axle under its shoulder (fore-aft and lateral when standing, lateral when moving), joint speed above 0.9 of the
  measured zero-torque speed, standing joints at the default pose.
- **Curriculum (curriculum.py).** A speed x terrain grid: speed bands 2/4/6/7.5/8.5/9.5 m/s x 6 terrain rows
  (flat, random rough up to 5 cm, bumps 3-14 cm). An episode that times out having delivered >= 80% of the
  requested distance promotes one axis; a fall or < 50% demotes the axis that is further along.
- **Realism during training (realism.py, payload.py).** IMU attitude filter (tau 0.2-1.5 s), gyro bias, 20 ms held
  action latency, Kp/Kd/effort randomisation, rigid payload up to 12 kg. Physics 2.5 ms x 8 (50 Hz policy),
  impratio 100.
- **Default pose.** Rear legs moved to the front legs' stance (thigh 0.65, calf -1.44) so each axle sits under its
  shoulder when standing.
- **Reused code.** `iterations/stride_control` is PR #14's stride-control/version-3 code (env, rewards, heading
  filter), imported by `iterations/stride_cpg`.

## Lineage

| Step | Run | Checkpoint | sha256 |
|---|---|---|---|
| S0 base, first run | `2026-11-27_03-35-56_s0_base` | `model_200.pt` (stopped at iteration 226 by a NaN in a critic-only contact-force observation) | `1684b174840a55f2...` |
| S0 base, resumed from model_200 with NaN sanitising (`nan_policy="warn"`) | `2026-11-27_04-34-31_s0_base` | `model_2999.pt` | `597b33e57f27936f...` |
| sprint stage, warm-started from S0 model_2999 | `2026-11-27_08-17-10_sprint` | `model_1999.pt` = `final_weights.pt` | `2487ef6cd9d77689...` |

`final.pt` sha256 `9f2dbc9e79f04b75a12bd5cb14e50ef91829f09a16aae4585e4f058e0bed92d8`; `final_weights.pt` sha256
`2487ef6cd9d7768938482612217ab3e8f1b80abf2532bea384a6f0d482acbdd9`.
Each run folder holds `params/`, `experiment.json` (warm start and its sha256, all stage variables) and the
`source_snapshot/` the run trained with. Stage settings: `scripts/stride_cpg/stages.sh` (`s0_base`, `sprint`).

## Deployment wrapper

`final.pt` (built by `iterations/stride_cpg/deploy.py`, debug members removed by `scripts/stride_cpg/strip_debug.py`)
takes the evaluator's 360-value observation and returns 16 joint actions. Inside it: PR #14's `HeadingActor`
(same filter as training, tau_i 20 s, yaw-rate blend 1), the four oscillators and their 6-frame history, the actor
MLP (444 -> 512 -> 256 -> 128 -> 28, ELU) and the IK. Outputs are legs (q_target - default) / (0.125, 0.25, 0.25)
and the raw wheel action (scale 10). It is stateful: call `reset()` at episode start (a fully back-filled history
also resets it). Parity with the training env over 150 steps (`scripts/stride_cpg/parity.py`): max action
difference 1.8e-3 to 5.9e-2 (the heading filter reads the IMU gravity estimate in deployment and the true gravity
in training).

`deploy.yaml` is generated from the run's own `params/deploy.yaml` by `derive_contract()` in `iterations/stride_cpg/deploy.py`, and `agent.yaml` is a byte copy of the run's `params/agent.yaml`. The derivation changes only what moves inside `final.pt`: the heading features and oscillator state leave the observation list (74 -> 60 values per step), the three training-side sensor models become the evaluator's raw terms (gyro, gravity, previous action in the same units), the leg actions become position targets with scales 0.125/0.25/0.25, and `policy_state` is added. Every other field, including gains, effort limits, default pose, command and pose ranges, noise and timing, is the run's. `python scripts/stride_cpg/verify_contract.py <run>` regenerates it, requires a byte-identical match, and lists the 24 derived fields.

## Evaluation (27 Nov 2026, laptop)

**DriveLab backtester** (organisers' evaluator physics, 0.5 ms substeps, 100 m from a 1 s standing settle,
command 9.5 m/s). One seed per condition.

| Condition | 100 m | V_max | max tilt | sideways drift |
|---|---|---|---|---|
| ideal, flat | 18.0 s | 6.05 m/s | 8.1 deg | 4.9 m |
| realistic (5 ms delay, IMU tau 1 s, gyro bias) | 18.1 s | 6.03 | 10.6 | 9.6 m |
| 5 ms delay | 18.0 s | 6.07 | 10.6 | 0.8 m |
| 10 ms delay | 18.1 s | 6.05 | 12.6 | 4.3 m |
| IMU tau 1 s | 18.0 s | 6.05 | 8.1 | 6.9 m |
| 250 N side push at 50 m | 18.1 s | 6.05 | 11.3 | 8.9 m |
| grass football field (w19) | 28.8 s | 3.97 | 15.0 | 2.5 m |

No falls. For reference PR #17 on the same laptop: 13.6 s ideal, 18.6 s realistic, 21.1 s at 10 ms delay.

**Physical limits** (`scripts/stride_cpg/limits_eval.py`, every 0.5 ms substep, same runs):
self-collisions 0 (closest robot parts 25-30 mm); knee comes within 0.07-0.11 rad of its hard stop and passes it by
up to 0.08 rad under the 250 N push; thigh torque peaks at the 40 N m limit; knee torque 90-96% of 80 N m; knee
speed up to 0.92 of the measured zero-torque speed; legs ask for more torque than the measured curve allows 0.5-0.6%
of the time; wheels exceed their 40 rad/s rating 10-35% of the time; peak hip abduction 0.24-0.32 rad.

**Training simulator** (`scripts/stride_cpg/sim_dash.py`, mjlab, measured actuator, realism on): 8/8 dashes,
16.7-18.9 s, launch pitch 6.3-10.6 deg, standing axle 1.5-2.7 cm fore-aft of the shoulder.

## Known limitations

- Top speed is about 6-6.7 m/s, far below the 9.5 m/s command: the wheels saturate at about 3.4 m/s ground speed and
  the rest comes from leg strokes.
- The oscillator amplitude stays small (r about 0.17 at cruise): most leg motion comes from the +-0.6 rad joint
  residuals, so the gait is not the structured CPG gait intended (gallop-cpg/version-2 adds a gate for this).
- Knee runs into its hard stop; thigh torque saturates; hip abduction is above the 0.15 rad target.
- The evaluator's linear DC motor model gives the legs about half the measured torque at mid speed, so the policy is
  weaker in the evaluator than in training (cruise 5.9-6.1 vs 6.6 m/s).
- Single seed per condition; no real-robot test; only the sprint actor is packaged (no router).
