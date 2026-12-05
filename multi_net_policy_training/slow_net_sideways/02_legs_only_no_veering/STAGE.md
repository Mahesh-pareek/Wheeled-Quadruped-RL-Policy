# 02_legs_only_no_veering (run name: v6w5)

`multi_net_policy_training/slow_net/02_legs_only_no_veering/` with sideways tracking: yaw-rate, yaw-hold and hip-abduction mirror terms; 3000 iterations.

- **Parent:** 01_legs_only_mixed_terrain_joint_limits/model_3999.pt
- **Code:** legs-only trainer of `multi_net_policy_training/slow_net/02_*`, with `gallop_chain/sideways_retrain/side_track.py` copied into its `iterations/` and `import side_track; side_track.apply(cfg, play)` added as the last step of the task's env-cfg function in `register.py`.
- **Driver stage:** 3000 iterations, picked `model_2999`
- **Run folder:** `2026-11-27_19-34-47_legs_v6w5`
- **Checkpoint:** `model_2999.pt`, sha256 `6866733512f3a71f80d81e264c24ea7cfc82eab004127caf4c470a01cc53da39`
- **Params:** `params/overrides.yaml`: the run's agent / env / deploy yaml, stored as differences; `python multi_net_policy_training/slow_net_sideways/restore_params.py 02` writes them to `params/`
- **Sideways knobs** (environment, read by `side_track.py`):

```
XTY_W=1.5 XTY_ENVS=0.2
```

- **Exact knobs** (one line per driver stage, as printed; for 01-02 the legs-only trainer's settings):

```
LEGS_TERRAIN=mixed LEGS_LIMIT_PEN=1 LEGS_W_POS=-5 LEGS_W_VEL=-0.3 LEGS_W_TRQ=-0.15 LEGS_YAW_FIX=1 LEGS_W_YAWRATE=-0.5 LEGS_W_YAWHOLD=-1.5 LEGS_W_ABAD=-0.5 LEGS_X_MIN=3.0 RUN_NAME=legs_v6w5 MAX_ITER=3000 NUM_ENVS=4096 WARM_START=<01 model_3999.pt>
```
