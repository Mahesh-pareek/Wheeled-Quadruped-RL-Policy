# sim2sim analysis — dhav1w

**Overall: FAIL**

- policy: `<repo>/iterations/legs_v6w5/ckpt_local/2026-11-04_22-06-35_legs_v6w5/model_2999.pt`
- scene: `<repo>/xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml`
- cmd_vel: `[3.0, 0.0, 0.0]`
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
- push: `{'force_n': 250.0, 'dir': [0.0, 1.0, 0.0], 'start_s': 4.0, 'dur_s': 0.1}`
- self_contact_pairs: `{}`
- self_clearance_pair: `FL_calf_collision1 | trunk_collision`
- duration: 8.00 s

## Hardware constraints

| | check | detail |
|---|---|---|
| FAIL | Actuator saturation | worst joint RR_calf_joint spends 41.9% of the run on the torque-speed bound (peak unmet 59.6 N.m) |
| WARN | Joint speed vs no-load speed | RL_calf_joint peaks at 9.5 rad/s = 99% of its 9.52 rad/s no-load speed |
| PASS | Joint-limit margin | RR_calf_joint comes within 62 mrad of a hard stop |
| WARN | Peak torque vs continuous limit | RL_thigh_joint peaks at 40.0 N.m = 100% of its 40 N.m limit |
| PASS | Action clip | 0.00% of raw actions sit on the +-100 clip (max |a| = 20.5) |
| WARN | Peak contact force | FL_wheel_collision peaks at 789 N = 3.5 body weights |
| PASS | Foot slip | FR_wheel_collision is on the friction cone for 3% of its stance (mu=0.8) |
| PASS | Support consistency | mean total normal force is 1.00 x body weight (should average ~1.0 in steady locomotion) |
| PASS | Requested vs realised torque | max |tau_app - qfrc_actuator| = 0 N.m on FL_hip_joint; a non-zero gap means the MJCF ctrlrange/actuatorfrcrange disagrees with the deploy actuator model |
| WARN | Torque spectral content | FL_hip_joint has 8.6% of its torque power above the 25 Hz control Nyquist (dominant 10 Hz) -- energy there cannot survive real latency and filtering |
| INFO | Torque slew rate | RR_calf_joint peaks at 104309 N.m/s (no --dtau-limit given, so not graded) |
| PASS | Observation range | index 0 (velocity_commands[0]) sits on its training clip 0.0% of the run; obs at the clip means the network is being driven out of distribution |
| WARN | Forward-velocity tracking | commanded 3.00 m/s, achieved 3.36 m/s (mean error 0.36 m/s) |

## Totals

- peak mechanical power: 1196 W
- mean mechanical power: 570 W
- mechanical energy: 4561 J

## Per joint

| joint | peak tau | % of limit | saturated | peak dq | % of no-load | min margin to stop | I2t |
|---|---|---|---|---|---|---|---|
| FL_hip_joint | 17.0 N.m | 43% | 0.0% | 5.6 rad/s | 30% | 253 mrad | 150 |
| FL_thigh_joint | 34.1 N.m | 85% | 0.0% | 11.2 rad/s | 59% | 1075 mrad | 2839 |
| FL_calf_joint | 66.6 N.m | 83% | 26.5% | 9.2 rad/s | 97% | 202 mrad | 2014 |
| FL_wheel_joint | 0.0 N.m | 0% | 0.0% | 0.1 rad/s | 0% | n/a | 0 |
| FR_hip_joint | 20.8 N.m | 52% | 0.0% | 5.4 rad/s | 29% | 431 mrad | 294 |
| FR_thigh_joint | 35.4 N.m | 88% | 0.5% | 12.9 rad/s | 68% | 1275 mrad | 3091 |
| FR_calf_joint | 35.4 N.m | 44% | 18.1% | 9.0 rad/s | 95% | 164 mrad | 1848 |
| FR_wheel_joint | 0.0 N.m | 0% | 0.0% | 0.0 rad/s | 0% | n/a | 0 |
| RL_hip_joint | 17.6 N.m | 44% | 0.0% | 6.3 rad/s | 33% | 360 mrad | 391 |
| RL_thigh_joint | 40.0 N.m | 100% | 17.2% | 10.2 rad/s | 54% | 1271 mrad | 3092 |
| RL_calf_joint | 80.0 N.m | 100% | 36.8% | 9.5 rad/s | 99% | 168 mrad | 5853 |
| RL_wheel_joint | 0.2 N.m | 1% | 0.0% | 0.4 rad/s | 1% | n/a | 0 |
| RR_hip_joint | 28.3 N.m | 71% | 0.0% | 4.9 rad/s | 26% | 467 mrad | 432 |
| RR_thigh_joint | 40.0 N.m | 100% | 23.9% | 11.9 rad/s | 63% | 1302 mrad | 3476 |
| RR_calf_joint | 72.2 N.m | 90% | 41.9% | 9.4 rad/s | 99% | 62 mrad | 4844 |
| RR_wheel_joint | 0.2 N.m | 2% | 0.0% | 0.4 rad/s | 1% | n/a | 0 |

