# Backtest: 20261128T212357Z

- Mode: **nominal**
- Started: 2026-11-28T21:23:57+00:00
- Cases: 6/6 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 6 completed (0.0%; 95% CI 0.0%–39.0%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 1/6 attempted (execution errors count as failures)
- Instrumented safety passes: 6/6
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 2993; unobserved final actions: 6; invalid-state rows: 0.
- Mean action outcome score: 58.980/100.
- Grades: GOOD 227, WATCH 838, POOR 1928.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 39.844 | 0.500 |
| Body stability | 85.867 | 0.250 |
| Action smoothness | 27.395 | 0.100 |
| Actuator headroom | 99.010 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| speed_terrain | 6 | 16.7% | 5.541 m/s | 0.828 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| 100m_not_finished | 4 |
| insufficient_progress | 4 |
| terrain_coverage_exit | 4 |
| tracking_tolerance_exceeded | 5 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_holdout_adv_marble_dash_0kg__realistic_t001` | completed | 1297440008 | True | False | 55.668 | 47.403 | 0.301 | 0.882 | 4.033 |
| `0002_holdout_adv_marble_dash_0kg_t001` | completed | 3271216706 | True | False | 53.783 | 44.842 | 0.317 | 0.884 | 4.213 |
| `0003_holdout_adv_marble_dash_5kg_t001` | completed | 4294001296 | True | False | 57.274 | 50.527 | 0.270 | 0.753 | 4.317 |
| `0004_holdout_adv_wet_patches_dash_0kg_t001` | completed | 1462658710 | True | False | 56.895 | 44.466 | 0.272 | 0.744 | 3.512 |
| `0005_holdout_adv_curb_10cm_3mps_t001` | completed | 272167837 | True | True | 72.479 | 60.158 | 0.560 | 0.766 | 0.796 |
| `0006_holdout_adv_marble_full_stop_t001` | completed | 2429865056 | True | False | 62.351 | 44.709 | 0.318 | 0.940 | 3.659 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 6 | 4.173 | 4.489 | 2.915 | 5.126 | 2.802 | 5.25 |
| vx_err_rms | 6 | 3.422 | 3.846 | 1.475 | 4.291 | 0.7965 | 4.317 |
| pitch_abs_max | 6 | 0.167 | 0.17 | 0.1454 | 0.1845 | 0.1416 | 0.1872 |
| saturated_frac_worst_joint | 6 | 0.2305 | 0.18 | 0.1262 | 0.4309 | 0.1087 | 0.4939 |
| energy_J | 6 | 7837 | 8429 | 4009 | 1.011e+04 | 2590 | 1.056e+04 |
| action_score_mean_0_100 | 6 | 59.74 | 57.08 | 54.25 | 69.95 | 53.78 | 72.48 |
| action_score_p10_0_100 | 6 | 48.68 | 46.12 | 44.53 | 57.75 | 44.47 | 60.16 |
| mean_vx_body_mps | 6 | 4.177 | 4.493 | 2.918 | 5.132 | 2.807 | 5.255 |
| max_sustained_forward_2s_mps | 6 | 5.541 | 5.91 | 3.881 | 6.395 | 3.34 | 6.499 |
| cot_abs | 6 | 0.8281 | 0.8239 | 0.746 | 0.9263 | 0.7437 | 0.9403 |
| cot_positive | 6 | 0.5839 | 0.596 | 0.5088 | 0.6544 | 0.508 | 0.6628 |
| cot_signed | 6 | 0.3397 | 0.3091 | 0.2705 | 0.4992 | 0.2699 | 0.5596 |
| finish_cot_abs | 1 | 0.7686 | 0.7686 | 0.7686 | 0.7686 | 0.7686 | 0.7686 |
| finish_cot_signed | 1 | 0.5615 | 0.5615 | 0.5615 | 0.5615 | 0.5615 | 0.5615 |
| time_to_80pct_command_s | 2 | 4.054 | 4.054 | 0.9391 | 7.169 | 0.593 | 7.515 |
| max_command_overspeed_mps | 6 | 0.1285 | 0 | 0 | 0.5783 | 0 | 0.771 |
