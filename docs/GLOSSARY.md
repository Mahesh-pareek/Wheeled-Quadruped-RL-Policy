# Glossary

**In brief:** `final.pt` is one TorchScript file holding two locomotion policies for the DHAV-1W. A slow net
(spikepush600) drives at 2 m/s and below, where it is steadier under shoves; a fast net (Stride v3) drives from
2.5 m/s up, to 8.7 m/s on flat ground. A router picks between them every tick, and an input clip keeps every
observation inside the limits the policy was built for. All numbers in the model card come from the arena: fixed
scenario levels run in the bundled MuJoCo backtester.

Definitions follow what the code computes (the F2 router's build scripts, not kept; `testers/backtester/backtester/telemetry.py`,
`multi_net_policy_training/testing_arena/scripts/arena_score.py`).

## 1. The shipped policy, outside in

| term | meaning |
|---|---|
| **policy** | a TorchScript file (`policy.pt` / `final.pt`) mapping the 360-value observation to 16 actions (12 leg positions, 4 wheel velocities) every 0.02 s, plus its `deploy.yaml` (limits, gains, observation layout) |
| **input clip** | the outermost layer: NaN becomes 0, every value is held to ±100, commands are held to the deploy limits (vx -1..8.5 m/s, vy ±0.5, wz ±1; height -0.12..0.03 m, pitch ±0.15, roll ±0.12; vx ±6 while a pose is set). In-range inputs pass unchanged |
| **router** | runs both nets every tick and outputs `(1 - w) * slow + w * fast`, with `w` set from the speed memory |
| **slow net: spikepush600** | used at 2.0 m/s and below. it21b fine-tuned twice: spike600 (an extra self-clearance penalty between the trunk's front spikes and the front thighs), then 600 iterations with stronger training pushes (±1.6 instead of ±1.1 m/s). Deploy limit 7.0 m/s |
| **fast net: Stride v3** ("Stride") | used from 2.5 m/s up, and for reverse and pose commands. The Stride v3 release: five PPO actors (nominal, pose, robust, sprint, recovery) chosen by 3 sprint-confidence and 3 grip classifiers. Deploy limit 8.5 m/s |
| **step-warmup** | wrapper around Stride: for 75 ticks (1.5 s) after the command rises above 7 m/s, Stride's recovery route is suppressed. Without it a jump to 8.5 m/s from a stand often locked Stride near 4 m/s |
| **sprint retry** | same wrapper: once the recovery route has held the robot slow for 1.5 s with the guard quiet, the hold is cleared and Stride may sprint again (fixes ~4.6 m/s after a fast turn) |

## 2. Router mechanics

| term | meaning |
|---|---|
| **cmd, cmd_x / vy / wz** | the commanded forward speed (m/s), sideways speed and turn rate |
| **speed memory `s`** | `s = max(cmd_x, min(s_prev, max(v_wheels, s_prev - 3 m/s² x 0.02 s)))`: jumps up with the command, decays at most 3 m/s² after a brake; the wheel speed can hold it up but never raise it |
| **switch (hand-over)** | to Stride when `s >= 2.5`, back to the slow net when `s <= 2.0`; in between the last choice is kept (**hysteresis**), so it never flickers |
| **fade** | `w` moves between 0 and 1 over 0.2 s and never rests half-way |
| **amend** | Stride keeps control whenever a pose command is non-zero or cmd_x < -0.5, cases the slow net was not trained for |
| **recovery route** | Stride's fallback: above a 7 m/s command, if its sprint classifier stays unsure for 10 ticks, the recovery actor takes over, capped at 3 m/s for 3 s |
| **guard** | Stride's limit on body tilt, rotation rate and observation innovation; when tripped it caps speed at 3 m/s for 3 s |

## 3. Versions and lineage

| term | meaning |
|---|---|
| **it21b** | it21_b model 1600, the end of the slow net's training chain from legs-only v6w5 (it21_b lineage); deploy limit 7.0 m/s |
| **spike600** | it21b + the spike-thigh clearance penalty, 600 iterations; slow net of v1 and v2 |
| **router A** | first router: smooth blend between 0.3 and 0.8 m/s, it21b as the slow net (not used) |
| **F2 router v1 / v2 / v3** | hard switch at 0.45 / 0.65 m/s with spike600 (v1); at 2.0 / 2.5 m/s with spike600 (v2); v2 with spikepush600 and the sprint retry (v3, shipped) |
| **deploy limit / vmax** | the largest forward command a policy accepts (`lin_vel_x` max in `deploy.yaml`) |

## 4. Arena: how the numbers were produced

| term | meaning |
|---|---|
| **backtester** | the simulator harness in `testers/backtester/` (MuJoCo; the F2 router was scored with its 5 ms RK4 `team` preset): runs a policy through scenarios and records each run |
| **scenario** | one test: terrain scene, command timeline, payload, shoves, friction, motor strength, sensor noise |
| **run (trial), stress / nominal** | one simulated attempt at a scenario. **Stress** runs each scenario 8 times with randomised payload, friction (0.35-1.25x), motor strength (0.85-1.0x) and sensor noise; **nominal** runs it once, unrandomised |
| **seed** | the random seed of a whole level (42 or 43). Results are reported for both |
| **level** | a suite of scenarios in `multi_net_policy_training/testing_arena/levels/`: **L0a** holdout (27 scenarios), **L0b** ~10 cm dense rubble + flat 8 m/s, **L1** rubble, payloads, pushes, weak motors, low grip, **L2** seams at 0.3-0.8 m/s, **L3** speed changes and sprint lock-ups, **L4mid** seams at 4-6 m/s |
| **shove** | a force on the trunk mid-run, e.g. 300 N for 0.15 s |
| **payload** | a box on top, usually 10 kg with its centre of mass 0.24 m up, offset up to 7 cm |

## 5. Metrics and decision rules

| term | meaning |
|---|---|
| **fall** | roll or pitch beyond 70° at any moment; the run stops |
| **self-collision** | contact between two parts of the robot (counted by pair: spike_thigh, hip_calf, wheel_wheel, wheel_hip, wheel_calf, other); the run stops |
| **unsafe run** | a run that fell or self-collided (or both). Every fall is unsafe; not every unsafe run is a fall |
| **clean -> fall / fall -> clean** | per-run comparison of two policies on the same scenario, trial and seed: runs the new policy loses that the old one survived, and runs it saves |
| **progress** | distance covered along the commanded direction / distance asked for, capped at 1; for a standing command `exp(-drift / 0.25 m)` |
| **mission success** | safe, progress >= 0.65, speed tracked within tolerance, stayed on the terrain patch, and (standing scenarios) settled after pushes |
| **best 2 s** | the highest average forward speed over any 2 s window of a run |
| **flat dash** | an unrandomised 30 s run on flat ground from rest at a constant 7, 8.5 or 9 m/s command (`multi_net_policy_training/testing_arena/levels/spd_flat.suite.json`); 9 m/s is above the deploy limit and not counted |
| **tie** | a difference of at most 4 safety events per 120 runs that does not repeat on the second seed |
| **reject rule** | a candidate is rejected if its clean -> fall exceeds fall -> clean on both seeds |
| **veto (L4mid)** | a candidate may not fall more than the current best on L4mid's up-steps, ramp or hard-terrain step, on either seed |
| **runs above the deploy limit** | excluded from a policy's totals, so 7.0-limit policies are not charged for 8.5 m/s scenarios |
