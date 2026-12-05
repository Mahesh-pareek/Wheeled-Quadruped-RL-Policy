# Backtest: 20261110T211059Z

- Mode: **nominal**
- Started: 2026-11-10T21:10:59+00:00
- Cases: 27/27 completed; 0 failed
- Safety fall triggers (pitch or roll >70°): 0 / 27 completed (0.0%; 95% CI 0.0%–12.5%)

- Commands outside deploy.yaml bounds: 0; unknown bounds: 0. These trials are retained and marked in `summary.csv`.

## Mission results

- Mission successes: 26/27 attempted (execution errors count as failures)
- Instrumented safety passes: 27/27
- This suite reports measurements and pass/fail outcomes. Use `scripts/scorecard_dhav1w.py` for the single aggregate policy score.

## Per-action judgement

- Scored policy transitions: 19773; unobserved final actions: 27; invalid-state rows: 0.
- Mean action outcome score: 89.684/100.
- Grades: GOOD 16894, WATCH 2788, POOR 91.
- Grade thresholds: GOOD ≥80, WATCH ≥60, POOR <60.
- Formula: `safety_gate * (0.50*tracking + 0.25*stability + 0.10*smoothness + 0.15*actuator_headroom)`. The component weights are `{"actuator_headroom": 0.15, "smoothness": 0.1, "stability": 0.25, "tracking": 0.5}`; scores use a hard safety gate for observed absolute roll or pitch >70° or modeled self-contact.
- These action-level values are diagnostics only; they do not contribute a second policy score.
- Each judgement pairs an action with its next-policy-tick outcome. It is a diagnostic association, not causal credit.
- Full action vectors and component scores are in each case's `analysis/action_judgements.csv`; the final action is marked `UNOBSERVED` because no subsequent tick exists.

| Action component | Mean score | Weight |
|---|---:|---:|
| Command tracking | 84.275 | 0.500 |
| Body stability | 97.435 | 0.250 |
| Action smoothness | 83.076 | 0.100 |
| Actuator headroom | 99.203 | 0.150 |

## Category measurements

| Category | Cases | Mission success | Sustained forward speed (mean) | Absolute COT (mean) |
|---:|---:|---:|---:|---:|
| terrain | 27 | 96.3% | 1.077 m/s | 0.305 |

## Terrain-family gates

Gate per trial: mission success, instrumented safety pass, and terrain coverage pass; family threshold: 90%.

| Terrain family | Gate | Passes / expected | Pass rate | 95% CI |
|---|---|---:|---:|---:|
| concave_potholes | pass | 1 / 1 | 100.0% | 20.7%–100.0% |
| dirt | pass | 2 / 2 | 100.0% | 34.2%–100.0% |
| grass | pass | 2 / 2 | 100.0% | 34.2%–100.0% |
| gravel | pass | 2 / 2 | 100.0% | 34.2%–100.0% |
| mud | pass | 2 / 2 | 100.0% | 34.2%–100.0% |
| pavement | pass | 2 / 2 | 100.0% | 34.2%–100.0% |
| sand | pass | 2 / 2 | 100.0% | 34.2%–100.0% |
| slope | pass | 2 / 2 | 100.0% | 34.2%–100.0% |
| stairs | fail | 0 / 1 | 0.0% | 0.0%–79.3% |
| transition | pass | 4 / 4 | 100.0% | 51.0%–100.0% |
| uneven | pass | 1 / 1 | 100.0% | 20.7%–100.0% |
| wet_grass | pass | 2 / 2 | 100.0% | 34.2%–100.0% |
| wet_marble | pass | 2 / 2 | 100.0% | 34.2%–100.0% |
| wood | pass | 2 / 2 | 100.0% | 34.2%–100.0% |

## Failure reason counts

| Mission failure reason | Cases |
|---|---:|
| insufficient_progress | 1 |
| tracking_tolerance_exceeded | 1 |

| Safety failure reason | Cases |
|---|---:|
| None | 0 |

## Cases

