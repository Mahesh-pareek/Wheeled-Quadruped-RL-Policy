# 01_bound_from_scratch (run name: bound_sym)

Locked-wheel legs-only policy trained from scratch with a front/rear pair-similarity reward; wobble and tilt terms removed. It became a transverse gallop at 3-5 m/s.

- **Parent:** From scratch
- **Code:** `gallop_chain/legs_only_trainer/` + `code.patch` (rewrite v7). Apply with `git apply gallop_chain/stages/01_bound_from_scratch/code.patch` from the repo root (reverse it afterwards).
- **Run folder:** `2026-11-17_17-04-13_bs_bound`
- **Checkpoint used by the next stage:** `model_3999.pt`, sha256 `2e1f690a13f2e7e3aae437a2c9e42d1a4964061e6808818898006ca92489e8ea`
- **Params:** `params/overrides.yaml` (the run's own agent/env/deploy yaml, stored as differences; `python gallop_chain/restore_params.py 01` writes the full files here)
- **Command:** `cd gallop_chain/legs_only_trainer && LEGS_BOUND=1 LEGS_LIMIT_PEN=1 LEGS_TERRAIN=mixed LEGS_W_POS=-5 LEGS_W_TRQ=-0.15 LEGS_W_VEL=-0.3 python train.py --task xTerra-Mjlab-Velocity-LegsOnly-Dhav1w-Phase0 --num_envs 4096 --run_name bs_bound --max_iterations 4000 --headless`
