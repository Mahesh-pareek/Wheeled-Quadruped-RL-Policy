# Scripts

Command-line tools used to train, export and check Stride.

## 01 — Where this fits

[Parent folder](../README.md) → **scripts**.

## 02 — Contents

| Name | What it is for |
|---|---|
| [stride_control/](stride_control/README.md) | Training, export, evaluation and reconstruction entry points for the historical Stride policy. |
| [_actuator.py](_actuator.py) | Actuator torque-speed model for the sim2sim recorders. |
| [_analytics.py](_analytics.py) | Sim2sim analytics: hardware-constraint and transfer-readiness diagnostics. |
| [_teleop_server.py](_teleop_server.py) | Loopback-only browser controls for live DHAV-1W policy rollouts. |
| [eval_hs_dhav1w.sh](eval_hs_dhav1w.sh) | Preserved sh artifact. |
| [scorecard_dhav1w.py](scorecard_dhav1w.py) | Team scorecard for DHAV-1W high-speed policies. |
| [sim2sim_mujoco_dhav1w.py](sim2sim_mujoco_dhav1w.py) | Sim2sim driver for DHAV-1W (wheeled) PPO policies in MuJoCo. |

## Additional inherited folders

- [mjlab/](mjlab/README.md): see its guide for contents and restoration.

## Files restored from COPIES

These files belong here but are stored once elsewhere. The restore command in
the Stride entry guide recreates them at these paths with verified bytes.

| Restored filename | Stored copy |
|---|---|
| `_scene_builder.py` | [outer_policy_training/scripts/_scene_builder.py](../../scripts/_scene_builder.py) |
| `_scene_load.py` | [outer_policy_training/scripts/_scene_load.py](../../scripts/_scene_load.py) |
| `_video_hud.py` | [outer_policy_training/scripts/_video_hud.py](../../scripts/_video_hud.py) |
