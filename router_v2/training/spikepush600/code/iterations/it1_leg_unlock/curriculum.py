import os

import torch

# Exams (one per exam_s of sim time, ~20 PPO iterations) the cap may go without
# a new high before the run is stopped. The 4 Nov overnight runs froze near
# 4 m/s by iteration ~250 and burned the other 4,750 iterations; 0 disables.
STALL_EXAMS = int(os.environ.get("XT_STALL_EXAMS", "40"))


class SpeedCapStalled(RuntimeError):
    pass


def speed_frontier(env, env_ids, command_name="twist", x_start=3.0, x_min=1.0, x_max=6.0, x_back=2.0,
                   step=0.1, exam_s=10.0, min_count=2000.0, promote_err=0.2, demote_err=0.35, max_fall=0.15):
    command = env.command_manager.get_term(command_name)
    if not hasattr(env, "_xt_speed_cap_x"):
        env._xt_speed_cap_x = float(x_start)
        env._xt_speed_pool = [0.0, 0.0, 0.0, 0.0, 0.0]
        env._xt_speed_exam = 0.0
        env._xt_speed_rel = 0.0
        env._xt_speed_fall = 0.0
        env._xt_speed_best = float(x_start)
        env._xt_speed_stale = 0
    if env_ids is not None and len(env_ids) > 0 and env.common_step_counter > 0:
        metrics = command.metrics
        pool = env._xt_speed_pool
        pool[0] += float(metrics["band_x_err"][env_ids].sum())
        pool[1] += float(metrics["band_x_mag"][env_ids].sum())
        pool[2] += float(metrics["band_x_cnt"][env_ids].sum())
        pool[3] += float(env.termination_manager.terminated[env_ids].sum())
        pool[4] += float(len(env_ids))
    now = float(env.common_step_counter) * env.step_dt
    pool = env._xt_speed_pool
    if now - env._xt_speed_exam >= exam_s and pool[2] >= min_count:
        env._xt_speed_rel = pool[0] / max(pool[1], 1e-6)
        env._xt_speed_fall = pool[3] / max(pool[4], 1.0)
        if env._xt_speed_rel < promote_err and env._xt_speed_fall < max_fall:
            env._xt_speed_cap_x = min(env._xt_speed_cap_x + step, x_max)
        elif env._xt_speed_rel > demote_err or env._xt_speed_fall > 2.0 * max_fall:
            env._xt_speed_cap_x = max(env._xt_speed_cap_x - step, x_min)
        env._xt_speed_pool = [0.0, 0.0, 0.0, 0.0, 0.0]
        env._xt_speed_exam = now
        if env._xt_speed_cap_x > env._xt_speed_best + 1e-6:
            env._xt_speed_best, env._xt_speed_stale = env._xt_speed_cap_x, 0
        elif env._xt_speed_best < x_max - 1e-6:
            env._xt_speed_stale += 1
        if STALL_EXAMS and env._xt_speed_stale >= STALL_EXAMS:
            raise SpeedCapStalled(
                f"[STALL] speed cap stuck at {env._xt_speed_best:.2f} m/s for {STALL_EXAMS} exams "
                f"(band_rel_err {env._xt_speed_rel:.3f}, fall {env._xt_speed_fall:.3f}); "
                "stopping so the GPU is not spent on a frozen curriculum (XT_STALL_EXAMS=0 disables)")
    cap = env._xt_speed_cap_x
    command.cfg.ranges.lin_vel_x = (-min(cap, x_back), cap)
    return {
        "speed_cap_x": torch.tensor(cap),
        "band_rel_err": torch.tensor(env._xt_speed_rel),
        "fall_rate": torch.tensor(env._xt_speed_fall),
        "stale_exams": torch.tensor(float(env._xt_speed_stale)),
    }
