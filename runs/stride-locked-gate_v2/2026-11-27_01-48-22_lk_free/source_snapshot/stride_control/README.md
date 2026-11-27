# Stride Control v3

See [the current model card](../../submission/MODEL_CARD.md) for architecture,
training, results, collision reproduction, limitations and evaluation commands.
The policy is the frozen candidate 06 with unchanged weights. Complete selected
ancestry is in [lineage](../../lineage/stride_control_v3/README.md).

Current implementation: `policy.py`, `sprint.py`, `traction.py`, `env_cfg.py`,
`runner.py`, `commands.py`, `observations.py`, `rewards.py`, `regularizer.py`,
`events.py`, `surfaces.py`, `payload.py` and `recovery_terrain.py`.
Saved source snapshots take precedence over current training settings when
reproducing a historical stage. Runtime reconstruction uses the current source.
