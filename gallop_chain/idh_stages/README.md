# Gallop stages 14-17 with the Intrinsic Dynamics Head

This re-runs the v5 gallop's stages 14-17 with one change, the **Intrinsic Dynamics Head (IDH)**. Each stage keeps
its own knob line, iteration count, pick and parent order, and starts from stage 13's `model_2400.pt` as v5 did. Stage 18
then repeats v5's low-action-std stage on the IDH stage-17 checkpoint, with IDH still on (`18_low_action_std_exported_gallop/STAGE.md`).
Its export is `policy/nets/gallop.pt`; every other net, the tree and `deploy.yaml` are those of speed bands v5 with the pose net.

```
stage 13 model_2400 --14 + IDH (1201 it)--> --15 + IDH (601)--> --16 + IDH (601)--> --17 + IDH (601)-->
  --18 + IDH, action std 0.28 (201)--> export as stage 17 did --> policy/nets/gallop.pt --> policy/build.py --> submission/final.pt
```

## What IDH adds (training only)

`iterations/idh.py` adds the following, all switched on by `XT_IDH=1`:

1. **A torque head.** One linear layer, 128 -> 16, on the actor's last hidden layer. It starts at zero and predicts
   the torque each joint's motor applied during the control step. The targets are the mean `qfrc_actuator` over the
   physics substeps, divided by the joint's effort limit (40, 40, 80 and 14 N m for hip, thigh, calf and wheel).
2. **An auxiliary loss**, `alpha * sum_j (tau_pred_j - tau_j)^2`, whose gradient reaches the shared trunk.
   - `alpha` is 0.1 for the first 10 iterations of each stage, while the head learns.
   - After that, `alpha` is 3e-3.
3. **A dynamics reward**, `w * mean_j (tau_j - tau_pred_j)^2 * dt`, so torque the policy cannot predict costs reward
   (slams, slips, saturation, jerky switching).
   - `w` is 0 for the first 10 iterations of each stage.
   - It is then fixed so that the penalty is `XT_IDH_RHO=0.02` of the mean |reward|.
   - In stage 17 it settled at -3.4.

The head is **not part of the policy**. It is saved under the checkpoint key `idh` and dropped at export, so the
exported gallop has v5's exact inputs (360), outputs (16) and tensors (14 tensors, 357,311 values).

`iterations/idh_run.py` is the entry point. It installs IDH on the trained task only, then runs `iterations/train.py`.
With `XT_IDH` unset, the run is `train.py`'s own run.

`XT_QUIET_OVERFLOW=1` sets MuJoCo Warp's `Option.warn_overflow` to false. This stops the per-step "height field
collision overflow" printout, which otherwise fills the logs, and it changes nothing in the physics.

## Code for these stages

The repo root holds the stage 10-12 code. These stages need stage 17's code plus the sideways-tracking module, as v5's
stages 14-17 did:

```bash
git apply gallop_chain/stages/15_speed_terms/code.patch            # includes stage 14's changes
git apply gallop_chain/stages/16_mahony_tilt/code.patch
git apply gallop_chain/stages/17_tracking_knee_floor_exported_gallop/code.patch
cp gallop_chain/sideways_retrain/side_track.py iterations/
git apply gallop_chain/sideways_retrain/side_track.patch
bash scripts/restore_copies.sh gallop_chain/
```

`scripts/chain/chain_stage.sh` now runs `${XT_PY_ENTRY:-iterations/train.py}`. The default is unchanged.

## Run

From the repo root, in the training environment:

```bash
bash scripts/chain/idh_stages.sh                 # stages 14-17, 4096 envs; resumes an interrupted stage
SMOKE=1 bash scripts/chain/idh_stages.sh          # 5 iterations per stage, 512 envs
IDH=0 SMOKE=1 bash scripts/chain/idh_stages.sh    # without IDH: the configuration check below
```

Each stage writes `gallop_chain/idh_stages/<stage>/model_<pick>.pt` and `params/`. On one A100, a stage took about
3.4 s per iteration, and all four took 3 h 15 min.

## Export and build

```bash
bash scripts/restore_copies.sh gallop_chain/idh_stages/
bash scripts/chain/idh_export.sh gallop_chain/idh_stages/18_low_action_std_exported_gallop/model_200.pt policy/nets/gallop.pt
python -I policy/build.py submission
```

`idh_export.sh` runs stage 17's own export: `make_submission.py --sym 0 --vx 8.5` with stage 13's params, then
`hip_clamp.py 25`, then `euler_gallop.py 1.0 1.5`, then `strip_debug.py`.

## Checks done

| Check | Result |
|---|---|
| With `IDH=0`, `params/env.yaml` and `agent.yaml` of each stage against the original stage's | identical for all four stages, apart from env count, iterations and run name |
| v5's stage-17 `model_600.pt` through `idh_export.sh` against v5's `policy/nets/gallop.pt` | the same 14 tensors, weight difference 0, action difference 0 over 1,200 stateful steps |
| `policy/build.py` with v5's nets against v5's `submission/final.pt` | action difference 0 over 3,072 stateful steps |
| This `final.pt` against v5's with the pose net (the same tree with v5's stage-18 gallop) | the same tensor names and shapes, 3,306,609 values in both, 360 inputs and 16 outputs. Only 16 tensors differ: the gallop's, in both places the tree uses it (the speed band and Stride's nominal slot). With no pose command, its actions equal those of v5's tree without the pose net and with this gallop (max difference 0, 4,000 stateful steps). |

`idh_stages.sh` runs stages 14-17; stage 18 is a single driver stage with the knob line in its `STAGE.md`.

Results: `RESULTS.md` compares the IDH stage-17 gallop with v5's stage-17 gallop. The shipped stage-18 gallop is
evaluated in `submission/MODEL_CARD.md`.
