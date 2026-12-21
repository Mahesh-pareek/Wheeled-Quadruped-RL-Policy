# XTerra DHAV-1W backtester: current scope

**Updated:** 2026-12-06
**Purpose:** Evaluate and compare deployed DHAV-1W wheeled-quadruped policies in repeatable MuJoCo scenarios. This is a local simulation benchmark, not the organizer's scoring implementation or a hardware qualification.

## Model evaluation

Run a policy with `python -m backtester --policy POLICY --suite SUITE --mode MODE --seed 42 --out OUTPUT`.

| Mode | Behavior |
|---|---|
| `nominal` | Runs each case once using its explicit parameter values. Use for paired regression checks. |
| `robustness` | Samples each case's declared randomization ranges uniformly. Defaults to 10 trials per case. |
| `stress` | Alternates declared range endpoints. Defaults to 8 trials per case; it does not cover all parameter combinations. |

The runner supports these evaluation profiles:

| Profile | Use |
|---|---|
| `quick` | Short reference cases for rapid policy checks. |
| `full` | Coverage of speed, control, slopes, concave potholes, wet-marble friction, a 10 cm stair at speed, a dynamically coupled 3-axis payload, consecutive pushes and a spring-mounted mass. |
| `dash` | Twelve actual 100 m attempts across 2, 3.5, 4.5 and 5 m/s commands and 0, 5 and 10 kg payloads; unfinished runs end at 100 simulated seconds or a safety stop. |
| `long` | Twenty-one mixed cases: sustained speed, two 100 m attempts, payload/friction variation, turns, lateral commands, braking, slopes, rough ground, steps and standing pushes. Reports raw metrics and mission outcomes. |
| `visual` | Two short loaded cases: low-grip speed/turn/braking and an uphill standing push. Use with `--video` for visual review. |
| `stress` | Extension cases include a 2 m drop, steep slope, moving and off-center pushes, consecutive lateral pushes at speed, a spring-mounted mass and a 10 kg payload. These are not representative weighted challenge cases. |

Use the same suite, mode, trial count and seed for every policy in a comparison. `python -m backtester.compare BASELINE CANDIDATE --out comparison.md` checks scenario, seed, asset and source hashes and case coverage before reporting paired deltas. A single nominal run is not a statistical reliability estimate.

The repository has one aggregate policy score: [`multi_net_policy_training/scripts/scorecard_dhav1w.py`](../../multi_net_policy_training/scripts/scorecard_dhav1w.py) (see [XTERRA_SCORECARD.md](XTERRA_SCORECARD.md)). It is a challenge-aligned technical proxy using the problem statement's backtestable 60% dash and 25% hidden-simulation categories, signed COT in the dash component and a pass/fail safety gate. Its 85 backtestable points are normalized to 0–100; novelty and report quality are not simulator-scored. Speed/COT split, normalization and scenario choices are documented assumptions, so this is not an official score. Ordinary scenario suites report raw measurements, binary mission/safety outcomes and terrain gates, with no per-case or suite composite.

For the scored comparison, leave video off and run the separate `visual` suite with `--video`. This keeps scored runs on the same execution setting while providing review clips. Run `python -m backtester` from `testers/backtester/` so model and terrain paths resolve. Setup and commands are in [testers/backtester/backtester/README.md](../../testers/backtester/backtester/README.md); metric definitions are in [VELOCITY_METRICS.md](VELOCITY_METRICS.md).

## Test-case generation

Generate reusable tune or holdout suites with `python -m backtester.competition_suite --profile PROFILE --split tune|holdout`. The split variants use different scenario identifiers, parameters and rough-terrain seeds. `python -m backtester.generate_suite` creates an 11-case terrain/physics suite at `backtester/examples/terrain_physics_suite.json`, including concave potholes, moving payload xyz, consecutive impulses and a spring-mass load. `python -m backtester.terrain_suite --tier regression --split tune|holdout` includes the pothole scene in its geometric terrain coverage. These generators compose evaluation cases from supported templates and assets; completed runs save policy and physics telemetry for review.

## Current limitations

- **Simulation validity:** Robot, motor, contact and timing parameters are not calibrated against hardware measurements. Friction and sensor randomization ranges are engineering assumptions, not measured distributions; the guidelines say surface friction cannot be assumed.
- **Payload and energy:** `payload_motion` is retained as a quasi-static xyz centre-of-mass proxy. `spring_mass` and `dynamic_payload` use MuJoCo slide joints with springs and damping, but their attachment and constants are engineering assumptions, not calibrated payload hardware. Energy reporting includes signed, positive and absolute joint-side mechanical work/COT; electrical energy, motor temperature, external-force work and battery losses are unavailable.
- **Safety labels:** Absolute pitch or roll over 70 degrees, invalid state and modeled robot self-contact fail safety. With safety termination enabled, any such failure ends that simulated case immediately; the result and last telemetry sample remain available. This is a backtest evaluation rule and does not add a safety-stop behavior to the policy. The collision check sees only contacts enabled in the MJCF and may flag benign modeled contacts.
- **Robustness coverage:** Randomization only samples ranges written in a suite. Stress mode is not exhaustive. Concave potholes use a deterministic tiled surface profile; other terrain geometries are limited to the defined assets and cases. Repeated trials do not establish hardware reliability without calibrated distributions and robot trials.
- **Visualization and policy support:** `--video` writes MP4s, but the tool has no synchronized, scrubbable telemetry replay UI. Policy files must match the supported MLP/TorchScript loader and their deployment descriptor.
- **Noise model:** The default 1% correlated torque disturbance is an explicit seeded engineering model applied before actuator clipping. It is not derived from motor measurements. Observation sensor noise and bias are separate options.
- **Contact and timing:** Terrain contact properties now take priority over the wheel defaults in generated and loaded legacy scenes, so surface profiles actually affect wheel contacts. The backtester defaults to the organisers' physics (`--physics organisers`: 0.5 ms, RK4, `impratio=100`) and a 20 ms policy period; wheel-ground `condim=6` remains an evaluation proxy. The organizer's hidden solver and contact model are unknown.
- **Command envelope:** `summary.csv` marks commands outside the policy's `deploy.yaml` velocity bounds. High-speed frontier cases intentionally keep such commands for exploratory stress measurement; treat those rows as out-of-training-envelope diagnostics, not predictions of the organizer's full-stick mapping.
- **Score visibility:** `summary.md` reports measurements and mission/safety outcomes. `scorecard.json` has the one aggregate policy score. Each case's `analysis/action_judgements.csv` records action vectors and next-tick diagnostic components; these action judgments do not contribute to the aggregate score or assign causal credit.
- **Score meaning:** The scorecard is a simulation proxy, not an official challenge result or evidence of hardware performance.
