# Glossary

Terms used in `submission/MODEL_CARD.md`, `router_f2/`, `arena/` and the PR description. Definitions follow what the
code computes (`backtester/telemetry.py`, `arena/scripts/arena_score.py`, `router_f2/build/*.py`).

## Policies and networks

| term | meaning |
|---|---|
| **policy** | a TorchScript file (`policy.pt` / `final.pt`) that maps the 360-value observation to 16 actions at 50 Hz, plus its `deploy.yaml` (gains, limits, observation layout) |
| **Stride v3** ("Stride", the **fast net**) | the PR #14 policy: five PPO actors (nominal, pose, robust, sprint, recovery) plus 3 sprint-confidence and 3 grip classifiers that choose between them. Fastest policy we have (8.7 m/s on flat), weaker under strong shoves at low speed |
| **it21b** | the PR #12 lineage policy (it21_b, model 1600 of the 7-stage training chain); deploy limit 7.0 m/s |
| **spike600** (the **slow net**) | it21b fine-tuned for 600 iterations with one extra self-clearance penalty between the trunk's front spikes and the front thighs. Safer than Stride at about 2 m/s and below, weaker at 3-6 m/s under shoves; deploy limit 7.0 m/s. Slow net of v1 and v2 |
| **spikepush600** (the v3 **slow net**) | spike600 fine-tuned for 600 more iterations with stronger training pushes (±1.6 instead of ±1.1 m/s); fewer falls under shoves at 2 m/s and below; deploy limit 7.0 m/s |
| **router** | one TorchScript file that runs both nets every tick and outputs `(1 - w) * slow + w * fast`, with `w` chosen from the speed memory (below) |
| **router A** | an older router: smooth blend from slow to fast between 0.3 and 0.8 m/s, with it21b as the slow net |
| **F2 router v1** | hard switch at 0.45 / 0.65 m/s, spike600 as the slow net (first commit of this PR) |
| **F2 router v2** | the same nets, hard switch at 2.0 / 2.5 m/s (second commit of this PR) |
| **F2 router v3** | this policy: v2 with spikepush600 as the slow net |
| **deploy limit / vmax** | the largest forward command a policy accepts (`lin_vel_x` max in `deploy.yaml`): 8.5 m/s for Stride and the routers, 7.0 for it21b, spike600 and spikepush600 |

## Router mechanics

| term | meaning |
|---|---|
| **cmd, cmd_x** | the commanded forward speed (m/s); vy = sideways, wz = turn rate |
| **speed memory `s`** | `s = max(cmd_x, min(s_prev, max(v_wheels, s_prev - 3 m/s^2 * 0.02 s)))`. It jumps up with the command, decays at most 3 m/s^2 after a brake, and the measured wheel speed can hold it up but never raise it |
| **switch / hand-over** | the moment control passes between the nets: to Stride when `s >= 2.5`, back to the slow net when `s <= 2.0` |
| **hysteresis** | between 2.0 and 2.5 the router keeps whichever net it last chose, so it does not flicker |
| **fade / crossfade** | `w` moves from 0 to 1 (or back) over 0.2 s, never resting half-way |
| **amend** | Stride keeps control whenever a pose command is non-zero or cmd_x < -0.5 (reverse), cases the slow net was not trained for |
| **step-warmup** | a wrapper around Stride: for 75 ticks (1.5 s) after the command rises above 7 m/s, Stride's low-confidence **recovery route** is suppressed. Without it, a jump to 8.5 from a stand often locked Stride at about 4 m/s |
| **sprint retry** | a second part of the same wrapper: if Stride's recovery route has held the robot slow for 1.5 s while its tilt/rate guard stayed quiet, the hold is cleared and Stride may sprint again. Fixes the robot staying at ~4.6 m/s after a fast turn |
| **input clip** | the outermost layer of `final.pt`: before the nets see an observation, NaN becomes 0, every value is held to ±100, and the commands are held to the policy's limits (vx -1..8.5 m/s, vy ±0.5, wz ±1, height -0.12..0.03 m, pitch ±0.15, roll ±0.12, vx ±6 while a pose is set). Changes nothing for in-range inputs |
| **recovery route** | Stride's built-in fallback: above a 7 m/s command, if its sprint classifier stays unsure for 10 ticks, it switches to the recovery actor capped at 3 m/s for 3 s |
| **guard** | Stride's built-in limit on body tilt, rotation rate and observation innovation; when tripped it caps the speed at 3 m/s for 3 s |

