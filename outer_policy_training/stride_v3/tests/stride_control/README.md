# Stride Control

Checks for policy composition, observations and supporting Stride logic.

## 01 — Where this fits

[Parent folder](../README.md) → **stride_control**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [test_contact_filter.py](test_contact_filter.py) | Checks that self-contact detection includes robot collisions and excludes the floor. |
| [test_gain_schedule.py](test_gain_schedule.py) | Checks straight and turning gain endpoints and preservation of straight commands. |
| [test_mixture.py](test_mixture.py) | Checks actor-blend endpoints, pose selection and state updates for inactive actors. |
| [test_observations.py](test_observations.py) | Checks matching training/deployment inputs and selective episode resets. |
| [test_payload.py](test_payload.py) | Checks payload mass and inertia against the MuJoCo rigid-body calculation. |
| [test_policy.py](test_policy.py) | Checks heading restoration, reflection symmetry and bounded heading integration. |
| [test_regularizer.py](test_regularizer.py) | Checks teacher freezing, actor gradients and reflection-loss sampling. |
| [test_sprint.py](test_sprint.py) | Checks sprint selection, observation-based recovery, command adaptation and episode resets. |
| [test_traction.py](test_traction.py) | Checks grip/confidence selection and composite policy state handling. |
| [test_yaw_rate.py](test_yaw_rate.py) | Checks the gravity-based yaw-rate estimate against numerical orientation changes. |

## 03 — How to use this folder

Use the file map to locate the implementation or evidence you need. For current
policy assembly and the required PR #22 evaluation baseline, start at the Stride
folder guide. This historical subtree needs the original repository dependencies.

# MISC

Saved experiment records retain their original run IDs and paths. Current stage
names are mapped in the lineage rename record. Python package names, checkpoint
filenames and saved source code retain their original meanings. See the Stride
entry guide for file restoration and the complete historical checkout.
