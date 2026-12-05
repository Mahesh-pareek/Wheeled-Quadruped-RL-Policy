# gallop_robust: how the robust net in `submission/final.pt` was trained

Stride's robust expert, the net Stride blends in from its terrain_low (7 m/s) and that drives the first ~1.5 s of a dash
from standstill (the sprint warm-up). It is Stride v3's robust recipe (mixed surfaces, 8-step action delay, speed cap 8.5)
started from the sideways gallop instead of Stride v3's own robust actor: 600 iterations from a gain-12 export of the
gallop, half the worlds on the measured leg-actuator curve, the gate terms of the sprint stages and a stronger heading
penalty above 6 m/s; exported with the ±25° hip clamp. Run name RB_gal_warm; `STAGE.md` has the run's details.
`wheel_limit_chain/` retrains `model_599.pt` under the wheel-speed cap into `final_policy/nets/stride_robust_6_to_6p25_ms.pt`.

## Warm start
Gallop stage 13's raw checkpoint (`gallop_chain/stages/13_pushes_1p6_exported_gallop/model_2400.pt`) exported to Stride's 372-wide actor
with heading gain 12. From `multi_net_policy_training/stride_v3/`, with stage 13's `params/` restored (`python gallop_chain/restore_params.py 13` from the repo root):

```bash
python scripts/stride_control/export.py ../../gallop_chain/stages/13_pushes_1p6_exported_gallop/model_2400.pt \
  ../../gallop_chain/stages/13_pushes_1p6_exported_gallop/params <dir> --gain 12 --tau-i 4 --symmetry 0
```
`<dir>/final_weights.pt` (sha256 `f1c3d2636973450ce2ac382a7c4abfe68953a1c9ba76b9f21f276afebc5d1121`) is the warm start
(checked: same bytes as the file the run loaded).

## Code
`multi_net_policy_training/stride_v3/` with `multi_net_policy_training/gallop_sprint/code.patch` and then this folder's
`code.patch` applied. This patch adds:
- `GATE_W_HEADING_HI` / `GATE_HEADING_VMIN` in `iterations/gate.py`: heading_error weight raised to the given value once the
  measured forward speed passes VMIN (0.5 m/s linear ramp), stock weight below;
- `STRIDE_OBS_FINITE` (default on) in `iterations/stride_control/env_cfg.py`: non-finite observation entries are zeroed and
  their envs reset, instead of stopping the trainer.

```bash
git apply --directory=multi_net_policy_training/stride_v3 multi_net_policy_training/gallop_sprint/code.patch   # from the repo root
git apply --directory=multi_net_policy_training/stride_v3 multi_net_policy_training/gallop_robust/code.patch
cd multi_net_policy_training/stride_v3
<knobs from the STAGE.md> SG_TAG=RB_gal SG_WARM=<warm start> SG_REC=robust STRIDE_PROFILE=fast STRIDE_ANCHOR=0.02 \
  STRIDE_SPEED_CAP=8.5 STRIDE_SAVE_INTERVAL=25 bash gate_stage.sh warm 600 1024 cuda:0
```