| Case | Status | Seed | Safety | Success | Action diagnostic mean | Action p10 | COT signed | COT abs | vx RMS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0001_holdout_pavement_cruise_t001` | completed | 178003076 | True | True | 94.818 | 93.077 | 0.159 | 0.211 | 0.077 |
| `0002_holdout_pavement_maneuver_t001` | completed | 241891061 | True | True | 88.423 | 70.591 | 0.205 | 0.317 | 0.202 |
| `0003_holdout_wood_cruise_t001` | completed | 2413890187 | True | True | 94.316 | 92.135 | 0.165 | 0.235 | 0.076 |
| `0004_holdout_wood_maneuver_t001` | completed | 42030344 | True | True | 88.595 | 70.247 | 0.200 | 0.321 | 0.192 |
| `0005_holdout_grass_cruise_t001` | completed | 402745797 | True | True | 94.305 | 91.906 | 0.153 | 0.204 | 0.079 |
| `0006_holdout_grass_maneuver_t001` | completed | 3097355809 | True | True | 88.965 | 70.333 | 0.197 | 0.302 | 0.180 |
| `0007_holdout_dirt_cruise_t001` | completed | 1609241848 | True | True | 93.966 | 90.888 | 0.157 | 0.220 | 0.077 |
| `0008_holdout_dirt_maneuver_t001` | completed | 2634383815 | True | True | 88.479 | 70.087 | 0.201 | 0.324 | 0.181 |
| `0009_holdout_gravel_cruise_t001` | completed | 3621213677 | True | True | 91.803 | 86.552 | 0.156 | 0.239 | 0.080 |
| `0010_holdout_gravel_maneuver_t001` | completed | 3525109246 | True | True | 88.369 | 70.083 | 0.208 | 0.348 | 0.170 |
| `0011_holdout_sand_cruise_t001` | completed | 866108669 | True | True | 92.820 | 90.440 | 0.146 | 0.205 | 0.091 |
| `0012_holdout_sand_maneuver_t001` | completed | 2371683473 | True | True | 88.103 | 70.162 | 0.181 | 0.284 | 0.210 |
| `0013_holdout_mud_cruise_t001` | completed | 3008240874 | True | True | 92.528 | 90.807 | 0.143 | 0.198 | 0.100 |
| `0014_holdout_mud_maneuver_t001` | completed | 432232748 | True | True | 86.978 | 69.902 | 0.183 | 0.288 | 0.236 |
| `0015_holdout_wet_grass_cruise_t001` | completed | 3288324765 | True | True | 93.264 | 91.055 | 0.149 | 0.206 | 0.086 |
| `0016_holdout_wet_grass_maneuver_t001` | completed | 3599716796 | True | True | 87.846 | 70.167 | 0.188 | 0.288 | 0.226 |
| `0017_holdout_wet_marble_cruise_t001` | completed | 3398030731 | True | True | 94.416 | 92.798 | 0.151 | 0.198 | 0.086 |
| `0018_holdout_wet_marble_maneuver_t001` | completed | 3603581798 | True | True | 87.551 | 69.915 | 0.191 | 0.274 | 0.257 |
| `0019_holdout_transition_pavement_to_gravel_t001` | completed | 2173582173 | True | True | 90.277 | 84.455 | 0.170 | 0.266 | 0.097 |
| `0020_holdout_transition_grass_to_wood_t001` | completed | 525566494 | True | True | 92.538 | 90.553 | 0.164 | 0.225 | 0.104 |
| `0021_holdout_transition_grass_to_wet_grass_t001` | completed | 2116805561 | True | True | 91.185 | 88.760 | 0.158 | 0.231 | 0.122 |
| `0022_holdout_transition_grass_to_wet_marble_t001` | completed | 4247304842 | True | True | 91.971 | 89.994 | 0.158 | 0.220 | 0.119 |
| `0023_holdout_grass_slope_-10_t001` | completed | 710395104 | True | True | 93.952 | 93.063 | -0.051 | 0.109 | 0.051 |
| `0024_holdout_grass_slope_-10_t001` | completed | 4125431487 | True | True | 91.393 | 89.752 | 0.301 | 0.351 | 0.072 |
| `0025_holdout_uneven_ground_t001` | completed | 2660895051 | True | True | 90.274 | 88.005 | 0.230 | 0.312 | 0.098 |
| `0026_holdout_stairs_10cm_t001` | completed | 3196833712 | True | False | 68.110 | 62.502 | 0.646 | 1.285 | 0.458 |
| `0027_holdout_concave_potholes_14cm_t001` | completed | 3913836622 | True | True | 83.232 | 66.987 | 0.368 | 0.564 | 0.267 |

## Aggregate statistics

Statistics below describe executed rollouts. These are raw measurements, not composite scores; rows are independent trials, not timestep samples.

| Metric | N | Mean | Median | p05 | p95 | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| achieved_vx_mean | 27 | 0.7424 | 0.7679 | 0.4211 | 1.078 | 0.07221 | 1.09 |
| vx_err_rms | 27 | 0.1479 | 0.1042 | 0.07353 | 0.2641 | 0.05119 | 0.4579 |
| pitch_abs_max | 27 | 0.09649 | 0.07443 | 0.04805 | 0.1808 | 0.03501 | 0.383 |
| saturated_frac_worst_joint | 27 | 0 | 0 | 0 | 0 | 0 | 0 |
| energy_J | 27 | 686.1 | 609 | 360.8 | 1160 | 139.2 | 1307 |
| action_score_mean_0_100 | 27 | 89.94 | 91.19 | 84.36 | 94.39 | 68.11 | 94.82 |
| action_score_p10_0_100 | 27 | 81.67 | 88 | 67.86 | 92.98 | 62.5 | 93.08 |
| mean_vx_body_mps | 27 | 0.7428 | 0.7678 | 0.4216 | 1.079 | 0.07219 | 1.09 |
| max_sustained_forward_2s_mps | 27 | 1.077 | 0.8765 | 0.4902 | 1.728 | 0.4365 | 1.731 |
| cot_abs | 27 | 0.3045 | 0.2656 | 0.1978 | 0.5002 | 0.1089 | 1.285 |
| cot_positive | 27 | 0.2499 | 0.2179 | 0.1718 | 0.4239 | 0.02897 | 0.9655 |
| cot_signed | 27 | 0.1953 | 0.1702 | 0.1439 | 0.3477 | -0.05096 | 0.6456 |
| time_to_80pct_command_s | 27 | 0.227 | 0.18 | 0.155 | 0.4 | 0.15 | 0.67 |
| max_command_overspeed_mps | 27 | 0.2979 | 0.1903 | 0.07493 | 0.7358 | 0.06507 | 0.7413 |
