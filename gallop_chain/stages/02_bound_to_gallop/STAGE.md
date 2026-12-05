# 02_bound_to_gallop (run name: gallop_ft)

Adds `gallop_gap` (+2.0: the trailing foot of each pair lands about 40 ms after its mate), halves pair_similarity, lets the speed cap climb to 8. Picked model_4200 (best CoT, 0.66-0.68).

- **Parent:** 01_bound_from_scratch/model_3999.pt (full resume: optimizer and speed cap)
- **Code:** `gallop_chain/legs_only_trainer/` + `code.patch` (rewrite v9). Apply with `git apply gallop_chain/stages/02_bound_to_gallop/code.patch` from the repo root (reverse it afterwards).
- **Run folder:** `2026-11-17_00-00-00_gf_gallop`
- **Checkpoint used by the next stage:** `model_4200.pt`, sha256 `a393d7b4b2447ad337caca92653124f577e5d65576a95e5fa60a10488cb93f77`
- **Params:** `params/overrides.yaml` (the run's own agent/env/deploy yaml, stored as differences; `python gallop_chain/restore_params.py 02` writes the full files here)
- **Command:** `cd gallop_chain/legs_only_trainer && LEGS_BOUND=1 LEGS_GALLOP=1 LEGS_LIMIT_PEN=1 LEGS_TERRAIN=mixed LEGS_W_PAIR=0.5 LEGS_W_POS=-5 LEGS_W_TRQ=-0.15 LEGS_W_VEL=-0.3 LEGS_X_CEIL=8.0 python train.py --task xTerra-Mjlab-Velocity-LegsOnly-Dhav1w-Phase0 --num_envs 4096 --run_name gf_gallop --max_iterations 2001 --resume true --load_run <01 run dir> --checkpoint model_3999.pt --headless`
