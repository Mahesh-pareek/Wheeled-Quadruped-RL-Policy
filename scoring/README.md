# DriveLab Score: a scoring platform for DHAV-1W policies

Rates any `final.pt` (360 in / 16 out, `deploy.yaml` next to it) on speed, stability, motor load, joint limits,
self-collisions and energy, in the organisers' evaluator physics (DriveLab's copy of their loop, 0.5 ms substeps).
Everything lands in a web app: leaderboard, policy x scenario matrix, per-run 3D replay with synced telemetry,
actuator graphs, joint and safety tabs, side-by-side comparison, and a form to launch new evaluations.

## Run

```bash
# from this repo's root, with the team's Python env (mujoco, torch)
DL=<path to DriveLab release>            # the folder that holds drivelab/ and scripts/ (e.g. PR #19's tree)
python -m scoring.server --drivelab $DL/drivelab --repo $DL          # -> http://127.0.0.1:8780
# evaluate from the web app (Evaluate tab), or on the command line:
python -m scoring.evaluate --policy submission/final.pt --label my-policy --suite standard \
       --motor both --drivelab $DL/drivelab --repo $DL
```

Suites (`scoring/scenarios.py`): `smoke` (1 run), `quick` (6), `standard` (11), `full` (standard + 6 DriveLab
worlds). One scenario takes about 25-60 s on a laptop. Finished scenarios are skipped, so re-running resumes.
`--motor measured` swaps the evaluator's linear DC model for the host's measured o40 leg-motor curve (braking side:
+-40 / 80 N m clamp, assumed); `both` runs each scenario under both.

## Scenarios

| kind | scenarios | what it shows |
|---|---|---|
| dash | flat ideal / realistic / 10 ms delay / 1 s IMU lag / 250 N side push at 50 m / 5 kg payload / grass field / cobblestone, gravel, mud, black ice, snow, surface gauntlet | 100 m from a 1 s standing settle at the declared top speed |
| brake | full speed, stop command at 60 m | stop time and distance, pitch while braking (leg fling, nose dive) |
| turn | 5 m/s with 1 rad/s yaw; slalom +-1 rad/s every 1.5 s | yaw tracking, roll, wheels lifting in turns |
| stand | zero command, realistic sensing | drift and joint jitter at standstill |

## What is measured (every 0.5 ms substep unless noted)

- **Mission:** time to 100 m, top and average speed, sideways drift per 100 m, heading change, max tilt/roll/pitch,
  launch pitch (first 3 s), falls (tilt >= 70 deg).
- **Motor load, per joint:** peak, mean, RMS torque; 1 s and 10 s RMS peaks (heat proxy); time at the torque
  limit; torque sign flips per second (chatter); peak torque rate; motoring vs braking time; energy.
- **Motor speed, per joint:** peak and RMS speed; peak vs the measured corner speed (end of the 38.71 N m plateau:
  9.9 rad/s hip/thigh, 4.95 knee) and zero-torque speed (24.3 / 12.15); time above each; wheel vs 40 rad/s rated.
- **Actuator graph:** torque-speed operating points of every joint (heat map, all four legs pooled) over the measured
  o40 motoring curve, the assumed braking clamp and the evaluator's DC-motor window. "Above measured curve" = time a
  leg delivers more motoring torque than the real motor can at that speed; "worst/measured" = the peak excess.
- **Joint angles:** range, margin to the MJCF hard stop, hard-stop hits and impact speed, time outside the training
  soft limit, hip abduction.
- **Safety:** self-contacts (pairs, depth, force, events), min self clearance (every 10th step), time on <= 1 loaded
  wheel (> 20 N, per-step averaged load; PR #31's risk R1/R3), airborne time.
- **Power:** peak motoring and braking power, energy per 100 m.

## Scoring (`scoring/weights.json`, editable; "Re-score all" in the Metrics guide)

- **Gates** (a failed gate halves the run's score): no fall, no self-collision, no hard-stop impact above 1 rad/s,
  <= 2% of the time above the measured motor curve, <= 10 m drift per 100 m, 100 m within 40 s.
- **Categories** (0-100, linear from a "bad" to a "good" value per measure): speed (x3), stability (x2.5), motors
  (x2.5), safety (x1.5), control (x1), energy (x0.5). Policy score = mean of its runs.

## Files per run

`scoring/results/<label>__<sha8>/<motor>/<scenario>/`: `meta.json` (policy, scenario, limits), `metrics.json`
(DriveLab summary + monitor + scenario measures), `score.json`, `timeseries.json` (50 Hz: base state, commands,
q / dq / tau / targets / actions / wheel loads), `actuator.json` (histograms + points), `replay.bin` (pose of every
moving geom per step), `scene.json`; meshes and height fields are shared under `scoring/results/_scenes/<world>/`.

Limits of the data: braking-side motor behaviour is unmeasured; battery current and motor heating need the motor
torque constant, gear ratio, winding resistance and battery specs (not available), so RMS torque stands in for heat.
