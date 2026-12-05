# 03_yaw_tracking (run name: gallop_yaw)

Adds command-relative yaw terms (`LEGS_YAW_FIX=1`: abad_mirror -0.5, yaw_rate_rel -0.5, yaw_hold_rel -1.5). Picked model_5500 (4.9-5.3 m/s, CoT 0.67-0.70).

- **Parent:** 02_bound_to_gallop/model_4200.pt (full resume)
- **Code:** `gallop_chain/legs_only_trainer/` as committed (rewrite v12).
- **Run folder:** `2026-11-17_00-00-00_gy_gallopyaw`
- **Checkpoint used by the next stage:** `model_5500.pt`, sha256 `037ad12bb38517e04c9822eede35fc3c8d962435d71c171a5c8c24324a851a01`
- **Params:** `params/overrides.yaml` (the run's own agent/env/deploy yaml, stored as differences; `python gallop_chain/restore_params.py 03` writes the full files here)
- **Command:** `cd gallop_chain/legs_only_trainer && LEGS_BOUND=1 LEGS_GALLOP=1 LEGS_LIMIT_PEN=1 LEGS_TERRAIN=mixed LEGS_W_PAIR=0.5 LEGS_W_POS=-5 LEGS_W_TRQ=-0.15 LEGS_W_VEL=-0.3 LEGS_X_CEIL=8.0 LEGS_YAW_FIX=1 python train.py --task xTerra-Mjlab-Velocity-LegsOnly-Dhav1w-Phase0 --num_envs 4096 --run_name gy_gallopyaw --max_iterations 1500 --resume true --load_run <02 run dir> --checkpoint model_4200.pt --headless`
