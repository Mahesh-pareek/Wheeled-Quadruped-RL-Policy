# 01_legs_only_mixed_terrain_joint_limits (run name: v5lim)

`multi_net_policy_training/slow_net/01_legs_only_mixed_terrain_joint_limits/` with sideways tracking. From scratch, legs only, 4000 iterations.

- **Parent:** from scratch
- **Code:** legs-only trainer of `multi_net_policy_training/slow_net/01_*`, with `gallop_chain/sideways_retrain/side_track.py` copied into its `iterations/` and `import side_track; side_track.apply(cfg, play)` added as the last step of the task's env-cfg function in `register.py`.
- **Driver stage:** 4000 iterations, picked `model_3999`
- **Run folder:** `2026-11-27_16-39-54_legs_v5lim`
- **Checkpoint:** `model_3999.pt`, sha256 `d8524c821b28ce375a2d076c30029ae69a5c26f017fe1472c79893df1c5db004`
- **Params:** `params/overrides.yaml`: the run's agent / env / deploy yaml, stored as differences; `python multi_net_policy_training/slow_net_sideways/restore_params.py 01` writes them to `params/`
- **Sideways knobs** (environment, read by `side_track.py`):

```
XTY_W=1.5 XTY_ENVS=0.2
```

- **Exact knobs** (one line per driver stage, as printed; for 01-02 the legs-only trainer's settings):

```
LEGS_TERRAIN=mixed LEGS_LIMIT_PEN=1 LEGS_W_POS=-5 LEGS_W_VEL=-0.3 LEGS_W_TRQ=-0.15 RUN_NAME=legs_v5lim MAX_ITER=4000 NUM_ENVS=4096 (iterations/legs_v5lim/scripts/train_legs_only.sh)
```
