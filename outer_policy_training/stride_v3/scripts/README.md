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

## 03 — How to use this folder

Use the file map to locate the implementation or evidence you need. For current
policy assembly and the required PR #22 evaluation baseline, start at the Stride
folder guide. This historical subtree needs the original repository dependencies.

# EXTRA INFO

Historical identifiers and executable filenames are retained so imports, manifests
and reconstruction checks keep referring to the original artifacts. Some files
are stored through the repository’s `COPIES.tsv`; raw checkpoints may remain on
the original Stride release. See the main Stride guide for reconstruction details.
