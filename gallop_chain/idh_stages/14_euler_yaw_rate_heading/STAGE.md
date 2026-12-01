# IDH 14_euler_yaw_rate_heading (run folder: 2026-12-02_00-21-36_IDHV5_14_it17_a)

Gallop chain stage 14 of PR #44 (speed bands v5), re-run with the Intrinsic Dynamics Head on. Everything else is the
original stage's: see `gallop_chain/stages/14_euler_yaw_rate_heading/STAGE.md` for what the stage changes and why.

- **Parent:** `gallop_chain/stages/13_pushes_1p6_exported_gallop/model_2400.pt`
- **Driver stage:** `it17_a`, 1201 iterations, picked `model_1200` (the same counts as the original stage)
- **Knobs:** the original stage's "Exact knobs" line, without `XT16_ANCHOR_CKPT` (the driver sets it to the parent; its
  weight is 0 in this stage), plus `XT_IDH=1 XT_IDH_RHO=0.02 XT_QUIET_OVERFLOW=1`
- **Checkpoint:** `gallop_chain/idh_stages/14_euler_yaw_rate_heading/model_1200.pt`. The IDH head and its weight are under the checkpoint key `idh`, never in `actor_state_dict`.
- **Params:** `params/`, this run's. With `XT_IDH` unset, the same code writes the original stage's `env.yaml` and
  `agent.yaml` exactly; with IDH on, `env.yaml` adds only the `id_target` observation group (the torque targets, not an
  actor input).
