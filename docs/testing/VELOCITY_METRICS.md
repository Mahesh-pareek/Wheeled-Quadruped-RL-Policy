# Metrics and evaluation contract

The clarifications prioritise standing-start 100 m time, speed and mechanical cost of transport, followed by stability and controllability. The organizer's E5 formula uses signed joint mechanical power divided by weight and distance. Official metric details beyond the published category weights are not available. The backtester reports signed, positive and absolute work/COT separately. One aggregate technical proxy is provided by the scorecard; ordinary scenario suites report measurements and pass/fail outcomes only.

## Primary measurements

| Measurement | Meaning | Interpretation |
|---|---|---|
| Actual finish time | Interpolated crossing of the configured course distance, projected along the initial heading | A 100 m time exists only after a real simulated finish; incomplete runs have null time |
| Sustained forward speed | Best full two-second average body-forward velocity before failure | Indicates the learned speed frontier; peak speed alone is not a dash result |
| Useful progress / completion | Command-aligned progress and actual dash completion fraction | Standing still, going backward or failing early cannot count as success |
| Tracking | Full-rollout forward/lateral velocity and yaw-rate RMS error | Includes startup/braking; prevents rewarding command overshoot |
| Heading/lateral control | Lateral excursion from the initial course axis, with all three command errors available | For turns the course-axis excursion is descriptive, not a lane violation |
| Responses | Command time, first sustained settling time and stopping distance; separate post-push recovery event | Settling requires 0.3 s continuously within 0.1 + 10% linear / 0.15 + 10% yaw tolerance |
| Command phases | Per-command duration, average body twist, tracking RMS, aligned distance, peak aligned speed, overspeed, time to 80% command, mechanical work and phase COT | Helps separate acceleration, cruise, turning and braking behavior instead of hiding all phases in one rollout mean |
| Runtime budget | Actor p95/max inference latency, deadline miss fraction, policy/physics periods and rollout simulation-to-wall-time factor | Host diagnostics; they do not substitute for target onboard CPU timing |
| Safety | Absolute roll or pitch over 70 degrees; modeled robot self-contact; invalid states/outputs; execution failures | Each scenario has its own outcome; one failure does not invalidate all scenarios |
| Diagnostics | Joint-limit penetration, time above 40 rad/s wheel speed, maximum angular rate/acceleration, action jumps, inference timing | Inspect unsafe/erratic behavior and actuator bottlenecks rather than reducing everything to reward |

Acceleration is the derivative of world-frame root translation velocity. Roll and pitch are computed from the fresh root quaternion, avoiding MuJoCo's post-integration cached-pose lag; combined body tilt remains a diagnostic. Safety/contact and mechanical work are sampled at physics resolution; compact named mission telemetry is streamed at up to 50 Hz. Safety termination stops that simulated scenario on the first quantitative failure and does not add a stop behavior to the submitted policy.

Self-collision means contacts available to MuJoCo's collision model, after its configured collision masks/exclusions. It cannot certify collisions absent from the model. Subjective "erratic motion" has no announced numeric threshold; angular rates, action changes and acceleration support human review rather than pretending to reproduce that judgment.

An early failure without a complete two-second window has no verified sustained-speed achievement and conservatively reports zero for that diagnostic; its measured duration and failure remain explicit. It must not be interpreted as a measured two-second standstill.

## Mechanical work and COT

Joint-side torque is paired with the matching joint velocity after each physics step:

`E_abs = integral sum_j abs(tau_j * dq_j) dt`

`E_positive = integral sum_j max(tau_j * dq_j, 0) dt`

`E_signed = integral sum_j tau_j * dq_j dt`

The report supplies all three conventions. `cot_signed = E_signed / (m * 9.81 * useful_progress)` is the organizer-style candidate, matching E5's signed-power formula. `cot_abs = E_abs / (m * 9.81 * useful_progress)` and positive COT remain useful diagnostics. The scorecard uses signed COT over the 100 m crossing and clamps negative values to zero before mapping them to quality, so regenerative or back-driven work cannot earn extra credit. `cot_abs_path` uses actual path length; `finish_cot_abs` and `finish_cot_signed` use energy interpolated at the finish crossing. `energy_per_progress_Jpm` covers the unnormalized J/m convention.

