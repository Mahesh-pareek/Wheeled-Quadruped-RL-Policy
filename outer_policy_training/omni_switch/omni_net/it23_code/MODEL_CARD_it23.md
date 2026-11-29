# it23-omni_v1 (11 Nov 2026 22:40) — research loop campaign 01, low-speed omni tracking
Why: the champion (it21_b model_1600) scores 0.780 on the scorecard tracking battery. It never moves under a
lateral command (vy = 0.00 for 0.5 and 1.0 m/s commands) and turns at 0.43 rad/s for a 1.0 rad/s in-place yaw
command. The lateral/yaw exp kernels (std <= 0.25) pay 0.002 for ignoring a 0.5 m/s command, so there is no slope,
and the command sampler almost never produces vx ~ 0 with vy or wz != 0 (ACS rewrites vx; forward/sprint lanes zero
vy, wz): measured 0.000 of steps in a 32-env rollout.
Continues from it21-rollfric_v1_0356_06nov: warm start and anchor = it21_b model_1600 (logs/warm/it21_b_model_1600.pt,
sha256 65dacb71...). Code = that iteration's code plus iterations/it23_omni (env_cfg, rewards, commands, register)
and scripts/hpc_iter/{launch,chain}_it23.sh, chunk_it23.pbs. Recipe = it21_b's knob set exactly, plus
  XT23_OMNI_W     graded lateral/yaw tracking term (iterations/it23_omni/rewards.py), 0 = off = it21_b env
  XT23_OMNI_LANE  0.25 of resampled non-sprint, non-standing envs get vx = 0 with lateral / yaw / both commands
Variants: a = W 0.5, b = W 1.0, c = W 2.0. In-job eval: it16 eval_loop (dash at 7.0, sprint guard).
Task xTerra-Mjlab-Velocity-Omni-Dhav1w-Phase1, logs under logs/him_rsl_rl/mjlab/it23/phase1/.
