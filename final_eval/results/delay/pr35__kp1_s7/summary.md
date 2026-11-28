# Backtest: 20261128T212153Z

- Mode: **nominal**
- Started: 2026-11-28T21:21:53+00:00
- Cases: 6/6 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 6 completed (0.0%; 95% CI 0.0%–39.0%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 0/6 attempted (execution errors count as failures)
- Instrumented safety passes: 6/6
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 2795; unobserved final actions: 6; invalid-state rows: 0.
- Mean action outcome score: 56.840/100.
- Grades: GOOD 23, WATCH 1196, POOR 1576.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 39.953 | 0.500 |
| Body stability | 82.713 | 0.250 |
| Action smoothness | 19.281 | 0.100 |
| Actuator headroom | 95.051 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 6 | 0.0% | 5.451 m/s | 0.942 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 4 |
| insufficient_progress | 4 |
| terrain_coverage_exit | 5 |
| tracking_tolerance_exceeded | 6 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | True | False | 58.370 | 44.500 | 0.361 | 0.893 | 4.532 |
| `0002_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | True | False | 56.298 | 42.929 | 0.373 | 0.992 | 4.358 |
| `0003_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 54.643 | 39.571 | 0.334 | 0.910 | 4.166 |
| `0004_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | True | False | 50.358 | 36.275 | 0.385 | 1.096 | 3.342 |
| `0005_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | True | False | 70.285 | 56.149 | 0.313 | 0.714 | 0.807 |
| `0006_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 56.475 | 41.073 | 0.397 | 1.049 | 4.421 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 6 | 4.292 | 4.361 | 2.989 | 5.386 | 2.609 | 5.625 |
| vx_err_rms | 6 | 3.604 | 4.262 | 1.441 | 4.505 | 0.8072 | 4.532 |
| pitch_abs_max | 6 | 0.3103 | 0.3161 | 0.2008 | 0.3852 | 0.1664 | 0.3909 |
| saturated_frac_worst_joint | 6 | 0.4682 | 0.5456 | 0.1687 | 0.5748 | 0.05226 | 0.5757 |
| energy_J | 6 | 9532 | 9965 | 4201 | 1.335e+04 | 2453 | 1.401e+04 |
| action_score_mean_0_100 | 6 | 57.74 | 56.39 | 51.43 | 67.31 | 50.36 | 70.29 |
| action_score_p10_0_100 | 6 | 43.42 | 42 | 37.1 | 53.24 | 36.27 | 56.15 |
| mean_vx_body_mps | 6 | 4.297 | 4.366 | 2.995 | 5.391 | 2.614 | 5.631 |
| max_sustained_forward_2s_mps | 6 | 5.451 | 5.45 | 3.541 | 7.116 | 3.054 | 7.359 |
| cot_abs | 6 | 0.9422 | 0.9508 | 0.7587 | 1.084 | 0.7141 | 1.096 |
| cot_positive | 6 | 0.6513 | 0.6546 | 0.5405 | 0.736 | 0.5134 | 0.7402 |
| cot_signed | 6 | 0.3605 | 0.3671 | 0.318 | 0.3943 | 0.3128 | 0.3975 |
| finish_cot_abs | 1 | 0.7138 | 0.7138 | 0.7138 | 0.7138 | 0.7138 | 0.7138 |
| finish_cot_signed | 1 | 0.3127 | 0.3127 | 0.3127 | 0.3127 | 0.3127 | 0.3127 |
| time_to_80pct_command_s | 3 | 4.27 | 3.192 | 1.233 | 8.063 | 1.015 | 8.604 |
| max_command_overspeed_mps | 6 | 0.03422 | 0 | 0 | 0.154 | 0 | 0.2053 |