Mass includes the explicit payload. Progress COT is null for standing, negligible progress or safety failures. Work accumulation stops at the first safety failure, so thrashing afterward cannot masquerade as transport efficiency. These are mechanical quantities, not calibrated battery consumption.

`payload_motion` is a **quasi-static COM proxy** retained for compatibility: a fixed attached mass is repositioned in x/y/z at 50 Hz, without conserving its relative momentum. `spring_mass` adds one dynamically coupled vertical slide. `dynamic_payload` adds three dynamically coupled x/y/z slide joints with spring, damping, travel limits and an explicitly configured initial displacement; the object's momentum and reaction forces enter MuJoCo dynamics. Neither moving-load configuration has calibrated attachment or stiffness data. External-force work is excluded from joint COT.

Terrain friction/contact settings now override the robot wheel defaults through MuJoCo geom priority, including on legacy baseline-package scenes loaded by the driver. World-contact `condim` is raised to at least the wheel's `condim=6` to retain rolling/torsional terms. These values make named surface profiles effective, but they are evaluation proxies rather than measured tyre, grass or marble physics. Wet-marble first-axis friction is set to 0.25 as an uncalibrated low-grip sensitivity point; its scale is varied in robustness suites.

## Mission outcomes and the single aggregate score

For moving cases, `mission_success` requires instrumented safety, at least 65%
of requested progress by default, and per-axis RMS errors within
`[0.20, 0.15, 0.20] + 0.35 * RMS(command)`. A configured distance case must
finish. A yaw-only case must track yaw; standing without turning is not a
success. A stationary push case must settle after the push. These local
thresholds classify scenarios; they are not a second numeric score.

Run `python scripts/scorecard_dhav1w.py --policy POLICY.pt` (from `multi_net_policy_training/`) for the only
aggregate policy score. It uses the problem statement's backtestable 60% real
test and 25% hidden-simulation categories. Within the 60% dash proxy, speed and
signed COT receive an equal split because the official split is unpublished.
The 25% simulation proxy averages push survival, yaw tracking, velocity
tracking and harsh-dash survival. The technical points (maximum 85) are
normalized to 0–100 because novelty (5%) and report quality (10%) cannot be
graded by this simulator. A safety gate sets the total to zero on failure; it
does not add points. The exact formulas and assumptions are in
[XTERRA_SCORECARD.md](XTERRA_SCORECARD.md). Full and `--quick` totals are
separate comparison sets.

Each normal backtest still reports scenario success and safety rates, terrain
coverage gates, raw measurements and uncertainty summaries. These are
descriptive performance measures, not alternative aggregate scores. Confidence
intervals are Wilson intervals over scenario trials; one deterministic run
per case is not a calibrated generalization estimate.

## Per-action outcome judgement (diagnostic only)

The sim2sim analytics also write `analysis/action_judgements.csv`. Each policy
action is paired with the state observed at the next policy tick. Its 0–100
diagnostic is:

`safety_gate * (0.50 * tracking + 0.25 * stability + 0.10 * smoothness + 0.15 * actuator_headroom)`

- Tracking is `100 * exp(-norm((next body twist - command) / max(abs(command), [0.5, 0.5, 0.5])))`.
- Stability combines the worst absolute roll/pitch with body angular speed: `100 * sqrt(max(0, 1 - max(abs(roll), abs(pitch))/70) * exp(-angular_speed/6 rad/s))`.
- Smoothness is `100 * exp(-RMS(clipped action delta)/0.5 action units)`; the first action is compared with zero.
- Actuator headroom is `100 * (1 - mean(clipped(abs(requested torque - applied torque) / torque-speed capacity)))` over that policy interval.
- The safety gate is zero if the observed transition includes absolute pitch or roll over 70° or modeled robot self-contact; otherwise it is one.

