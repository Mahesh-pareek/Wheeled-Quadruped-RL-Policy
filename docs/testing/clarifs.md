# Backtester clarifications and working assumptions

**Updated:** 2026-12-06

This note separates organizer statements from simulator choices. The sources
are the end-term guidelines (`xTerra Robotics.pdf`) and, before them, the
2 November 2026 doubt-session document; where the two differ, the guidelines
win and the older statement is marked superseded. The simulator does not claim
to reproduce the organizer's undisclosed final MuJoCo model.

## Confirmed by the organizer

- The task is a standing-start 100 m dash. The final evaluation is on open
  ground (like a football field). Surface friction cannot be assumed; it is
  part of the sim-to-real gap. (Superseded: the doubt session said dry runs use
  grass and rain may move the run indoors to a marble-like floor.)
- The policy runs at 50 Hz over a 200 Hz inner loop. Commands are forward
  velocity, lateral velocity and yaw rate; full stick maps to the template's
  velocity maximum.
- A safety failure includes pitch or roll past 70 degrees, any self-collision,
  or visibly erratic motion. The policy must not add a safety stop. The final
  evaluation is scored per scenario.
- The lateral push is 250 N for 0.1 s. The doubt session added that hardware
  pushes are softer hand pushes, applied while standing.
- The robot must carry a payload of at least 10 kg, mounted on top; the robot's
  COM can vary by at least ±7 cm in x and y and +14 cm in z. (Superseded: the
  doubt session said a 10 kg payload earns no extra evaluation points.)
- The 70 degree pitch or roll hardware safety ends the run, and a fall in
  normal operation gets no re-run.
- The organizer's COT description uses signed joint mechanical power divided
  by weight and distance. Electrical or battery losses need not be modeled.

## Implemented working assumptions

| Topic | Backtester choice | Why it is reasonable | How to read the result |
|---|---|---|---|
| Contact material selection | Generated scenes set terrain priority 2 against wheel priority 1; the driver also raises colliding legacy world geoms above wheel priority when loading them. | The previous priority order caused wheel friction to override named surface friction, including in baseline-package scenes. | Surface-dependent results now include friction differences; they remain uncalibrated material proxies. |
| Contact dimension | Generated terrain contacts use `condim=6`. | The wheel geom is modeled with rolling and torsional friction terms; preserving them is a plausible wheel contact model. | This differs from the training config's `condim=3`; hidden-simulator contact dimensions are unknown. |
| Solver rate | Backtester default is the organisers' physics (`--physics organisers`: 0.5 ms, RK4, `impratio=100`) and 20 ms policy updates. | It is what the organisers' `scripts/sim2sim_mujoco_dhav1w.py` runs from `dhav1w.xml`. | `--physics team` (5 ms, RK4, `impratio=10`) reproduces earlier numbers; `--physics training` is mjlab's 5 ms implicitfast. Compare runs only within one preset. |
| Low grip (`wet_marble` cases) | First friction coefficient is 0.25, with suite-level friction scaling. | Friction cannot be assumed, so suites cover a range from low grip up; the case names come from the earlier indoor-venue note and are kept so results stay comparable. | This is a sensitivity point, not a measured coefficient of any venue surface. |
| Payload COM | Sample payload x/y in ±0.07 m and z from 0.10 to 0.24 m, expressed relative to the robot base frame; the scorecard puts the payload's own COM at ±7 cm x/y and +14 cm z. | It reads the stated ±7 cm and +14 cm as payload placement offsets. | The guidelines describe the robot's COM moving by at least that much. With the 22.9 kg robot, a 10 kg payload placed ±7 cm off centre moves the combined COM only about 2.1 cm in x/y (about 4.3 cm in z for +14 cm), so these cases are milder than the guideline wording. |
| Payload mass | Scored payload cases carry 10 kg (scorecard version 4); unloaded cases stay. | The guidelines require at least 10 kg. | The back-tester's generated suites (`quick`, `full`, `dash`, `long`, `visual`, `stress`) carry 10 kg in their loaded cases, with 0 kg cases kept as a baseline (`dash` and `long` also keep a 5 kg step); their randomised payload range is 0–10 kg. They report measurements, not a score. |
| Moving payload | The `dynamic_payload` stress model uses a rigid mass on three orthogonal spring/damper slide joints with configured travel and initial displacement. | Unlike periodic body repositioning, it conserves dynamic state and reacts through MuJoCo constraints. | Mount location, spring constants and travel are engineering assumptions; this is a test mechanism, not a measured crate or loose payload. `payload_motion` remains as a labeled compatibility proxy. |
| Push application point | The standard 250 N case applies force through the base origin (zero added moment). An optional stress case applies it 0.12 m above that origin. | The standard case avoids inventing an undocumented height; the extra case explores the moment from a plausible off-center contact. | The official push location and body/payload configuration are unspecified. The elevated application point is a stress assumption only. |
| Safety gate | Absolute pitch or roll greater than 70 degrees, any modeled robot self-contact, and invalid state fail a scenario. Safety-enabled simulations stop that case at the first failure. The aggregate score's pass/fail gate requires the nominal 100 m dash and scored push cases to pass; safety adds no points. | This maps the announced failure conditions to measurable simulator signals and prevents post-failure behavior from improving the score. | Stopping the evaluator is not a safety-stop action in the policy. Subjective erratic motion remains a human review judgment. |
| Aggregate score | One technical proxy uses 60 dash points and 25 simulation points, then normalizes the 85 backtestable points to 0–100. Within dash points, speed and signed COT are split 50/50. | The 60/25 categories follow the published challenge split; the internal dash split is explicit because the official split is unpublished. | Novelty and report portions are not simulator-scored. This is not the organizer's final score. The complete formula is in `docs/XTERRA_SCORECARD.md`. |
| COT reporting | `cot_signed` follows the organizer-style signed work formula and contributes to the one aggregate score. Absolute and positive work remain diagnostics. | This reports the requested convention; negative COT is clamped to zero for scoring so it cannot earn extra credit. | The exact official normalization, mass reference and accounting window still need organizer confirmation; no electrical losses are modeled. |
| Command envelope | The runner marks each rollout `within_deploy_range`, `outside_deploy_range` or `unknown` from the policy's `deploy.yaml`. | Suite commands above the trained/exported envelope are useful frontier probes but should be identifiable. | Existing 2–5 m/s frontier commands can be out of range for current descriptors and must not be presented as expected full-stick behavior. |

## Questions that remain open

1. The guidelines say the robot's COM moves by at least ±7 cm x/y and +14 cm z.
   From what origin and in which frame, and does a 10 kg payload alone produce
   that shift or do the tests also move the payload further out?
2. What friction range does the hidden simulator use for open ground, and does
   it use wheel-ground `condim=3` or `condim=6`?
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
