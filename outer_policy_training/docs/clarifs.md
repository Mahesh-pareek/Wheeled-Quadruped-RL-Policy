# Backtester clarifications and working assumptions

**Updated:** 2026-11-04

This note separates organizer statements from simulator choices. The source
clarification is the 2 November 2026 doubt-session document. The simulator does
not claim to reproduce the organizer's undisclosed final MuJoCo model.

## Confirmed by the organizer

- The task is a standing-start 100 m dash. Dry runs use grass; rain may move
  the run indoors to a marble-like floor. Surface friction is not measured.
- The policy runs at 50 Hz over a 200 Hz inner loop. Commands are forward
  velocity, lateral velocity and yaw rate; full stick maps to the template's
  velocity maximum.
- A safety failure includes pitch or roll past 70 degrees, any self-collision,
  or visibly erratic motion. The policy must not add a safety stop. The final
  evaluation is scored per scenario.
- The simulation stability check applies 250 N for 0.1 s. Hardware pushes are
  softer hand pushes and happen while standing. A 10 kg payload earns no extra
  evaluation points.
- The organizer's COT description uses signed joint mechanical power divided
  by weight and distance. Electrical or battery losses need not be modeled.

## Implemented working assumptions

| Topic | Backtester choice | Why it is reasonable | How to read the result |
|---|---|---|---|
| Contact material selection | Generated scenes set terrain priority 2 against wheel priority 1; the driver also raises colliding legacy world geoms above wheel priority when loading them. | The previous priority order caused wheel friction to override named surface friction, including in baseline-package scenes. | Surface-dependent results now include friction differences; they remain uncalibrated material proxies. |
| Contact dimension | Generated terrain contacts use `condim=6`. | The wheel geom is modeled with rolling and torsional friction terms; preserving them is a plausible wheel contact model. | This differs from the training config's `condim=3`; hidden-simulator contact dimensions are unknown. |
| Solver rate | Backtester default is 5 ms physics, `impratio=10`, and 20 ms policy updates. | This matches the clarified 200 Hz inner loop / 50 Hz policy and the training solver ratio. | The 0.5 ms scene rate remains available with `--sim-timestep 0.0005`; comparisons using overrides are separate solver-fidelity checks. |
| Wet marble | First friction coefficient is 0.25, with suite-level friction scaling. | It provides an explicit low-grip point for the rainy indoor venue. | This is a sensitivity proxy, not a measured marble coefficient. |
| Payload COM | Sample payload x/y in ±0.07 m and z from 0.10 to 0.24 m, expressed relative to the robot base frame. | These ranges interpret the stated ±7 cm horizontal and +14 cm vertical values as payload placement offsets from a nominal 0.10 m mount. | The organizer did not specify whether these are payload COM or combined robot-plus-payload COM shifts. The two quantities are not interchangeable. |
| Payload mass | Standard scored payloads are 0–5 kg. Ten-kilogram cases are diagnostics only. | It covers the common organizer examples and separately records the heavier presentation-only case. | No evaluation points are attributed to 10 kg. |
| Moving payload | The `dynamic_payload` stress model uses a rigid mass on three orthogonal spring/damper slide joints with configured travel and initial displacement. | Unlike periodic body repositioning, it conserves dynamic state and reacts through MuJoCo constraints. | Mount location, spring constants and travel are engineering assumptions; this is a test mechanism, not a measured crate or loose payload. `payload_motion` remains as a labeled compatibility proxy. |
| Push application point | The standard 250 N case applies force through the base origin (zero added moment). An optional stress case applies it 0.12 m above that origin. | The standard case avoids inventing an undocumented height; the extra case explores the moment from a plausible off-center contact. | The official push location and body/payload configuration are unspecified. The elevated application point is a stress assumption only. |
| Safety gate | Absolute pitch or roll greater than 70 degrees, any modeled robot self-contact, and invalid state fail a scenario. Safety-enabled simulations stop that case at the first failure. The aggregate score's pass/fail gate requires the nominal 100 m dash and scored push cases to pass; safety adds no points. | This maps the announced failure conditions to measurable simulator signals and prevents post-failure behavior from improving the score. | Stopping the evaluator is not a safety-stop action in the policy. Subjective erratic motion remains a human review judgment. |
| Aggregate score | One technical proxy uses 60 dash points and 25 simulation points, then normalizes the 85 backtestable points to 0–100. Within dash points, speed and signed COT are split 50/50. | The 60/25 categories follow the published challenge split; the internal dash split is explicit because the official split is unpublished. | Novelty and report portions are not simulator-scored. This is not the organizer's final score. The complete formula is in `docs/XTERRA_SCORECARD.md`. |
| COT reporting | `cot_signed` follows the organizer-style signed work formula and contributes to the one aggregate score. Absolute and positive work remain diagnostics. | This reports the requested convention; negative COT is clamped to zero for scoring so it cannot earn extra credit. | The exact official normalization, mass reference and accounting window still need organizer confirmation; no electrical losses are modeled. |
| Command envelope | The runner marks each rollout `within_deploy_range`, `outside_deploy_range` or `unknown` from the policy's `deploy.yaml`. | Suite commands above the trained/exported envelope are useful frontier probes but should be identifiable. | Existing 2–5 m/s frontier commands can be out of range for current descriptors and must not be presented as expected full-stick behavior. |

## Questions that remain open

1. Do the ±7 cm x/y and +14 cm z values describe the payload's COM offset or
   the combined robot-plus-payload COM shift, and what origin/frame defines
   those offsets?
2. What is the wet or dry grass and marble friction distribution, and does the
   hidden simulator use wheel-ground `condim=3` or `condim=6`?
3. What solver timestep, friction cone, contact priority and wheel rolling
   resistance does the final hidden simulator use?
4. At what point and height is the 250 N simulation push applied? Can it occur
   while the robot moves, or only in a separate standing stability case?
5. What are the payload mount geometry and motion range for asymmetric or
   moving loads?
6. What numerical thresholds, if any, are used for subjective erratic motion?
7. Which exact command limit will the final deployment template export, and
   are requests beyond the trained range clipped by the organizer's converter?
8. Is the reported signed COT divided by nominal robot weight or total loaded
   weight, and does its energy window end at the 100 m crossing?

The current code records explicit assumptions. The general terrain suites are
measurement and diagnostics suites; only the documented scorecard emits an
aggregate policy score. Once any of these details are answered, update the
corresponding scorecard or suite values and this note together.
