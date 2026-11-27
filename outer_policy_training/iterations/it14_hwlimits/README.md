# it14: hardware-limit fine-tune of it11_b600

This run starts from it11_b model_600, the primary submission. It targets the three problems hardware audit of it11_b found (`comparisons/hardware_audit.md` on the `it11-heading/v1-n_2026-11-05_05-07-training` branch).

The env is it10_heading's (every `XT_`/`XT10_` knob as for it11_b) plus five reward terms in `rewards.py`. Each `XT14_` weight defaults to 0, which reproduces it10_heading exactly. The observation and action layout is unchanged, so it11_b600 warm-starts without padding.

| Audit problem | Why the existing terms let it through | it14 term |
|---|---|---|
| Calf above its 9.52 rad/s no-load speed in 35/59 cases (peak 11.95). The knee also goes up to 0.09 rad past its −0.86 extension stop. | `limit_joint_vel` is −0.3 at u0 0.85, shared over all 12 leg joints. `limit_joint_pos` is linear and measured from the 0.9 soft limit. Neither is strong enough to stop a swing that lasts a few physics steps. | `calf_speed`: zero below 0.9 × no-load (8.56 rad/s), 1 at no-load, quadratic. `calf_stop`: zero until 0.10 rad from the hard stop, 1 at the stop, quadratic. |
| Wheel target at the ±45 clip 6–10% of the time at 4.5–5.5 m/s, with a raw demand of 53–74 rad/s. | Past the clip nothing reads the action, so no term has a gradient there. | `wheel_demand`: dead zone on the raw wheel action above 40 rad/s ÷ scale (`action_saturation_l2_term`). `wheel_speed`: zero at 36 rad/s, 1 at the 40 rad/s usable ceiling. |
| At zero command the robot settles into a crouch: −2.5 cm at 0 kg, −5.8 cm at 5 kg. | `base_height` is quadratic, so 2.5 cm costs 10 × 0.025² = 0.006/s. `stand_still` only applies once measured speed is below 0.1 m/s. Only 0.3 × 0.15 of envs see the deploy condition (nominal pose command and zero twist). | `zero_cmd_stance`: linear joint L1 from `default_joint_pos` plus 10 × \|height error\|, gated on the command only. `XT14_POSE_DEFAULT` 0.5 and `XT14_STANDING` 0.2 raise the share of envs that see the deploy condition. |

## Gate (CPU, 8 envs)

`check_it14.py` pins half the envs at `--vx` and half at zero, on flat ground with the nominal pose and no pushes. It prints each it14 term's per-second value and the audit's own quantities. On it11_b model_600 at 5.5 m/s with every weight set to 1:

| Quantity | it11_b600 |
|---|---|
| Calf peak speed / share of steps above no-load | 12.39 rad/s / 1.15% |
| Calf minimum margin to the extension stop | −0.07 rad (past the stop) |
| Wheel demand peak / share above 40 / share at the 45 clip | 57.5 rad/s / 8.4% / 2.4% |
| Standing base height | 0.4366 m (nominal 0.44049) |
| Raw term rates, moving: calf_speed / calf_stop / wheel_demand / wheel_speed | 0.147 / 0.009 / 0.083 / 0.042 per s |
| Raw term rate, standing: zero_cmd_stance | 2.77 per s |

The `a` weights make these cost about 0.4, 0.1, 0.17, 0.04 and 5.5 per second. The total net reward is about 1 per second, and directional progress at speed is about 6 per second. The `b` weights double them.

## Runs (4096 envs, chained to 600 iterations)

```bash
# warm start: it11_b model_600 with std reset to 0.5 legs / 0.3 wheels (it13's lesson: std > 0.8 slows the policy)
python iterations/it10_heading/pad_ckpt.py logs/runs/it11_b_600/model_600.pt \
    logs/runs/it14_warm/b600_std05.pt --leg_std 0.5 --wheel_std 0.3
# from the run directory, with repo/ and the warm start in place:
bash repo/iterations/it14_hwlimits/launch.sh a b
```

`launch.sh` holds the full knob set. It is it11_b's env plus `XT_ENTROPY=0.002 XT_STD_MAX=0.6`, with these it14 weights:

| Run | calf_speed | calf_stop | wheel_demand | wheel_speed | zero_cmd_stance |
|---|---|---|---|---|---|
| it14_a | −3 | −10 | −2 | −1 | −2 |
| it14_b | −6 | −20 | −4 | −2 | −4 |

## Choosing a checkpoint

Pick by eval, not by reward. Run the handover checklist (`handover.md` §4) plus the audit suites (`dash_holdout`, `terrain_hs_3to5`, `dash_topspeed_5p5`, `stand_zero_cmd` under the `it11-heading/v1-n_2026-11-05_05-07-training` branch's `suites/`), then rerun `hw_audit.py`. A checkpoint fixes the audit if all of the following hold:

- calf speed stays at or below 9.52 rad/s, and the calf never passes −0.86;
- the wheel target is never at the ±45 clip;
- the zero-command base height is within 1 cm of 0.44049 at 0 kg and within 2 cm at 5 kg;
- the 100 m dash and the scorecard stay within about 0.5 s and 1 point of it11_b600.

Package with `make_submission.py <model_N.pt> <params> <name> --add_gI 12 --vx 5.5`, as for it11_b600.

## Results (5 November 2026)

Round 2 added `c` (wheel demand ceiling 44, calf shoulder from 9.0 rad/s, stop margin 0.05), `d` (c's weights, warm-started from b model_599) and `z` (no it14 terms: same warm start, std cap and command mix, to isolate the setup's cost). The full table is in `results/it14_eval/compare_all.md`. All numbers are at model_599 on the it11_b hardware-audit suites.

| Metric | it11_b600 | b | c | d | z (control) |
|---|---|---|---|---|---|
| Cases with calf > 9.52 rad/s / worst share | 35/59 / 4.3% | 8/59 / 1.4% | 22/59 / 0.9% | 16/59 / 0.3% | 32/59 / 4.3% |
| Calf peak / margin to stop | 11.95 / −0.090 | 11.17 / −0.021 | 10.89 / −0.062 | 10.27 / −0.070 | 12.02 / −0.092 |
| Wheel at 45 clip (worst share) / raw peak | 9.7% / 74 | 0.1% / 49 | 0.9% / 53 | 0.2% / 47 | 21.7% / 88 |
| Stance z 0 kg / 5 kg (nominal 0.4405) | 0.415 / 0.382 | 0.436 / 0.425 | 0.444 / 0.435 | 0.441 / 0.431 | 0.421 / 0.400 |
| Safe cases | 58/59 | 59/59 | 59/59 | 59/59 | 59/59 |
| Top-speed 100 m / dash mean 100 m (s) | 18.16 / 25.74 | 23.39 / 30.60 | 20.52 / 29.09 | 21.86 / 32.30 | 19.41 / 26.26 |

- The setup alone (z) costs 1.2 s at top speed and fixes nothing, so the rest of the speed loss comes from the hardware terms.
- Stance (problem 3) is fixed in b, c and d.
- The wheel clip (problem 2) is down 10–50×, but no checkpoint has it at zero.
- Calf overspeed (problem 1) is reduced but not eliminated. The remaining excess happens in swing extension while the motor brakes, so a reward on joint speed trades directly against stride speed.
- No checkpoint meets the 0.5 s speed criterion. c is the best balance.
