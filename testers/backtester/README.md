# Realism back-test

The back-tester with the robot's real sensing and motors, and the cases it runs. Use it to check a policy under
conditions closer to the robot than the arena's: a Mahony attitude filter, gyro bias and noise, delayed actions and
observations, the organisers' physics and the bench-measured leg motor curve.

| path | what it is |
|---|---|
| `backtester/` | the realism back-tester (`python -m backtester`). It also holds what the multi-net policy's own copy of the back-tester added (the `hw_strict`, `wheel_loss_scale` and `overspeed_torque` scenario fields, `noise_model.py`, `terrain_catalog.py`; all off by default), so that copy is gone. Beyond that copy it adds the `--physics organisers`, `--leg-curve bench`, `--attitude-estimator mahony`, `--sensor-noise-json` and `--fall-rule` options, `examples/sensors_hardware.json` and `test_realism.py`. |
| `cases/real.json` | the 21-case safety and speed suite: flat dashes at 8.5 m/s with 0 and 5 kg, grass, tussock, marble, wet patches, grip drop, roots, 10 cm curb, +/-5 degree and cross slopes, full stops, a lane change. |
| `cases/yaw_lat.json` | the 13 yaw and lateral cases: standing strafe both ways, spin in place both ways, yaw step while walking, moving strafe at 3 and 6 m/s, steady turn at 5 m/s, strafe with yaw at 2 m/s, and low-grip and 5 kg variants of strafe and spin. |
| `cases/slope_push.json` | 54 steep-slope and push cases: slopes of 15 to 30 degrees up, down and across, pushes of 100 to 600 N with 0 to 15 kg payload, moving pushes, pushes on slopes, and two opposite 300 N shoves at 3.5 m/s. |
| `cases/mixed_types.json` | 41 cases of other types: stairs, rough ground, rubble, potholes, roots, curb, rough surface patches, surface changes, friction 0.06 to 0.20, stop-go, emergency stop, reverse, zigzag turns, friction drops, and 10 kg and off-centre payload dashes. |
| `cases/roll_over_17.json` | 10 cases of this policy whose peak roll goes past 17° in the 1 Dec re-run (realistic sensing, seed 42): the lane change, the 100 m dash, downhill and cross-slopes, 600 N pushes, 10 cm-step stairs. Use them to check a change that should reduce roll. |
| `scenes/` | the 44 scene files the cases name. The repo ignores `xmls/scene_*`, so `run_realism.sh` copies them next to `dhav1w.xml` (never over an existing file). |
| `scripts/sim2sim_mujoco_dhav1w.py`, `scripts/_*.py` | the back-tester's simulation driver and helpers (actuator curve, Mahony filter and delays, analytics, scene loading). Five helpers equal the starter `scripts/` files (`_chase_cam`, `_contacts`, `_pose_frame`, `_replay_recorder`, `_rewards`) and are stored only there; the driver falls back to the repository's `scripts/` for them. The others differ from the starter files of the same names, so they stay here. |
| `scripts/run_realism.sh` | runs one policy, one sensing preset and one seed on one case file. |
| `scripts/make_slope_scenes.py` | writes the tilted-floor scenes `slope_push.json` needs (`scene_competition_slope_{up,down}_{15,20,25,30}.xml`, `scene_adv_cross_slope_{15,20,25}.xml`). The repo ignores `xmls/scene_*`, so run it before the slope cases: `python testers/backtester/scripts/make_slope_scenes.py xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml xterra_loco/mjlab/assets/dhav1w/xmls`. |
| `results/<suite>/<policy>__<preset>_M1_s<seed>/` | `summary.csv` (one row per case), `summary.md` and `metrics.json` of each run. `M1` is the bench leg curve, used in every run. |

## Sensing presets

| preset | action delay | observation delay | Mahony kp |
|---|---|---|---|
| `real` | 5 ms | 0 | 0.5 |
| `hard` | 10 ms | 5 ms | 1.0 |

The 84-case protocol is `cases/real.json` x {`real`, `hard`} x seeds {42, 7}: 21 x 4 = 84 cases per policy.
`yaw_lat`, `slope_push` and `mixed_types` are run at seed 42 with both presets. Per-case seeds derive from the base seed and the case id,
so a case keeps its seed when the suite changes.

## Run

```bash
export REPO_ROOT=$PWD          # the repo root; run with a Python that has torch and mujoco
testers/backtester/scripts/run_realism.sh $PWD/submission real 42 real  /tmp/out_real
testers/backtester/scripts/run_realism.sh $PWD/submission hard 42 yaw_lat /tmp/out_yaw
# the 10 roll-over-17 cases, one process (under 10 minutes on an Apple-silicon laptop, one worker):
testers/backtester/scripts/run_realism.sh $PWD/submission real 42 roll_over_17 /tmp/out_roll --workers 1
```
The policy folder must be an absolute path. Add `--video` to save an MP4 per case. Results differ a little between machines (the same case can peak a few degrees apart), so compare against `results/`, not bit for bit.

`summary.csv` has `safety_pass`, `mission_success`, `finish_100m_s`, `max_tilt_deg`, `lateral_excursion_m`,
`vy_rmse_mps`, `yaw_rmse_radps`, `mean_vy_body_mps` and `mean_yaw_rate_radps` for every case. A case is unsafe when roll, pitch or total
tilt passes 70 degrees (`--fall-rule either`) or the robot's links collide with each other (`self_collision`).

The back-tester itself flags a case unsafe at that 70° rule. The 1 Dec comparison also applies the roll limit of 17° from vertical (roll only, `max_roll_abs_deg` in `summary.csv`), and for uphill and cross-slope cases that are driven, requires a mean forward speed of at least half the command. `summary.csv` does not apply those two extra rules; apply them yourself.

## Limits

- Simulation only. Nothing here was measured on the robot.
- The yaw and lateral cases hold the command for 6 s from standstill, apart from the moving cases,; they test tracking and safety, not the hardware's
  yaw-rate limit.
- `results/` holds summaries only (`summary.csv`, `summary.md`, `metrics.json` per run). Per-case time series are not stored.
- The yaw, slope and mixed cases set no distance target, so `mission_success` is false for slow cases. Judge them on `safety_pass`, tilt, `vy_rmse_mps` and `yaw_rmse_radps`.
- The rough surface patches and surface changes in `mixed_types.json` (driven at 5 to 6 m/s) are failed by every policy in the results. Treat them as a harsh test, not a ranking.
- Results are from one CPU container (1 Dec 2026). Safe counts on `real.json` differ from earlier runs on another machine for some policies; the cause is not traced.
