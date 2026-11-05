# sim2sim analysis — dhav1w

**Overall: FAIL**

- policy: `<repo>/iterations/legs_v6w5/ckpt_local/2026-11-04_22-06-35_legs_v6w5/model_2999.pt`
- scene: `<repo>/xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml`
- cmd_vel: `[4.0, 0.0, 0.0]`
- cmd_pose: `[0.0, 0.0, 0.0]`
- has_pose_cmd: `True`
- pose_nominal_height: `0.44049`
- pose_height_is_deviation: `True`
- actuator_model: `auto`
- raw_action_clip: `100.0`
- body_mass: `22.91382075`
- robot_mass: `22.913820750000003`
- spawn: `[0.0, 0.0, 0.45]`
- spawn_yaw: `0.0`
- payload_kg: `0.0`
- payload_com_z: `0.1`
- self_contact_pairs: `{}`
- self_clearance_pair: `FL_calf_collision1 | trunk_collision`
- duration: 8.00 s

## Hardware constraints

| | check | detail |
|---|---|---|
| FAIL | Actuator saturation | worst joint RR_calf_joint spends 56.5% of the run on the torque-speed bound (peak unmet 59.0 N.m) |
| FAIL | Joint speed vs no-load speed | RR_calf_joint peaks at 9.8 rad/s = 103% of its 9.52 rad/s no-load speed |
| PASS | Joint-limit margin | RR_calf_joint comes within 82 mrad of a hard stop |
| WARN | Peak torque vs continuous limit | FR_thigh_joint peaks at 40.0 N.m = 100% of its 40 N.m limit |
| PASS | Action clip | 0.00% of raw actions sit on the +-100 clip (max |a| = 21.3) |
| WARN | Peak contact force | RL_wheel_collision peaks at 812 N = 3.6 body weights |
| PASS | Foot slip | FR_wheel_collision is on the friction cone for 2% of its stance (mu=0.8) |
| PASS | Support consistency | mean total normal force is 0.99 x body weight (should average ~1.0 in steady locomotion) |
| PASS | Requested vs realised torque | max |tau_app - qfrc_actuator| = 0 N.m on FL_hip_joint; a non-zero gap means the MJCF ctrlrange/actuatorfrcrange disagrees with the deploy actuator model |
| WARN | Torque spectral content | FL_hip_joint has 10.5% of its torque power above the 25 Hz control Nyquist (dominant 10 Hz) -- energy there cannot survive real latency and filtering |
| INFO | Torque slew rate | RR_calf_joint peaks at 118192 N.m/s (no --dtau-limit given, so not graded) |
| PASS | Observation range | index 0 (velocity_commands[0]) sits on its training clip 0.0% of the run; obs at the clip means the network is being driven out of distribution |
| PASS | Forward-velocity tracking | commanded 4.00 m/s, achieved 4.04 m/s (mean error 0.04 m/s) |

## Totals

- peak mechanical power: 1276 W
- mean mechanical power: 699 W
- mechanical energy: 5590 J

## Per joint

| joint | peak tau | % of limit | saturated | peak dq | % of no-load | min margin to stop | I2t |
|---|---|---|---|---|---|---|---|
| FL_hip_joint | 10.2 N.m | 26% | 0.0% | 5.4 rad/s | 29% | 286 mrad | 124 |
| FL_thigh_joint | 39.9 N.m | 100% | 4.8% | 13.3 rad/s | 70% | 1104 mrad | 4281 |
| FL_calf_joint | 53.5 N.m | 67% | 35.2% | 9.1 rad/s | 95% | 185 mrad | 2735 |
| FL_wheel_joint | 0.1 N.m | 1% | 0.0% | 0.2 rad/s | 0% | n/a | 0 |
| FR_hip_joint | 18.5 N.m | 46% | 0.0% | 5.4 rad/s | 28% | 415 mrad | 416 |
| FR_thigh_joint | 40.0 N.m | 100% | 9.2% | 13.2 rad/s | 70% | 1238 mrad | 4384 |
| FR_calf_joint | 45.2 N.m | 57% | 23.0% | 9.3 rad/s | 97% | 204 mrad | 2507 |
| FR_wheel_joint | 0.1 N.m | 0% | 0.0% | 0.1 rad/s | 0% | n/a | 0 |
| RL_hip_joint | 21.9 N.m | 55% | 0.0% | 4.8 rad/s | 25% | 388 mrad | 654 |
| RL_thigh_joint | 40.0 N.m | 100% | 18.9% | 11.1 rad/s | 58% | 1332 mrad | 3498 |
| RL_calf_joint | 80.0 N.m | 100% | 46.7% | 9.6 rad/s | 101% | 166 mrad | 6484 |
| RL_wheel_joint | 0.1 N.m | 1% | 0.0% | 0.3 rad/s | 1% | n/a | 0 |
| RR_hip_joint | 16.5 N.m | 41% | 0.0% | 4.1 rad/s | 22% | 472 mrad | 425 |
| RR_thigh_joint | 40.0 N.m | 100% | 24.6% | 11.7 rad/s | 62% | 1313 mrad | 3823 |
| RR_calf_joint | 72.5 N.m | 91% | 56.5% | 9.8 rad/s | 103% | 82 mrad | 4984 |
| RR_wheel_joint | 0.2 N.m | 1% | 0.0% | 0.4 rad/s | 1% | n/a | 0 |