## Arena (how the numbers were produced)

| term | meaning |
|---|---|
| **backtester** | the MuJoCo simulator package in `backtester/` (RK4 integrator, 5 ms step) that runs a policy through scenarios and records each run |
| **scenario** | one test setup: terrain scene, command timeline, payload, pushes, friction, motor strength, sensor noise |
| **run (trial)** | one simulated attempt at one scenario. In **stress** mode each scenario runs 8 times with randomised payload, friction (0.35-1.25x), motor strength (0.85-1.0x) and sensor noise; **nominal** mode runs it once without randomisation |
| **seed** | the random seed of a whole level (42 or 43). Every result is reported for both; a difference counts only if it shows on both |
| **level** | a suite of scenarios (`arena/levels/*.suite.json`): **L0a** holdout (27 scenarios), **L0b** ~10 cm dense rubble + flat 8 m/s, **L1** rubble, payloads, pushes, weak motors, low grip, **L2** seams at 0.3-0.8 m/s, **L3** speed changes and sprint lock-ups, **L4mid** seams at 4-6 m/s |
| **fall** | roll or pitch beyond 70 degrees at any moment; the run stops |
| **self-collision** | any contact between two parts of the robot (for example wheel against wheel, or front spike against thigh); the run stops. Counted by pair type: spike_thigh, hip_calf, wheel_wheel, wheel_hip, wheel_calf, other |
| **unsafe run** | a run that failed the safety check, i.e. it fell **or** self-collided (or both). Every fall is unsafe; an unsafe run may have no fall |
| **clean run** | a run with no fall (for "clean -> fall") or no safety failure (for "clean -> unsafe") |
| **clean -> fall / fall -> clean** | per-run comparison of two policies on the same scenario, trial and seed: how many runs the new policy loses that the old one survived, and how many it saves. A candidate is rejected if clean -> fall exceeds fall -> clean on both seeds |
| **progress** | distance covered along the commanded direction divided by the distance the command asked for, capped at 1; for a standing command, `exp(-drift / 0.25 m)`. "Progress on cmd >= 2 runs" averages it over runs commanded at 2 m/s or more |
| **mission success** | safe, progress >= 0.65, speed tracking within tolerance, stayed on the terrain patch, and (for standing scenarios) settled after pushes |
| **flat dash** | an unrandomised 30 s run on flat ground, starting at rest, with a constant forward command of 7, 8.5 or 9 m/s from t = 0 (`arena/levels/spd_flat.suite.json`). "Flat dash cmd 8.5" in the tables is the best 2 s speed of these runs; the 9 m/s run is above the deploy limit and not counted |
| **best 2 s** | the highest average forward speed over any 2-second window of a run |
| **mean speed (vx mean)** | average forward speed over the whole run, including acceleration |
| **shove** | a sideways force on the trunk, e.g. 300 N for 0.15 s, applied mid-run |
| **payload** | a box strapped on top (here usually 10 kg, centre of mass 0.24 m up, offset up to 7 cm) |
| **tie** | a difference of at most 4 safety events per 120 runs that does not repeat on the second seed |
| **veto (L4mid)** | a candidate may not fall more than the current best policy on L4mid's up-steps, ramp or hard-terrain step, on either seed |
| **runs above the deploy limit** | excluded from a policy's totals (so 7.0-limit policies are not charged for 8.5 m/s scenarios) |