## Contacts

| foot | peak normal | body wts | duty | impulse | peak tangential | on friction cone | slip |
|---|---|---|---|---|---|---|---|
| FL_wheel_collision | 789 N | 3.5 | 18% | 373.3 N.s | 290 N | 0% of stance | n/a |
| FR_wheel_collision | 523 N | 2.3 | 18% | 327.7 N.s | 227 N | 3% of stance | n/a |
| RL_wheel_collision | 721 N | 3.2 | 22% | 598.8 N.s | 266 N | 0% of stance | n/a |
| RR_wheel_collision | 593 N | 2.6 | 20% | 495.6 N.s | 182 N | 0% of stance | n/a |

- flight phase (no foot loaded): 27.8% of the run
- mean total normal force: 1.00 x body weight

## Efficiency

- distance: 26.9 m, mechanical energy 4561 J
- mechanical cost of transport: 0.755 (E / (m g d))
- specific energy: 7.40 J/m/kg
- electrical: kt / winding resistance unknown -- electrical and thermal-loss numbers are NOT computable and are reported as unavailable rather than guessed

## Landings

| foot | landings | peak landing force | mean | peak dF/dt |
|---|---|---|---|---|
| FL_wheel_collision | 26 | 789 N | 522 N | 233943 N/s |
| FR_wheel_collision | 28 | 523 N | 452 N | 167964 N/s |
| RL_wheel_collision | 31 | 721 N | 575 N | 202028 N/s |
| RR_wheel_collision | 40 | 593 N | 425 N | 315507 N/s |

## Rewards

Recomputed with the run's own reward functions and the weights from its `params/env.yaml`.

**Total return: -1.62** (sum of weighted terms x dt over 8.0 s)

| term | weight | mean weighted | return |
|---|---|---|---|
| self_collision_0 | -1 | -1.2975 | -10.380 |
| self_collision_1 | -1 | -1.2975 | -10.380 |
| self_collision_2 | -1 | -1.2975 | -10.380 |
| self_collision_3 | -1 | -1.2975 | -10.380 |
| soft_landing | -0.002 | -0.2140 | -1.712 |
| yaw_hold | -1.5 | -0.1366 | -1.093 |
| joint_deviation_hip | -0.1 | -0.1044 | -0.835 |
| joint_torques | -2e-05 | -0.0653 | -0.523 |
| lin_vel_z | -2 | -0.0423 | -0.339 |
| ang_vel_xy | -0.02 | -0.0285 | -0.228 |
| abad_mirror | -0.5 | -0.0157 | -0.126 |
| flat_orientation | -5 | -0.0093 | -0.075 |
| yaw_rate | -0.5 | -0.0083 | -0.066 |
| joint_power | -1e-06 | -0.0005 | -0.004 |
| stand_still | -0.5 | +0.0000 | +0.000 |
| no_command_motion | -0.005 | +0.0000 | +0.000 |
| off_direction | -0.5 | +0.0000 | +0.000 |
| track_lin_vel_y | 0.3 | +0.1503 | +1.202 |
| track_lin_vel_x_lin | 0.3 | +0.2595 | +2.076 |
| track_lin_vel_y_lin | 0.3 | +0.2847 | +2.278 |
| track_avg_lin_vel_xy | 0.5 | +0.3346 | +2.677 |
| track_ang_vel_z | 1 | +0.5641 | +4.513 |
| track_lin_vel_x | 1 | +0.7307 | +5.845 |
| directional_progress | 1 | +3.2886 | +26.309 |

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