## Contacts

| foot | peak normal | body wts | duty | impulse | peak tangential | on friction cone | slip |
|---|---|---|---|---|---|---|---|
| FL_wheel_collision | 651 N | 2.9 | 15% | 344.3 N.s | 157 N | 0% of stance | n/a |
| FR_wheel_collision | 628 N | 2.8 | 16% | 345.4 N.s | 200 N | 2% of stance | n/a |
| RL_wheel_collision | 812 N | 3.6 | 20% | 615.4 N.s | 346 N | 0% of stance | n/a |
| RR_wheel_collision | 649 N | 2.9 | 18% | 483.3 N.s | 153 N | 1% of stance | n/a |

- flight phase (no foot loaded): 35.0% of the run
- mean total normal force: 0.99 x body weight

## Efficiency

- distance: 32.3 m, mechanical energy 5590 J
- mechanical cost of transport: 0.769 (E / (m g d))
- specific energy: 7.55 J/m/kg
- electrical: kt / winding resistance unknown -- electrical and thermal-loss numbers are NOT computable and are reported as unavailable rather than guessed

## Landings

| foot | landings | peak landing force | mean | peak dF/dt |
|---|---|---|---|---|
| FL_wheel_collision | 26 | 651 N | 560 N | 272745 N/s |
| FR_wheel_collision | 27 | 628 N | 537 N | 240975 N/s |
| RL_wheel_collision | 30 | 812 N | 662 N | 216210 N/s |
| RR_wheel_collision | 46 | 649 N | 410 N | 320262 N/s |

## Rewards

Recomputed with the run's own reward functions and the weights from its `params/env.yaml`.

**Total return: 5.37** (sum of weighted terms x dt over 8.0 s)

| term | weight | mean weighted | return |
|---|---|---|---|
| self_collision_0 | -1 | -1.2500 | -10.000 |
| self_collision_1 | -1 | -1.2500 | -10.000 |
| self_collision_2 | -1 | -1.2500 | -10.000 |
| self_collision_3 | -1 | -1.2500 | -10.000 |
| soft_landing | -0.002 | -0.2660 | -2.128 |
| yaw_hold | -1.5 | -0.1503 | -1.202 |
| joint_deviation_hip | -0.1 | -0.1028 | -0.822 |
| joint_torques | -2e-05 | -0.0778 | -0.623 |
| lin_vel_z | -2 | -0.0524 | -0.419 |
| ang_vel_xy | -0.02 | -0.0411 | -0.329 |
| abad_mirror | -0.5 | -0.0160 | -0.128 |
| flat_orientation | -5 | -0.0103 | -0.083 |
| yaw_rate | -0.5 | -0.0078 | -0.063 |
| joint_power | -1e-06 | -0.0007 | -0.005 |
| stand_still | -0.5 | +0.0000 | +0.000 |
| no_command_motion | -0.005 | +0.0000 | +0.000 |
| off_direction | -0.5 | +0.0000 | +0.000 |
| track_lin_vel_y | 0.3 | +0.1708 | +1.366 |
| track_lin_vel_x_lin | 0.3 | +0.2569 | +2.055 |
| track_lin_vel_y_lin | 0.3 | +0.2904 | +2.323 |
| track_avg_lin_vel_xy | 0.5 | +0.3547 | +2.838 |
| track_ang_vel_z | 1 | +0.4901 | +3.921 |
| track_lin_vel_x | 1 | +0.8099 | +6.479 |
| directional_progress | 1 | +4.0238 | +32.191 |

Terms that could NOT be recomputed (reported as unavailable, never as zero):

- `base_height` — AttributeError: '_CmdMgr' object has no attribute 'get_term'
- `action_rate` — AttributeError: '_ActMgr' object has no attribute 'active_terms'
- `smoothness` — AttributeError: '_ActMgr' object has no attribute 'active_terms'
- `wheel_action_rate` — AttributeError: '_ActMgr' object has no attribute 'active_terms'
- `wheel_action_smoothness` — AttributeError: '_ActMgr' object has no attribute 'active_terms'
- `ground_reaction_force_moving` — AttributeError: '_NS' object has no attribute 'force'
- `limit_joint_pos` — AttributeError: '_NS' object has no attribute 'soft_joint_pos_limits'
- `limit_joint_vel` — AttributeError: '_Entity' object has no attribute 'actuators'
- `limit_torque` — AttributeError: '_Entity' object has no attribute 'actuators'
- `feet_air_time` — AttributeError: '_NS' object has no attribute 'last_air_time'
