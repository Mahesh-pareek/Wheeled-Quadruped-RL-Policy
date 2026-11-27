# gallop-cpg/version-1: transverse-gallop sprint actor

## What it is

A sprint actor for DHAV-1W built on stride-cpg/version-1 (CPG action space, measured actuator model), whose four
leg oscillators are **coupled into a transverse gallop**. It is warm-started from stride-cpg/version-1's S0 base
checkpoint and is meant to replace stride-cpg's sprint actor inside the same five-actor family.

```
stride-cpg/version-1 S0 base (3000 it)   ->   gallop_sprint stage (2000 it, coupled transverse gallop, cap 9.5 m/s)
   runs/stride-cpg_v1/*_s0_base                  runs/gallop-cpg_v1/2026-11-27_08-17-10_gallop_sprint
                                                          |
                     iterations/stride_cpg/deploy.py  ->  submission/final.pt  (360 in / 16 out TorchScript)
```

## Approach

Everything in stride-cpg/version-1 applies (same code; see `iterations/stride_cpg`): per-leg oscillator +
analytic IK + joint residuals (28 actions), the measured o40 leg torque curve (min(38.71, 53.34 - 0.9759 w -
0.04997 w^2) up to 24.3 rad/s, knee x2 torque at half speed), PR #14's 360-value actor frame + 12 heading features
+ oscillator state (444 inputs), pitch / axle-under-shoulder / joint-speed / standing rewards on top of PR #14's,
the speed x terrain grid curriculum, and training realism (IMU filter, gyro bias, 20 ms latency, Kp/Kd/effort
randomisation, payload up to 12 kg; 2.5 ms x 8 physics). `iterations/stride_control` is PR #14's code it imports.

Changes for this stage (`scripts/stride_cpg/stages.sh`, `gallop_sprint` = `sprint` +):
- `STRIDE_CPG_GAIT=transverse`, `STRIDE_CPG_COUPLING=5.0`: Kuramoto coupling (5 rad/s per neighbour) pulls the
  leg phases to FL 0, FR 0.1, RL 0.5, RR 0.6 of a cycle (landing order FL, FR, RL, RR). Measured lock from scrambled
  phases: 0 / 0.089 / 0.478 / 0.632 after 3 s.
- `STRIDE_SYMMETRY=0`: the mirror of an FL-led gallop is FR-led, which the coupling forbids, so no mirror loss.

The only code difference from stride-cpg/version-1 is `cpg.py` (gait table, coupling, gait-aligned reset). The S0
parent was trained with stride-cpg/version-1's `cpg.py`, kept in that run's `source_snapshot/`.

## Lineage

| Step | Run | Checkpoint | sha256 |
|---|---|---|---|
| stride-cpg S0 base, first run | `runs/stride-cpg_v1/2026-11-27_03-35-56_s0_base` | `model_200.pt` (stopped at iteration 226 by a NaN in a critic-only contact-force observation) | `1684b174840a55f2...` |
| stride-cpg S0 base, resumed from model_200 with NaN sanitising | `runs/stride-cpg_v1/2026-11-27_04-34-31_s0_base` | `model_2999.pt` (parent) | `597b33e57f27936f...` |
| gallop_sprint stage, warm-started from S0 model_2999 | `runs/gallop-cpg_v1/2026-11-27_08-17-10_gallop_sprint` | `model_1999.pt` = `final_weights.pt` | `efb5667d248d366b...` |

`final.pt` sha256 `7405670b9c050be5299d1505f6fbc629ed4a4adf62955c121663978ac6a3bc73`; `final_weights.pt` sha256
`efb5667d248d366beecb1002df6fa1ac07e3d2ebe8b06abfe460ee222a1ab000`.

## Deployment wrapper

As stride-cpg/version-1 (`iterations/stride_cpg/deploy.py`, debug members removed by
`scripts/stride_cpg/strip_debug.py`), with the coupled oscillators inside the module, advanced leg by leg in the
training order. 360 in / 16 out, stateful (`reset()` at episode start). Parity with the training env over 150 steps:
max action difference 5.7e-4 at the first step, 6e-2 by step 150 (the residual drift is in the oscillator phase,
which barely matters because this policy keeps r near 0).
`deploy.yaml` is generated from the run's own `params/deploy.yaml` by `derive_contract()` in `iterations/stride_cpg/deploy.py`, and `agent.yaml` is a byte copy of the run's `params/agent.yaml`. The derivation changes only what moves inside `final.pt`: the heading features and oscillator state leave the observation list (74 -> 60 values per step), the three training-side sensor models become the evaluator's raw terms (gyro, gravity, previous action in the same units), the leg actions become position targets with scales 0.125/0.25/0.25, and `policy_state` is added. Every other field, including gains, effort limits, default pose, command and pose ranges, noise and timing, is the run's. `python scripts/stride_cpg/verify_contract.py <run>` regenerates it, requires a byte-identical match, and lists the 24 derived fields.

## Evaluation (27 Nov 2026, laptop)

**DriveLab backtester** (organisers' evaluator physics, 100 m from a 1 s standing settle, command 9.5 m/s, one seed):

| Condition | 100 m | V_max | max tilt | sideways drift |
|---|---|---|---|---|
| ideal, flat | 18.8 s | 5.91 m/s | 9.0 deg | 28.9 m |
| realistic (5 ms delay, IMU tau 1 s, gyro bias) | 18.4 s | 6.02 | 9.3 | 24.6 m |
| 5 ms delay | 18.1 s | 6.11 | 10.3 | 14.5 m |
| 10 ms delay | 18.6 s | 6.01 | 10.2 | 24.7 m |
| IMU tau 1 s | 18.6 s | 6.01 | 8.9 | 24.6 m |
| 250 N side push at 50 m | 18.7 s | 5.97 | 16.3 | 25.5 m |
| grass football field (w19) | 29.4 s | 3.96 | 13.3 | 2.1 m |

No falls. **Physical limits** (`scripts/stride_cpg/limits_eval.py`, every 0.5 ms substep): self-collisions 0
(closest robot parts 25-29 mm); the knee passes its hard stop by up to 0.035 rad in 5 of 7 runs; thigh torque peaks
at 40 N m; knee 93-97% of 80 N m; knee speed up to 0.95 of the measured zero-torque speed; above the measured
torque curve 0.5-0.7% of the time; wheels above 40 rad/s 8-33% of the time; peak hip abduction 0.27-0.37 rad.

**Training simulator** (`scripts/stride_cpg/sim_dash.py`): 8/8 dashes, 16.3-18.6 s, launch pitch 4.4-8.3 deg.

## Known limitations

- **It does not actually gallop.** At cruise the oscillator amplitude is about 0.01: the policy switched the
  oscillators off and drives the legs through the +-0.6 rad joint residuals, so the coupling has nothing to act on.
  gallop-cpg/version-2 adds a gait gate (amplitude floor, smaller residuals, gait rewards, promotion only for
  episodes that galloped).
- Large sideways drift (15-29 m per 100 m on flat ground).
- Knee hard-stop contact, thigh torque saturation, hip abduction above the 0.15 rad target.
- Top speed about 6 m/s; weaker legs in the evaluator's linear DC motor model than in training.
- Single seed per condition; no real-robot test.
