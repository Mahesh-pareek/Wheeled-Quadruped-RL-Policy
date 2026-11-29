# gallop_sprint: how the sprint net in `submission/final.pt` was trained

`policy/nets/stride_sprint.pt` drives from 7.5 m/s. Speed bands v4 uses stage 03; v3 used stage 02. It is Stride v3's sprint recipe started from the sideways gallop
(`gallop_chain/stages/13_pushes_1p6_exported_gallop/`) instead of Stride's own control actor.

| folder | run name | what the stage did |
|---|---|---|
| `01_sprint_from_sideways_gallop/` | AT_sprint_skp16_s1 | v3 sprint recipe, 600 iterations, from a gain-12 export of the gallop; half the worlds on the measured leg-actuator curve |
| `02_sprint_longer_calf_free_exported_stride_sprint/` | AT_sprint2_skp16_s2 | 2000 more iterations with the calf out of the torque, joint-limit and joint-speed penalties (`STRIDE_FREE_CALF=1`); speed bands v3's sprint net |
| `03_attitude_filter_exported_stride_sprint/` | IS_b_warm | 400 more iterations with 90 % of episodes seeing an IMU-filter tilt estimate (1-3 s time constant) instead of the true tilt, and a small gyro bias; exported with the ±25° hip clamp |

## Code
`code.patch` turns `outer_policy_training/stride_v3/` into the code both stages ran (the measured-motor mix,
`iterations/gate.py` terms, self-clearance, shove and gallop modules, the calf switch, and `gate_stage.sh`):

```bash
git apply --directory=outer_policy_training/stride_v3 outer_policy_training/gallop_sprint/code.patch
cd outer_policy_training/stride_v3
<knobs from the STAGE.md> SG_TAG=<tag> SG_WARM=<parent> SG_REC=sprint STRIDE_PROFILE=fast STRIDE_ANCHOR=0.02 \
  STRIDE_SPEED_CAP=9.5 bash gate_stage.sh warm <iterations> 1024 cuda:0
```

Stage 03 adds `attitude.patch` on top of `code.patch` (from the repo root, `git apply --directory=outer_policy_training/stride_v3` each, `code.patch` first). It adds `imu_gravity` and the
gyro bias to `iterations/stride_control/observations.py` and the `STRIDE_IMU_TAU` / `STRIDE_IMU_EXACT` /
`STRIDE_GYRO_BIAS` knobs to `env_cfg.py`, `GATE_W_HEADING_HI` and `STRIDE_OBS_FINITE` (as in `gallop_robust/code.patch`),
`STRIDE_RESUMED` (an interrupted run resumes its own checkpoint) in `gate_stage.sh` and `runner.py`, and two modules
`env_cfg.py` imports that do nothing unless their knobs are set (`handover.py`, `STRIDE_HANDOVER`; `low_pose.py`,
`STRIDE_LOWPOSE_W`; neither was set).
