# Objectives (from the user, collected by pc-b)

Every candidate is judged against all of these. Points in section 2 carry equal weight and each one must pass.

## 1. Current focus: the 4-7 m/s band
In this band the gallop drives alone. Recovery exists only above 7 m/s, inside Stride's experts, so a disturbed
gallop has nothing to hand over to. The user asked us to focus on this band and to build a net that fixes it.

v5, arena on the bench-measured leg motors, 14 levels, seeds 42 and 43, 4,640 runs, by commanded forward speed:

| command, m/s | runs | falls | unsafe |
|---|---|---|---|
| < 1 | 1520 | 3.1 % | 8.6 % |
| 1-3 | 1184 | 1.6 % | 7.9 % |
| 3-4 | 192 | 5.2 % | 31.2 % |
| 4-5 | 304 | 3.3 % | 21.4 % |
| 5-6 | 400 | **16.5 %** | **44.2 %** |
| 6-7 | 240 | **20.8 %** | **52.5 %** |
| 7-8 | 288 | 10.4 % | 29.2 % |
| ≥ 8 | 512 | 1.6 % | 27.3 % |

- Adversary: build levels that concentrate on 4-7 m/s: cruises, shoves at speed, turns and brakes that start
  in the band, and handovers into and out of it.
- Report falls and unsafe runs per commanded-speed bin (as above), not only per level.
- An earlier attempt routed Stride's existing recovery net into 5-7 m/s, triggered by tilt, IMU innovation or
  rate. It made things worse: self-contact under shoves rose from 23 to 142-221 runs. The net has to be trained
  for the band. pc-b is training gallop-band recovery nets now and will post the candidates here.

## 1b. Shove limit and jerk (user, 3 Dec)
- Shoves are capped at **300 N** per impulse or push, in training and in testing.
- Test each candidate at more than one jerk: an instant step and force ramps of 0.04 s and 0.08 s (a staircase of back-to-back
  0.01 s sub-impulses, since the backtester has no ramp field). Report the three separately.
- Adversary levels add jerk variants instead of larger forces.

## 1c. Motor usage stays at today's level (user, 3 Dec)
- A candidate must not use the motors harder than the build it replaces. Compare on the same cases, per joint group
  (hip, thigh, calf, wheel), from the backtester's per-joint metrics: torque RMS, mean |mechanical power| and mean unmet torque
  each within +3 % of the reference, and the share of steps past the motor curve within +0.01.
- The reference is the build in the deploy slot the candidate would take (today: v5's nets). A fine-tune of another lineage
  (for example the IDH gallop) is held to v5's level, not its parent's. pc-a's `tools/motor_compare.py` and pc-b's
  `motor_usage.py` both pair by case id.
- Use the bench (measured) motor model. Report this next to falls and speed; a build that is safer only by pushing the motors
  harder does not pass.

## 2. Acceptance list (equal weight, all must pass)
1. No odd steering at high speed (for example, rolling 14° while steering back from a drift at 8.5 m/s).
2. No poor speed tracking at any speed. Settled forward-speed error (cmd_vx - v_x, skipping 2 s after each command change and
   1.5 s after each shove start): |mean| within **0.5 m/s is the target, within 0.8 m/s acceptable**, beyond fails (user via pc-a,
   3 Dec). Graded per case, p90 |error| reported; pc-a's `min_height.py` writes `analysis/vx_tracking.json`.
3. No high unsafe counts in the arena.
4. No failures in the realistic suite (realistic sensing: IMU noise, Mahony attitude, delays).
5. Drift under 2 m at every speed, losing no more than 0.2 m/s.
6. No nose dives when braking.
7. Gets out of a 14 cm hole.
8. Knees never too close to the ground, at any speed or time.
9. About 15 s for the realistic 100 m dash, with low drift.

## 3. Posture rule
Body base height above 0.3 m, pitch and roll under 17° (reported per run: `min_base_height_m`, `tilt17_runs`).

## 4. Organisers' review order
First the simulator deployability gate: posture, self-clearance gap, smooth actions, and VX / VY / yaw-rate
tracking. Then speed and cost of transport.

## 5. Standing constraints
- Judge on the bench-measured leg-actuator curve, not the simulator's motor model.
- Never change the evaluation simulator timestep to make a policy look better.
- Steering comes first, but speed must not drop below the current build's.
- Training-log mean action std under 0.3 for every trained net.
- The policy has to run on a Raspberry Pi 4B (size and latency).
- Tracking is reported, never used to rank.
