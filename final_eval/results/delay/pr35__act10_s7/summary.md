# Backtest: 20261128T212049Z

- Mode: **nominal**
- Started: 2026-11-28T21:20:49+00:00
- Cases: 6/6 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 6 completed (0.0%; 95% CI 0.0%–39.0%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 1/6 attempted (execution errors count as failures)
- Instrumented safety passes: 4/6
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 2514; unobserved final actions: 6; invalid-state rows: 0.
- Mean action outcome score: 56.985/100.
- Grades: GOOD 136, WATCH 871, POOR 1507.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 38.542 | 0.500 |
| Body stability | 83.730 | 0.250 |
| Action smoothness | 25.536 | 0.100 |
| Actuator headroom | 94.857 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 6 | 16.7% | 5.598 m/s | 0.955 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 4 |
| insufficient_progress | 5 |
| safety:self_collision | 2 |
| terrain_coverage_exit | 2 |
| tracking_tolerance_exceeded | 5 |

| Safety failure reason | Cases |
|---|---:|
| self_collision | 2 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | False | False | 53.541 | 37.634 | n/a | n/a | 5.535 |
| `0002_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | False | False | 55.521 | 41.367 | n/a | n/a | 4.872 |
| `0003_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 51.886 | 38.350 | 0.309 | 0.929 | 3.709 |
| `0004_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | True | False | 51.052 | 37.348 | 0.345 | 1.035 | 2.926 |
| `0005_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | True | True | 72.516 | 63.789 | 0.301 | 0.704 | 0.806 |
| `0006_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 59.649 | 39.109 | 0.413 | 1.150 | 4.139 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 6 | 4.155 | 3.583 | 2.792 | 6.159 | 2.652 | 6.369 |
| vx_err_rms | 6 | 3.664 | 3.924 | 1.336 | 5.369 | 0.8058 | 5.535 |
| pitch_abs_max | 6 | 0.2932 | 0.3078 | 0.2217 | 0.3305 | 0.1967 | 0.3357 |
| saturated_frac_worst_joint | 6 | 0.3447 | 0.3615 | 0.1179 | 0.5009 | 0.05664 | 0.5085 |
| energy_J | 6 | 8437 | 8029 | 2828 | 1.443e+04 | 2415 | 1.481e+04 |
| action_score_mean_0_100 | 6 | 57.36 | 54.53 | 51.26 | 69.3 | 51.05 | 72.52 |
| action_score_p10_0_100 | 6 | 42.93 | 38.73 | 37.42 | 58.18 | 37.35 | 63.79 |
| mean_vx_body_mps | 6 | 4.161 | 3.586 | 2.798 | 6.166 | 2.657 | 6.376 |
| max_sustained_forward_2s_mps | 6 | 5.598 | 4.986 | 3.457 | 8.068 | 3.104 | 8.139 |
| cot_abs | 4 | 0.9545 | 0.9822 | 0.7377 | 1.133 | 0.7039 | 1.15 |
| cot_positive | 4 | 0.6483 | 0.6545 | 0.5201 | 0.7678 | 0.5027 | 0.7815 |
| cot_signed | 4 | 0.3421 | 0.3268 | 0.3025 | 0.403 | 0.3015 | 0.4132 |
| finish_cot_abs | 1 | 0.7044 | 0.7044 | 0.7044 | 0.7044 | 0.7044 | 0.7044 |
| finish_cot_signed | 1 | 0.3017 | 0.3017 | 0.3017 | 0.3017 | 0.3017 | 0.3017 |
| time_to_80pct_command_s | 3 | 2.76 | 2.706 | 1.104 | 4.454 | 0.926 | 4.648 |
| max_command_overspeed_mps | 6 | 0.07013 | 0 | 0 | 0.2331 | 0 | 0.2558 |
