# it15: CaT calf constraint on it11_b600

it14 priced the calf with reward shoulders. Every variant cut calf overspeed, but each lost 2.4–5.2 s on the top-speed dash, and none got the overspeed to zero (`iterations/it14_hwlimits/README.md`). it15 keeps it11_b's training conditions and replaces the calf reward terms with **Constraints as Terminations** (CaT, Chane-Sane et al. 2024, [arXiv:2403.18765](https://arxiv.org/abs/2403.18765)).

## Design and why

| Choice | Reason |
|---|---|
| **Base: it11_b model_600, raw, without the std reset** | It is the fastest checkpoint (18.16 s top-speed dash) and the primary submission. Its std is 0.67–0.91. it14's control run `z` had no hardware terms, only the std reset to 0.5/0.3, the std cap of 0.6 and the command mix. It lost 1.2 s anyway. |
| **Std cap 0.8, entropy 0.002** | it11_b slowed once its std passed about 0.8 (18.0 s at model_700, 21.0 s at model_1100). The cap stops that without moving the policy off its current noise. |
| **CaT on calf speed above 1.05 × no-load (10.0 rad/s)** | Above 9.52 rad/s the knee is back-driven and regenerating. A DC motor can do that, and KAIST Hound ([arXiv:2312.17507](https://arxiv.org/abs/2312.17507), 6.5 m/s on hardware) models the regenerative region as wider than the driving one. So only the tail is constrained, where it11_b peaked at 1.26×. |
| **CaT on any travel past the −0.86 knee stop** | Hitting a metal stop at speed is the physical damage risk. |
| **p from 0.05 to 0.25 over 2000 iterations** | This is the paper's ramp for soft constraints. A violation costs a share of the return still to come, normalised by the running maximum violation, so there is no weight to tune. |
| **No wheel terms** | The organizers accept wheel saturation (clarifications Q35). The backtester's 2× wheel-loss bracket cost 0.04 s. |
| **it14's zero-command stance term at −2, with it11_b's command mix** | The term fixed the crouch in every it14 run. The command mix was part of `z`'s setup cost, so it is left at it11_b's. |

There are two guards because this env's reward is not always positive, and CaT assumes it is. A positive reward is shrunk by (1 − δ), and a negative one is left alone. The return is cut only where the next state's value is positive, so ending an episode can never pay. Constraints are read at the 50 Hz policy rate.

## Files

- `cat.py`: `CatRunner`, which is `GuardedRunner` plus CaT. It wraps `env.step` for δ and the reward. Around rsl_rl's `compute_returns` it swaps in float dones `1 − (1 − done)(1 − δ)`. Each iteration it prints a `[cat] it=N …` line and logs the same values to tensorboard under `CaT/`.
- `monitor.py`: the early-exit sidecar. It uses host Python only and runs beside the trainer. Its rules are `nan`, `collapse`, `speed_regression`, `std_growth`, `stalled` and `converged`. It rewrites `jobs/it15/<run>/status.json` on every pass.
- The job script (not included here): It runs a preflight (unit tests, plus a check of the installed rsl_rl GAE form), then the trainer and the monitor side by side.
- `launch.sh smoke|long`: holds the full knob set.
- `test_cat.py`: tests for the CaT formula, the guards, the ramp and the monitor rules, using the real log format.

## Choosing a checkpoint

Pick by eval, not by reward, and use the backtester's hardware brackets (`backtester/README.md`). A checkpoint beats it11_b600 if:

- the top-speed 100 m is within 0.5 s of it11_b600 (18.16 s);
- the calf no-load ratio is at most 1.05 on the audit suites, with no travel past the stop;
- it passes `--overspeed-torque coast`;
- the handover §4 checklist passes, including turn-in-place and reverse self-collision.

Package it with `make_submission.py <model_N.pt> <params> <name> --add_gI 12 --vx 5.5`, as for it11_b600.
