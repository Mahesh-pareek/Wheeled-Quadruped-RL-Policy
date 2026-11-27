# Stride Control

Checks for policy composition, observations and supporting Stride logic.

## 01 — Where this fits

[Parent folder](../README.md) → **stride_control**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [test_contact_filter.py](test_contact_filter.py) | Python implementation. Main entry points: `test_training_self_contact_patterns_cover_all_real_leg_collision_geoms`, `test_robot_subtree_filter_ignores_floor_but_detects_robot_contact`. |
| [test_gain_schedule.py](test_gain_schedule.py) | Python implementation. Main entry points: `test_gain_schedule_matches_fixed_gain_at_endpoints_and_preserves_straight_commands`. |
| [test_mixture.py](test_mixture.py) | Python implementation. Main entry points: `test_mixture_preserves_expert_endpoints_and_advances_both_states`, `test_invalid_gate_rejected`, `test_pose_gate_preserves_nominal_and_pose_endpoints`. |
| [test_observations.py](test_observations.py) | Python implementation. Main entry points: `test_training_features_match_deployment_and_reset_only_selected_environments`. |
| [test_payload.py](test_payload.py) | Python implementation. Main entry points: `mass_moments`, `test_payload_matches_mujoco_fused_rigid_box_at_all_corners`, `test_zero_mass_does_not_modify_robot`. |
| [test_policy.py](test_policy.py) | Python implementation. Main entry points: `test_reflection_is_an_involution_and_preserves_forward_motion`, `test_exact_symmetry_of_export`, `test_restore_retains_entire_speed_actor_when_heading_is_zero`, `observations`, `test_integrator_accumulates_bias_and_clips_without_nan`. |
| [test_regularizer.py](test_regularizer.py) | Python implementation. Main entry points: `Actor`, `test_prior_is_frozen_and_penalizes_drift_with_actor_gradients`, `test_symmetry_gradient_is_finite_and_original_sample_count_is_respected`. |
| [test_sprint.py](test_sprint.py) | Python implementation. Main entry points: `CommandActor`, `test_guard_uses_observations_recovers_and_resets`, `test_sprint_gate_preserves_baseline_and_advances_inactive_state`, `test_identity_adapter_preserves_sequential_actions_and_reset`, `test_bounded_sprint_treats_larger_requests_as_its_validated_ceiling`. |
| [test_traction.py](test_traction.py) | Python implementation. Main entry points: `FixedActor`, `FixedConfidence`, `CommandEcho`, `ObservedConfidence`, `observation`. |
| [test_yaw_rate.py](test_yaw_rate.py) | Python implementation. Main entry points: `test_gravity_based_yaw_rate_matches_orientation_finite_difference`. |

## 03 — How to use this folder

Use the file map to locate the implementation or evidence you need. For current
policy assembly and the required PR #22 evaluation baseline, start at the Stride
folder guide. This historical subtree needs the original repository dependencies.

# EXTRA INFO

Historical identifiers and executable filenames are retained so imports, manifests
and reconstruction checks keep referring to the original artifacts. Some files
are stored through the repository’s `COPIES.tsv`; raw checkpoints may remain on
the original Stride release. See the main Stride guide for reconstruction details.
