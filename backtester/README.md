# DHAV-1W Backtester

The backtester adds command/friction timelines, asymmetric and moving payloads,
physics-rate safety and work measurement, actual 100 m finish times, sustained
speed and mission outcomes. It reports measurements and pass/fail results,
without a per-case or suite composite. Use the single challenge-aligned
technical proxy in [`scripts/scorecard_dhav1w.py`](../scripts/scorecard_dhav1w.py)
when one aggregate policy score is needed. Read [the metric contract](../docs/VELOCITY_METRICS.md)
before comparing policies.

Generated terrain and legacy scene contact parameters now override the wheel
defaults, so named surface friction profiles reach wheel contacts. Default runs use the
**organisers' solver** (`--physics organisers`: 0.5 ms, RK4, `impratio=100`, exactly what
their `scripts/sim2sim_mujoco_dhav1w.py` on `main` runs from `dhav1w.xml`) and a 20 ms
policy interval; see [Physics presets and hardware realism](#physics-presets-and-hardware-realism).
Safety follows the challenge's absolute 70 degree pitch/roll and self-contact limits. See
[working assumptions and open questions](../docs/clarifs.md) before treating a
proxy material or load as calibrated hardware physics.

Generate the focused suite with `python -m backtester.competition_suite --profile quick`.
Other profiles are `full`, `dash`, `stress`, `visual` and `long`; `--split holdout` generates a
separate parameter/rough-geometry variant. The visual profile contains two
robust cases for MP4 review. The long profile contains 21 cases and reports the
same measurements and mission outcomes as the other profiles.
The quick profile uses 0.3 and 0.5 m/s commands within the baseline
`deploy.yaml` limits. Higher-speed profiles retain frontier probes; check
`command_envelope_status` in `summary.csv` to identify commands outside the
policy descriptor.
For the single 0–100 technical proxy, use
[`scripts/scorecard_dhav1w.py`](../scripts/scorecard_dhav1w.py); its formulas,
assumptions and limits are documented in [the scorecard guide](../docs/XTERRA_SCORECARD.md).
The 60/25 categories follow the problem statement; COT is included in its dash
component, and safety is a pass/fail gate with no extra points. Per-action
judgments remain diagnostics and do not contribute to the aggregate score.
Run suites using the ordinary CLI below. `python -m backtester.compare BASELINE CANDIDATE --out comparison.md`
requires complete matching scenarios, seeds, source and asset hashes.
The team's fixed evaluation command, zip contents and four-field chat line are
in [the team handoff protocol](../iterations/TEAM_BACKTEST_PROTOCOL.md).

Generate the long measurement suite and two review cases:

```bash
python -m backtester.competition_suite --profile long --split tune
python -m backtester.competition_suite --profile visual --split tune
python -m backtester --policy /path/to/checkpoint.pt --suite backtester/examples/long_tune.json --seed 42 --out results/backtester/long-run
python -m backtester --policy /path/to/checkpoint.pt --suite backtester/examples/visual_tune.json --seed 42 --video --out results/backtester/visual-review
```

For the scorecard battery, run `python scripts/scorecard_dhav1w.py --policy
/path/to/checkpoint.pt`. Its one aggregate value is `total` in the emitted
`analysis/scorecard/<run>__<checkpoint>/scorecard.json`; the file also gives
the dash and simulation components. Quick-battery results are a separate
comparison set. For randomized uncertainty runs in the regular backtester, use
`--mode robustness --trials N`, which multiplies the number of suite attempts
by N; those results remain raw measurements and pass/fail outcomes.

Version 2 manifests use stable scenario/trial seeds and stricter resume
fingerprints. Start a new output folder for evaluations made with this version;
old version 1 results remain historical evidence. Video encoding streams frames
to disk, and a renderer preflight reports missing graphics access before starting
the batch. A case timeout can be set with `--case-timeout SECONDS`.

The backtester runs repeatable MuJoCo policy rollouts using this repository's
sim-to-sim driver. Each run records its inputs, policy-rate replay, physics
analytics, events, summaries and optional terrain video. Commands below assume
the current directory is the repository root. The release archive is
`dist/xterra-dhav1w-backtester.zip`; it includes the simulator code, scenes,
backtester, pinned runtime requirements and the `iterations/xterra_baseline_package`
reference policy. Rebuild it with `python -m backtester.package_release`; the
archive includes `BUILD-MANIFEST.json` with source-file hashes. Extract it and
run commands from its root folder.

## Supported setup

Use 64-bit CPython 3.12. The pinned runtime packages support:

| Platform | Supported setup |
|---|---|
| macOS | macOS 14 or newer on Apple Silicon. Use CPU inference. The pinned PyTorch release does not provide an Intel Mac wheel. |
| Linux | 64-bit x86_64 or aarch64 with glibc 2.28 or newer; Ubuntu 22.04 or newer is a practical baseline. CPU works; CUDA is optional with a compatible NVIDIA driver and PyTorch build. |
| Windows | Windows 10/11, 64-bit x86_64. CPU works; CUDA is optional with a compatible NVIDIA driver and PyTorch build. |

The Python MuJoCo wheel includes the MuJoCo library; a separate MuJoCo
desktop application is not required. See the [MuJoCo Python installation docs](https://mujoco.readthedocs.io/en/stable/python.html) and the
[PyTorch install selector](https://pytorch.org/get-started/locally/) for
platform and accelerator details.

## Install

Create the environment from the repository root. This backtester uses its own
dependency list; the root `requirements.txt` is for the full training stack.

### macOS and Linux

Install Python 3.12, then run:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r backtester/requirements.txt
```

### Windows PowerShell

Install 64-bit Python 3.12 from [python.org](https://www.python.org/downloads/windows/),
then run:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r backtester/requirements.txt
```

If PowerShell blocks environment activation, use the environment's interpreter
directly instead:

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r backtester/requirements.txt
```

For Command Prompt, activate with `.venv\Scripts\activate.bat`; the same
`python -m pip` commands then apply.

When the environment is not activated in PowerShell or Command Prompt, use
`.venv\Scripts\python.exe` in place of `python` in the run commands below.

### Optional CUDA setup

The default install is suitable for CPU backtests. For NVIDIA CUDA, use the
[PyTorch install selector](https://pytorch.org/get-started/locally/) to install
the matching PyTorch 2.13.0 wheel for your OS and CUDA version, then install
the requirements file. Confirm `python -c "import torch; print(torch.cuda.is_available())"`
reports `True` before expecting CUDA inference. MuJoCo simulation itself can
still run on CPU.

## Prepare the scene and run a 10-second nominal suite

The repository's `scene_*.xml` wrappers are generated and ignored by Git. Build
the flat scene wrapper once in a fresh checkout:

```bash
python scripts/_scene_builder.py flat
```

The checked-in quick suite uses this repository's
`xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml` model and contains two
10-second cases. Run it with or without video:

```text
python -m backtester --policy iterations/xterra_baseline_package/final.pt --model xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml --suite backtester/examples/quick_suite.json --mode nominal --out results/backtester/quick-nominal-video --video
```

`duration_s` is set per scenario in the suite. The previous 4-second examples
were short smoke runs; the checked-in quick suite now runs each case for 10
seconds. Increase a scenario's `duration_s` for longer rollouts. A video is
only written when `--video` is supplied at run start.

## Quick reference: terrain and suite runs

Create an individual terrain scene with the scene builder. Generated MJCF
files are written beside the DHAV-1W robot model:

```bash
python scripts/_scene_builder.py flat
python scripts/_scene_builder.py uneven --noise-height 0.06
python scripts/_scene_builder.py potholes --depth 0.14
python scripts/_scene_builder.py stairs --step-height 0.10
python scripts/_scene_builder.py drop --drop-height 1.0
```

Use one of the suite generators to run several terrain and disturbance cases
with one command. The checked-in `quick_suite.json` is a two-case smoke set;
the generated `quick` competition profile is a broader nine-case regression
set.

```bash
# Build and run the generated policy regression suite.
python -m backtester.competition_suite --profile quick --split tune
python -m backtester --policy iterations/xterra_baseline_package/final.pt --suite backtester/examples/quick_tune.json --mode nominal --seed 42 --out results/backtester/quick-tune

# Full suite includes concave potholes, a dynamically coupled 3-axis payload,
# wet-marble friction, a 10 cm step at speed and lateral pushes.
python -m backtester.competition_suite --profile full --split tune
python -m backtester --policy iterations/xterra_baseline_package/final.pt --suite backtester/examples/full_tune.json --mode nominal --seed 42 --out results/backtester/full-tune

# Compare randomized parameters on outdoor material terrains.
python -m backtester.terrain_suite --tier regression --split tune
python -m backtester --policy iterations/xterra_baseline_package/final.pt --suite backtester/examples/terrain_regression_tune.json --mode robustness --trials 10 --seed 42 --out results/backtester/terrain-regression

# Run the explicit extreme cases (drop, repeated lateral pushes and spring mass).
python -m backtester.competition_suite --profile stress --split tune
python -m backtester --policy iterations/xterra_baseline_package/final.pt --suite backtester/examples/stress_tune.json --mode nominal --seed 42 --out results/backtester/stress
```

The standard profiles are `quick`, `full`, `dash`, `long`, `visual` and
`stress`. The outdoor terrain tiers are `smoke`, `regression`, `robustness`,
`stress` and `visual`; `regression` and `robustness` accept a `tune` or
`holdout` split. Use the holdout suite for final paired comparisons, keeping
the policy, seed, mode, number of trials and solver timestep fixed. Use
`--video` on runs you want to inspect visually; videos are emitted per case.
Solver step, `impratio` and integrator come from `--physics` (default `organisers`), which
overrides the suite's own values; `--sim-timestep`, `--impratio` and `--integrator` override
the preset. All three are recorded in the run manifest and in every summary row.

Terrain tokens include `flat`, `uneven:0.06`, `potholes:0.14`, `stairs:0.10`,
`drop:1.0`, `surface:grass`, `surface:wet_marble`, `surface:gravel`, `transition:grass:wood` and
`slope:grass:10`. Pothole depth is in metres; it creates two concave bowl
profiles from touching collision tiles. This is a deterministic terrain
approximation, so note the tile spacing when interpreting impact results.

Motor response noise is enabled by default in simulator and suite runs: a
seeded, first-order-correlated Gaussian torque disturbance with RMS equal to
1% of the current motor torque capacity and a 20 ms correlation time. It is
added to commanded motor torque before the torque-speed/effort limit, so the
robot moves differently and its simulated IMU senses the resulting motion.
This is an engineering noise model, not a measured motor characterization.
Tune or disable it with `--motor-noise-std 0.02` or `--motor-noise-std 0`;
change its correlation time with `--motor-noise-correlation-s 0.05`. The
separate `sensor_std` / `sensor_bias` scenario options add noise directly to
policy observations and do not represent motor noise.

### Physics presets and hardware realism

Training, this backtester and the organisers' evaluator used to run different physics.
Three settings changed between them. A policy's speed can depend on the first two:

| | Organisers' evaluator (`main`) | mjlab training | Old backtester default |
|---|---|---|---|
| Physics step | 0.5 ms (`dhav1w.xml:24`) | 5 ms | 5 ms |
| Integrator | RK4 | implicitfast | RK4 |
| `impratio` | 100 | 10 (`env_cfgs.py:109`; Stride trains at 100) | 10 |

`--physics` picks one solver for **every** case and overrides the suite's own
`sim_timestep` / `impratio` (all arena levels pin 0.005). When a suite asked for
something else, its value is kept in the case scenario as `suite_sim_timestep` /
`suite_impratio` / `suite_integrator`.

| `--physics` | Step | Integrator | `impratio` | Use |
|---|---|---|---|---|
| `organisers` (default) | 0.5 ms | RK4 | 100 | The organisers' published evaluator; the reference for decisions |
| `team` | 5 ms | RK4 | 10 | The old default; reproduces earlier arena numbers bit for bit |
| `training` | 5 ms | implicitfast | 10 | What mjlab trains in; shows what the policy learned against |
| `scenario` | suite value, else 5 ms | scene's own | suite value, else 10 | The old rule |

`organisers` is about 2.7x slower than `team` (an 8 s dash: 27 s vs 10 s of wall time on one CPU).

**Timestep convergence gate.** The real robot is the limit of the simulation as the
step goes to zero, so a result that changes with the step is a numerical artefact, not
something the policy can rely on. `backtester.convergence` runs one suite at several steps
(default 5, 2.5 and 0.5 ms) and compares every case with the finest. A case **diverges** when:

- best-2 s speed or finish time moves more than 5%;
- progress moves more than 0.05;
- max roll, pitch or tilt moves more than 10 degrees;
- yaw RMSE moves more than 0.1 rad/s;
- safety pass/fail flips.

Exit code 3 means at least one case diverged. Any other backtester flag passes through.

```bash
python -m backtester.convergence --policy submission/final.pt --deploy-cfg submission/deploy.yaml \
    --suite arena/levels/spd_flat.suite.json --out results/convergence/spd_flat
python -m backtester.convergence ... --physics training --timesteps 0.005 0.0025   # training solver
```

It writes `<out>/dt_<step>/` (ordinary runs), `convergence.json` and `convergence.md`.

**Hardware realism.** These options are all off by default, matching the organisers'
evaluator. Each is a CLI default for every case and a scenario field of the same name. The
three delays are also randomizable in `robustness` / `stress` mode.

| Option / scenario field | What it models |
|---|---|
| `--action-delay-s` / `action_delay_s` | Leg actuator delay in **seconds**: the PD law uses targets this old. Training uses 1-4 physics steps = 5-20 ms at 5 ms, but because it counts steps, changing the step changes it. This option counts seconds, so it doesn't |
| `--wheel-action-delay-s` / `wheel_action_delay_s` | The same for the wheels. Training has none |
| `--obs-delay-s` / `obs_delay_s` | The policy sees encoder, gyro and attitude readings this old (bus and filter latency). Command and last action are never delayed |
| `--attitude-estimator mahony` / `attitude_estimator` | Projected gravity from a Mahony filter on the simulated IMU (gyro + `imu_lin_acc` accelerometer, every physics step), replacing the simulator's true orientation. Under hard acceleration the accelerometer stops pointing along gravity and the estimate tilts: 4 m/s² forward reads as ~22° of pitch. `--mahony-kp` (default 0.5, the reference Mahony gain), `--mahony-ki`, `--accel-noise-std` |
| `--sensor-noise-json FILE` | One sensor model for every case. Per channel it sets white noise (`std`), a fixed calibration bias (`bias`) and a bias random walk (`walk`, units per √s). The gyro bias also drives the Mahony filter. A scenario's own `sensor_std` / `sensor_bias` / `sensor_walk` randomization overrides it per channel. Example: `backtester/examples/sensors_hardware.json` (an engineering guess, not a measurement) |
| `--fall-rule roll_pitch\|tilt\|either` / `fall_rule` | What fails a run at 70°. The default is the problem statement's wording, \|roll\| or \|pitch\|. Total tilt can exceed 70° while both are under it (DriveLab saw 72° tilt with roll 67° and pitch 37°). Both rule times are always reported: `fell_roll_pitch_rule_at_s` and `fell_tilt_rule_at_s` |

Summary rows add these columns:

- `integrator`, `impratio`
- `fall_rule`, `fell_roll_pitch_rule_at_s`, `fell_tilt_rule_at_s`
- `action_delay_s`, `wheel_action_delay_s`, `obs_delay_s`
- `attitude_estimator`, `attitude_error_max_deg`, `attitude_error_mean_deg`

The filter's angle error against the truth is reported even though the policy only sees the estimate.

**The Mahony gain matters.** On an 8 s, 8.5 m/s dash with the F2 router, kp 0.2 and 0.5
reached 6.8 m/s best-2 s, with up to 4-8° of attitude error (measured before the flat floor
carried the wheel's contact values, so absolute speeds are from μ 1.0 / no rolling drag). kp 1 and 3 reached only
2.0-2.2 m/s, with 12-24° of error: the router never left slow mode. The real robot's
attitude filter and gain are unknown, so treat a gain sweep as a robustness check rather
than one number.

```bash
python -m backtester --policy submission/final.pt --suite arena/levels/L1.suite.json --mode stress \
    --action-delay-s 0.015 --wheel-action-delay-s 0.01 --obs-delay-s 0.005 \
    --attitude-estimator mahony --sensor-noise-json backtester/examples/sensors_hardware.json \
    --fall-rule either --out results/L1_hw
```

### Running faster

| Option | Effect (measured on this repo's F2 router, i7-14700HX) |
|---|---|
| `--workers N` (default: half the logical CPUs, capped at the number of cases) | Runs N cases at once, each driver with one math thread (`OMP_NUM_THREADS=1`). 16 eight-second cases: 107 s sequential, 9 s with `--workers 8`, every summary value identical. Use up to the number of physical cores |
| `--solver cg` | MuJoCo's CG solver instead of Newton. Same convex problem: on 19 router cases at the organisers' physics, at most 0.7% difference in any metric (mean 0.04-0.08%) and no safety flips. Physics per step is ~1.9x faster, but the driver's own per-step Python (safety and metric checks at 2 kHz) is now about as costly as `mj_step`, so wall time barely moves. Presets keep Newton, as the organisers run |

Where an 8 s case at 0.5 ms (16,000 physics steps) spends its time after these changes:

| Part | Time |
|---|---|
| `mj_step` | 3.2 s |
| Mission telemetry (`observe`) | 2.7 s (was 4.2 s, before vectorising its contact scan and caching constants) |
| Contact and analytics probes | about 1 s |
| Startup (imports, policy load) | about 1.5 s |

A suite is bounded by its longest case once `--workers` covers it.


**How good the surfaces are.** Obstacle geometry is accurate rigid-body MuJoCo contact: bumps,
potholes, stairs, slopes and rubble. The named materials in `terrain_catalog.py` (grass, wet
grass, dirt, gravel, sand, mud, wet marble, wood, pavement) are **not** material simulations.
Each one is a MuJoCo contact setting (friction, softness, small roughness bumps), labelled
`engineering_proxy_uncalibrated`. None of them sink or shear.

**Rolling resistance.** The third friction value is rolling resistance. The resisting torque
is that value times the normal force, so the rolling coefficient is the value divided by the
0.086 m wheel radius. Values are anchored on the organisers' own wheel value, 0.01 m, used on
hard ground:

| Surface | Value (m) |
|---|---|
| pavement, wood, wet marble | 0.01 |
| dirt | 0.013 |
| grass, wet grass | 0.015 |
| gravel | 0.018 |
| sand | 0.025 |
| mud | 0.03 |

These are estimates, not measurements. Before this change every named surface used 0.002, so
grass, sand and mud rolled **5x more easily than the plain floor**, which flattered every
off-pavement result. `--rolling-scale` (also a randomizable scenario field, `rolling_scale`)
multiplies the terrain's value.

**Real soft ground (terramechanics).** `soft:<soil>[:seed]` scenes (`build_soft_scene`;
committed: `scene_soft_{dry_sand,wet_sand,soft_sand,mud,mud_firm,gravel_loose}_s1.xml`) are a
hard start pad followed by a 40 m soil strip. `scripts/_media.py`, ported from DriveLab (PR #19),
computes for each wheel:

- Bekker-Wong pressure-sinkage;
- compaction rolling resistance;
- slip-dependent Mohr-Coulomb traction;
- ploughing forces on any other body part that sinks.

The soils are textbook (Wong) sets: dry, soft and wet sand, loose and packed gravel, firm and
sticky mud, fresh and packed snow. `--soil-scale` (randomizable, `soil_scale`) multiplies the
soil stiffness and cohesion. Results report `media_wheel_sinkage_max_m`,
`media_compaction_resistance_mean_N` and `media_plough_steps`.

The forces use the state at the start of each physics step, so run soft ground at the
organisers' 0.5 ms step. Example, F2 router, 5 m/s command, 8 s (best-2 s speed / max sinkage /
COT):

| Surface | Best-2 s speed | Max sinkage | COT |
|---|---|---|---|
| Flat (organisers' floor: rolling 0.01 m) | 5.57 m/s | - | 0.81 |
| Wet sand | 5.65 m/s | 2.3 cm | 0.72 |
| Firm mud | 5.33 m/s | 2.9 cm | 0.78 |
| Dry sand | 4.92 m/s | 4.2 cm | 0.83 |

Wet sand comes out faster than the hard floor because the organisers' wheel rolling value
(0.01 m, Crr about 0.12) is high for a hard surface. Compare soils with each other, not with
the floor, until the real wheel's rolling resistance is known.

**The organisers' battery.** `python -m backtester.organisers_battery --deploy-cfg <deploy.yaml>`
writes `examples/organisers_battery.json`: 92 cases with the exact commands, durations and
terrains of `main:scripts/eval_hs_dhav1w.sh` (`TERRAIN=1`):

- flat, at vx -2..3, vy +-1.5 and wz +-2;
- the pose sweeps;
- 6 cm uneven and 8 cm stairs at reduced speed, with the spawn turned toward the stairs.

It runs on the organisers' own scenes (`scene_org_{flat,uneven,stairs}.xml`, generated by
`main`'s scene builder). The wheel's contact parameters (0.8 / 0.02 / 0.01, default softness)
are written onto the terrain, because `main`'s evaluator lets the wheel supply them. The
metrics are this backtester's, not their steady-state summary.

### Hardware brackets

The organizers measured the motor limits (40/40/80/14 N·m, no-load speeds
19.03/19.03/9.52/45 rad/s) but have no torque–speed curve, driver behaviour,
gear ratios or friction data (clarifications Q35). The default run uses one
reading of those unknowns: the training-side DC motor law. Three options cover
the pessimistic side, so a policy that passes them does not depend on the
unknowns:

| Option | Default | Pessimistic setting |
|---|---|---|
| `--overspeed-torque` | `brake`: above no-load speed the motor can only brake, as in training | `coast`: the driver drops out and applies zero torque until the joint is back under no-load speed |
| `--hw-strict` | Off | Any joint above its measured no-load speed, or more than 0.01 rad past its range, is a safety failure (`hw_joint_over_no_load_speed`, `hw_joint_past_stop`). Leg joint stops are stiffened to the stiffest stable MuJoCo limit: 80 N·m held against the knee stop sinks 0.0007 rad instead of 0.059, so overtravel above 0.01 rad means an impact into the stop. Impacts still overshoot (0.09 → 0.05 rad on 10 cm stairs) |
| `--wheel-loss-scale` | `1.0` | Scales wheel damping and frictionloss. The XML values are back-solved from the 40 rad/s loaded speed, not measured; 1.5–2.0 approximates grass |

A scenario can set `hw_strict`, `overspeed_torque` and `wheel_loss_scale`
itself, and `wheel_loss_scale` is randomizable. Every run reports
`no_load_speed_ratio_max` (per joint kind), `calf_no_load_ratio_max`,
`no_load_overspeed_fraction` and `joint_limit_violation_max_rad`, whether
strict or not.

```bash
python -m backtester --policy model.pt --suite suite.json --hw-strict
python -m backtester --policy model.pt --suite suite.json --overspeed-torque coast --wheel-loss-scale 2
```

## Live browser teleoperation

The sim2sim driver can serve a loopback-only control page for a loaded policy.
It uses Python's standard-library HTTP server, so no Flask install is needed.
The movement stick controls forward and lateral velocity; its distance from
center sets speed from zero to 5 m/s at the rim, and its direction sets the
forward/lateral components. The **Maximum linear speed** slider lowers that
cap. The second stick controls yaw. Keyboard and gamepad input are also
supported. Teleop defaults to symmetric ±5 m/s linear command limits; use
`--teleop-max-vx`, `--teleop-max-vy` or `--teleop-max-wz` to change the
per-axis limits.

For the preserved xTerra package:

```bash
python scripts/sim2sim_mujoco_dhav1w.py \
  --policy iterations/xterra_baseline_package/final.pt \
  --model iterations/xterra_baseline_package/scenes/scene_pavement_plane.xml \
  --deploy-cfg iterations/xterra_baseline_package/deploy.yaml \
  --teleop --teleop-port 8765 --no-analyze-rewards
```

Open `http://127.0.0.1:8765/`. The browser shows the live MuJoCo camera,
base-origin twist, robot/payload subtree COM speed and world velocity, simulated
IMU gyro and specific force (including gravity), body orientation, tilt, and
current command. A rolling 10-second vx/vy graph overlays command and measured
COM velocity. The left panel's
live action-judgment feed adds a newest-first entry after each policy action's
next-tick outcome is observed; it shows the diagnostic value and tracking,
stability, smoothness, and actuator-headroom components. The browser keeps the
latest 60 entries visible. The controls send zero after 0.75 seconds without a
browser heartbeat. **Hold zero** leaves the session running; **Restart
simulation** resets the rollout with the current terrain and payload and
returns the page to a fresh live session. **Stop simulation** ends the server
and writes run metrics, per-action `action_judgements.csv`, and analytics
under `analysis/sim2sim/`.
Interactive sessions retain metrics and the per-action log while skipping the
much larger physics-rate CSVs and plots, so repeated restarts do not fill the
disk.
The page binds to IPv4 loopback. The terrain selector offers pavement, the
8 cm uneven field, and 6 cm / 10 cm bump strips. **Apply terrain and payload**
restarts from the initial pose with the selected scene, payload mass (0–20 kg),
and payload COM height (0–0.4 m). Each session writes to its own analytics
directory. The lateral push buttons apply a selectable 1–1000 N force for
0.01–2 seconds along the robot's body-left/body-right axis; the defaults are
250 N and 0.10 seconds. Push timing, direction, magnitude, and duration are
recorded in `metrics.json` as `meta.teleop_pushes`.

## Find and review videos

Each case video is saved at
`<run>/cases/<case-id>/media/rollout.mp4`. For the quick suite command above,
the paths are:

```text
results/backtester/quick-nominal-video/cases/0001_flat_cruise_t001/media/rollout.mp4
results/backtester/quick-nominal-video/cases/0002_lateral_push_recovery_t001/media/rollout.mp4
```

The video includes the selected scene's terrain, sky and lighting, a follow
camera, simulation clock, scenario/terrain label, command and measured
velocity, pose and physics settings, plus per-joint delivered torque versus
speed-adjusted capacity. Its footer reports clipped actuators and peak joint
speed. Use a `scene_*.xml` wrapper as the model: the base `dhav1w.xml` has only
the robot and no floor or scene background. If a robot-only model is selected,
the HUD labels it `NO TERRAIN WRAPPER`. The actuator display is joint-side; the
model does not yet include calibrated electrical current or motor temperature.

On macOS, the interactive passive viewer uses MuJoCo's `mjpython` when
`--viewer` is enabled. MP4 recording uses MuJoCo's offscreen renderer and the
regular Python interpreter. Run rendering commands from a logged-in desktop
session. If macOS reports `CGLError: invalid CoreGraphics connection`, a
headless/background session cannot provide the required graphics connection.

Mission metrics now include command-phase timing and tracking, acceleration to
80% command, braking/overspeed, per-phase traveled distance and mechanical
cost, push settling and recovery latency, and rollout simulation-to-wall-time factor. Per-phase
records are available in `mission_metrics.json`; 50 Hz mission telemetry stays
in `mission.csv`. These files contain raw values and mission/safety flags, not
composite score factors. Each case also gets an
`analysis/action_judgements.csv` row per policy action, with next-tick tracking,
stability, smoothness, actuator-headroom and safety components. It is an
interval diagnostic, not causal credit for an individual action and not an
input to the policy score. `metrics.json` and `summary.md` count mission and
instrumented safety failure causes.

On Linux, the driver selects EGL by default for offscreen video when no X11
`DISPLAY` is set. A headless GPU run needs a working EGL driver. For headless
CPU rendering on Ubuntu/Debian, install OSMesa with `sudo apt-get install
libosmesa6` and set `MUJOCO_GL=osmesa` before launching; with a desktop
display, the normal GLX path can be used. On Windows, use a desktop session
with a working OpenGL driver for video or the interactive viewer. See MuJoCo's
[rendering documentation](https://mujoco.readthedocs.io/en/latest/programming/rendering.html).

## Generate terrain and physics scenarios

For broader named-surface coverage, see the [outdoor terrain suite guide](TERRAIN_SUITE.md).
It adds pavement, wood, grass, dirt, gravel, sand, mud, wet grass, wet marble, material
transitions, per-terrain gates, and tune/holdout variants.

Generate the terrain XML assets and an 11-case physics/terrain suite:

```bash
python -m backtester.generate_suite
```

Then run the generated suite. Every case contains its own model path, so no
shared `--model` override is needed:

```text
python -m backtester --policy iterations/xterra_baseline_package/final.pt --suite backtester/examples/terrain_physics_suite.json --mode nominal --out results/backtester/terrain-physics-review --video
```

The generated cases include flat cruise, loaded low-grip motion, uneven ground,
stairs, a drop landing, a concave pothole course, a moving xyz payload, two
consecutive lateral forces at speed, a spring-mounted mass and a coarse-step
solver check. Scenario durations are set per case. The suite also records
example randomization bounds for payload, friction, actuator capacity, pushes
and sensor effects. Those values are illustrative; replace
them with measured tolerances or documented uncertainty before interpreting
robustness results as hardware readiness.

This is seeded **test-rollout data generation**: the generator creates the
fixed scenario set, and robustness runs sample the ranges declared in that
set. It saves policy and physics logs and evaluation outcomes for inspection
and comparison. It does **not** create a general-purpose, labeled ML training
dataset, define train/validation splits, or synthesize labels. Terrain types
and their dimensions remain the explicit cases in the suite; randomization
does not invent new terrain geometry.

## Nominal, robustness and stress modes

The quick suite includes ranges for payload, surface friction, actuator
capacity, sensor noise/bias and push velocity. Run seeded robustness or stress
trials with:

```text
python -m backtester --policy iterations/xterra_baseline_package/final.pt --model xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml --suite backtester/examples/quick_suite.json --mode robustness --trials 20 --seed 42 --out results/backtester/quick-robustness

python -m backtester --policy iterations/xterra_baseline_package/final.pt --model xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml --suite backtester/examples/quick_suite.json --mode stress --trials 8 --seed 42 --out results/backtester/quick-stress
```

`nominal` runs each case once with its explicit values. `robustness` samples
each declared range uniformly. `stress` alternates range endpoints; it does
not cover every possible combination. Reuse the same suite, mode, trial count
and seed when comparing policies. The random variation is bounded by the
suite's declared ranges; it does not automatically discover new ranges or
generate new terrain definitions.

## Scenario suite format

Every scenario needs a unique `id` and a model path. Paths may be absolute or
relative to the repository root. `duration_s` is the simulated duration for
that scenario. Supported fields include:

```json
{
  "id": "forward_cruise",
  "model": "xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml",
  "cmd_vel": [1.0, 0.0, 0.0],
  "duration_s": 10.0,
  "payload_kg": 0.0,
  "payload_com_x": 0.0,
  "payload_com_y": 0.0,
  "payload_com_z": 0.1,
  "friction_scale": 1.0,
  "actuator_scale": 1.0,
  "spawn_x": 0.0,
  "spawn_y": 0.0,
  "spawn_z": null,
  "spawn_yaw": 0.0,
  "push_vel_mps": 0.3,
  "push_vel_dir": [0.0, 1.0, 0.0],
  "payload_motion": {
    "amplitude_x_m": 0.02,
    "amplitude_y_m": 0.05,
    "amplitude_z_m": 0.01,
    "period_s": 2.5,
    "phase_rad": 0.0
  },
  "impulses": [
    {"start_s": 3.0, "duration_s": 0.1, "force_n": 250.0,
     "direction": [0.0, 1.0, 0.0], "frame": "world"},
    {"start_s": 3.18, "duration_s": 0.1, "force_n": 250.0,
     "direction": [0.0, 1.0, 0.0], "frame": "world"}
  ],
  "spring_mass": {
    "mass_kg": 0.8,
    "stiffness_n_m": 180.0,
    "damping_n_s_m": 4.5,
    "initial_displacement_m": 0.06,
    "travel_m": 0.15
  },
  "randomize": {
    "payload_kg": [0.0, 3.0],
    "friction_scale": [0.8, 1.2],
    "actuator_scale": [0.85, 1.0],
    "sensor_std": {"base_ang_vel": [0.0, 0.02]},
    "sensor_bias": {"joint_pos_rel": [-0.005, 0.005]}
  }
}
```

Numeric sensor noise and bias are in physical sensor units before policy
observation scaling and clipping. Supported channels are `base_ang_vel`
(rad/s), `projected_gravity` (unitless), `joint_pos_rel` (rad), and
`joint_vel_rel` (rad/s). `sensor_std` adds per-sample Gaussian noise;
`sensor_bias` applies a fixed per-run, per-axis bias. The sampled values and RNG
seed are stored in the case scenario and manifest.

Supported randomized scalar ranges are `payload_kg`, `payload_com_x`,
`payload_com_y`, `payload_com_z`,
`friction_scale`, `actuator_scale`, `wheel_loss_scale`, `push_force_n` and `push_vel_mps`. Friction
scale changes terrain geom friction while leaving robot geom parameters alone.
Actuator scale changes torque capacity
while preserving motor no-load speed.

`payload_motion` applies a sinusoidal x/y/z offset to a rigid payload's body
frame at 50 Hz. That is a quasi-static COM proxy: it changes the base mass
distribution but does not add the inertia of a freely moving load. Use
`spring_mass` to add a real vertical slide joint on top of the base with the
declared mass, stiffness, damping, initial displacement and travel. Its changing
COM and spring reaction are included in the MuJoCo dynamics. The moving
object's COM coordinates and spring displacement are logged to
`analysis/mission.csv`.

For a dynamically coupled load that can move laterally and vertically, use
`dynamic_payload` with `mass_kg`, `stiffness_n_m`, `damping_n_s_m`, optional
three-axis `travel_m`, and `initial_displacement_m`. Scalar stiffness, damping
and travel values are applied to all axes; initial displacement is a 3-vector.
The payload is a rigid box connected to the base by three MuJoCo slide joints.
Its momentum and spring reactions affect the base dynamics. The suite constants
and mount point are test assumptions, not hardware data.

`impulses` is an ordered, non-overlapping list of external force windows. A
250 N force lasting 0.1 s is a 25 N·s impulse. `direction` is normalized;
`frame` may be `world` or `base`. Optional `point_base_m` applies the force at
an offset in the base frame and adds the resulting moment. Multiple events can
be placed close together to test recovery before the previous disturbance has
fully settled.

## Retrieve speed, tracking error, the single score and COT

The batch `summary.csv` has one row per trial. Its `achieved_vx_mean` and
`mean_vx_body_mps` columns are average forward speed in m/s; `vx_err_rms`,
`vy_rmse_mps` and `yaw_rmse_radps` report tracking error. `cot_abs` is
absolute mechanical cost of transport; `cot_signed` is the organizer-style
signed mechanical work ratio; `cot_positive` is positive work only. The
ordinary suite has no composite score. `command_envelope_status` reports
whether every requested command is inside the policy's `deploy.yaml` bounds.
`finish_100m_s` is populated only when the scenario actually crosses
its configured distance. `metrics.json` summarizes these measurements across
the batch, and `metrics.json.statistics.<metric>.mean` gives the batch mean.

Use this short Python command to print the per-trial values and batch means:

```bash
python - <<'PY'
import csv, json
from pathlib import Path

run = Path("results/backtester/full-tune")
fields = ("case_id", "status", "achieved_vx_mean", "mean_vx_body_mps",
          "vx_err_rms", "vy_rmse_mps", "yaw_rmse_radps",
          "cot_signed", "cot_abs", "finish_100m_s")
with (run / "summary.csv").open(newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        print(" | ".join(f"{name}={row.get(name, '')}" for name in fields))
metrics = json.loads((run / "metrics.json").read_text(encoding="utf-8"))
for name in ("mean_vx_body_mps", "vx_err_rms", "cot_signed", "cot_abs"):
    values = metrics.get("statistics", {}).get(name)
    print(f"{name} batch mean =", values.get("mean") if values else None)
PY
```

The one aggregate policy score is written by `scripts/scorecard_dhav1w.py` to
`analysis/scorecard/<run>__<checkpoint>/scorecard.json` as `total`. That JSON
also reports the 60-point dash and 25-point simulation components before
normalizing the backtestable 85 points to 0–100. Ten-kilogram payload trials
are retained in `runs.csv` as diagnostics and excluded from the score.

For one trial, open
`cases/<case-id>/analysis/mission_metrics.json`. It contains the measured
duration, average body velocities, three-axis velocity/yaw RMSE, absolute and
signed mechanical energy, COT variants, success/safety flags, and command/push
recovery intervals. The lower-level simulation metrics are in
`analysis/metrics.json`; per-policy-action judgments are in
`analysis/action_judgements.csv`. The action score is a diagnostic over the
following policy interval, not a causal reward assigned to that action or an
input to the aggregate policy score.

## Output and resume

By default, output goes under `results/backtester/<UTC run id>/`:

```text
manifest.json                 run identity, hashes, versions, seeds and status
scenario_suite.json           source suite used for the batch
summary.md                    compact mode-aware report
summary.csv                   one row per rollout case
metrics.json                  aggregate rates and distribution summaries
events.jsonl                  case lifecycle and fall events
cases/<case-id>/
  scenario.json               resolved parameters and random draws
  case_summary.json           outcome and analysis metrics
  command.json                exact child-process invocation
  events.jsonl                events for this rollout
  sensor_noise.json           realized sensor model, if enabled
  logs/console.log            sim-to-sim stdout/stderr
  streams/policy.csv          policy-step inputs, observations, actions/targets
  analysis/                   physics CSV, measurements and plots
    action_judgements.csv     per-action scores and raw/clipped action vectors
    mission.csv               50 Hz body twist, commands, COM path and spring motion
    mission_metrics.json      measurements plus mission and safety outcomes
  media/rollout.mp4           only when --video is supplied
```

Completed cases are preserved as the batch runs. Resume a matching incomplete
batch with the same arguments and output directory:

```text
python -m backtester --policy iterations/xterra_baseline_package/final.pt --model xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml --suite backtester/examples/quick_suite.json --mode robustness --trials 20 --seed 42 --out results/backtester/quick-robustness --resume
```

Use `--plots` for per-case charts/PDF, `--viewer` for the interactive viewer,
`--video` for MP4s, and `--analyze-decim` to reduce physics-rate CSV volume.
Policy replay remains at every policy tick. `--recompute-rewards` requires the
full training environment, including `mjlab`; it is not part of the minimal
backtester requirements.

## Current limits

The runner targets DHAV-1W checkpoints accepted by the repository's sim-to-sim
driver. Build the release archive with `python -m backtester.package_release`.
It records policy-rate and physics-rate analytics, but does not provide a
synchronized scrubbable replay UI or event-centred contact windows. The spring
mass and dynamic xyz payload are simplified slide-joint models, not calibrated
load hardware. The legacy `payload_motion` field is a quasi-static proxy.
Observation noise models fixed
per-case bias and independent Gaussian sensor noise. Motor noise is a separate
correlated torque disturbance. Latency, quantization, dropout and correlated
sensor faults are not modeled. The wheel motor fallback remains a placeholder
in `scripts/_actuator.py`; calibrate it before treating results as hardware
evidence. See [`docs/BACKTESTER_SPEC.md`](../docs/BACKTESTER_SPEC.md) for
measurement assumptions and scope.
