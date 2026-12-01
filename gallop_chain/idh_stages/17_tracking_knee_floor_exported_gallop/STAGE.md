# IDH 17_tracking_knee_floor_exported_gallop (run folder: 2026-12-02_02-58-52_IDHV5_17_it17_a)

Gallop chain stage 17 of PR #44 (speed bands v5), re-run with the Intrinsic Dynamics Head on. Everything else is the
original stage's: see `gallop_chain/stages/17_tracking_knee_floor_exported_gallop/STAGE.md` for what the stage changes and why.

- **Parent:** `gallop_chain/idh_stages/16_mahony_tilt/model_600.pt`
- **Driver stage:** `it17_a`, 601 iterations, picked `model_600` (the same counts as the original stage)
- **Knobs:** the original stage's "Exact knobs" line, without `XT16_ANCHOR_CKPT` (the driver sets it to the parent; its
  weight is 0 in this stage), plus `XT_IDH=1 XT_IDH_RHO=0.02 XT_QUIET_OVERFLOW=1`
- **Checkpoint:** `gallop_chain/idh_stages/17_tracking_knee_floor_exported_gallop/model_600.pt`, stored once as `submission/final_weights.pt` (`bash scripts/restore_copies.sh gallop_chain/` puts it back). The IDH head and its weight are under the checkpoint key `idh`, never in `actor_state_dict`.
- **Params:** `params/`, this run's. With `XT_IDH` unset, the same code writes the original stage's `env.yaml` and
  `agent.yaml` exactly; with IDH on, `env.yaml` adds only the `id_target` observation group (the torque targets, not an
  actor input).