Scores of 80 or higher are labeled GOOD, 60–79.99 WATCH, and below 60 POOR.
The final action has no following policy tick and is labeled UNOBSERVED. If a
component cannot be calculated, the remaining component weights are
renormalized and the row records its weight coverage. This score is a diagnostic
association over one policy interval; delayed dynamics mean it does not assign
causal responsibility to an individual action. It does not contribute to the
aggregate policy score or change the policy, training reward or mission result.

## Scenario suites

- **Quick:** 9 cases covering a 0.3 m/s forward reference and the 0.5 m/s baseline deploy limit, 10 kg low-grip asymmetric load, both turn directions, start/brake, a real 250 N/0.1 s stationary push, rough ground and 10 cm steps.
- **Full:** cases adding higher forward commands, both slopes, a wet-marble proxy, lateral/yaw/reverse commands, a friction transition, concave potholes, a dynamically coupled 3-axis payload, a 10 cm step at speed, consecutive lateral impulses and a spring-mass load.
- **Long:** 21 cases with sustained commands, two actual 100 m dash attempts (0 and 10 kg), 5 kg and 10 kg asymmetric payloads, a low-grip transition, turns/lateral motion, accelerate-turn-brake, rough ground, steps, slopes and loaded/unloaded standing pushes. It reports the same raw metrics and mission outcomes as other suites.
- **Visual:** two robust review cases: a 10 kg asymmetric low-grip speed/turn/brake sequence and a 10-degree uphill loaded standing push. These are intended for paired MP4 inspection, not score tuning.
- **Dash:** 12 actual 100 m attempts at 2/3.5/4.5/5 m/s and 0/5/10 kg; an attempt times out after 100 simulated seconds if unfinished. The 3.44 m/s rolling number does not cap commands.
- **Stress:** extension cases include a 2 m drop, steep slope, moving and off-center pushes, consecutive lateral impulses at speed, a spring-mass load and a 10 kg payload. The doubt-session clarification says the hardware push is stationary; moving, repeated and off-center pushes are additional stress. The end-term guidelines require at least 10 kg, so the 10 kg payload is a required load, not an extra.
- **Smoke:** three three-second cases for exercising the framework, not certifying performance.

Tune and holdout variants use distinct identifiers, parameters and rough-geometry seeds. Randomized trials draw independent explicit parameters from the declared ranges. Friction/noise ranges are engineering assumptions, not measured grass/marble data. Rough cases are short enough to stay within their bounded rough patch. No long rough-terrain dash is claimed after the robot leaves that patch.

Bounded terrain cases also declare physical coverage bounds. Leaving the rough patch or driving around the finite staircase ends that mission with a failed coverage outcome, while preserving its separate physical-safety result. This prevents flat ground beyond an obstacle field from inflating a terrain result.

The default backtester physics is the organisers' (`--physics organisers`: 0.5 ms, RK4, `impratio=100`, as their `scripts/sim2sim_mujoco_dhav1w.py` runs `dhav1w.xml`) with a 20 ms policy period. `--physics team` is the earlier default (5 ms, RK4, `impratio=10`) and `--physics training` the mjlab one (5 ms, implicitfast); `--sim-timestep` and `--impratio` override a preset for solver-sensitivity checks.

The runner compares each requested command and timeline with `twist_command` in the policy's `deploy.yaml`. `summary.csv` reports `command_envelope_status`. High-speed frontier scenarios can intentionally exceed those bounds; such results are marked as exploratory out-of-envelope diagnostics.

## Reproducibility and failure handling

Seeds derive from base seed, scenario ID and trial, so reordering scenarios does not change their draws. Manifests include source and robot-asset hashes, package versions and execution settings. Resume refuses changed inputs and archives earlier failed attempts before retrying. Paired comparison verifies complete identical scenario/seed coverage and realized parameters before calculating deltas.

Each child has a configurable wall timeout and prints a heartbeat every 15 s. NaN actions fail the run instead of silently becoming zero actions. Video uses a streaming encoder rather than retaining the whole clip in RAM; a renderer preflight fails before launching a batch if no graphics connection exists. Completed scenario records are preserved when a batch is interrupted and can be resumed with matching arguments.
