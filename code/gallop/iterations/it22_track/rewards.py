"""it22 reward terms (v1).

abs_vel_error   L1 error between the commanded and the actual planar base velocity,
                |cmd_x - v_x| + |cmd_y - v_y|, with v smoothed by a short EMA so a
                gait's within-stride oscillation is not charged, only the mean speed.
                Zero at full stick (cmd_x >= XT17_FAST_CMD, "as fast as possible"), so
                the dash behaviour is untouched.  Use a NEGATIVE weight.
"""

import torch

from iterations.it17_fastcap.rewards import FAST_CMD


def abs_vel_error(env, command_name: str = "twist", alpha: float = 0.1) -> torch.Tensor:
    cmd = env.command_manager.get_command(command_name)[:, :2]
    v = env.scene["robot"].data.root_link_lin_vel_b[:, :2]
    ema = getattr(env, "_xt22_ema", None)
    if ema is None or ema.shape != v.shape:
        ema = v.clone()
    fresh = (env.episode_length_buf <= 1).unsqueeze(1)          # new episode: restart the average
    ema = torch.where(fresh, v, (1.0 - alpha) * ema + alpha * v)
    env._xt22_ema = ema
    err = (cmd - ema).abs().sum(dim=1)
    return err * (cmd[:, 0] < FAST_CMD).float()


SIDE_PAIRS = (("FL_wheel", "RL_wheel"), ("FR_wheel", "RR_wheel"))


def side_wheel_clearance(env, d0=0.22, scale=0.04):
    """it23: front/rear wheel centres on the SAME side closer than d0 [m] (wheel radius 0.086, so they
    touch near 0.17).  Squared shoulder, capped at 2 per pair.  Same shape as it10's
    lateral_wheel_clearance, which covers the left/right pairs."""
    robot = env.scene["robot"]
    ids = getattr(env, "_xt23_side_ids", None)
    if ids is None:
        ids = [[robot.find_bodies(n)[0][0] for n in pair] for pair in SIDE_PAIRS]
        env._xt23_side_ids = ids
    pos = robot.data.body_link_pos_w
    out = torch.zeros(env.num_envs, device=env.device)
    for a, b in ids:
        d = torch.linalg.vector_norm(pos[:, a] - pos[:, b], dim=-1)
        out = out + ((d0 - d) / scale).clamp(min=0.0, max=2.0).square()
    return out


def motor_strength(env, env_ids, scale_range=(0.85, 1.0)):
    """it23 reset event: scale every DC motor's stall torque AND continuous limit by one factor per env
    (no-load speed unchanged), like the backtester's actuator_scale."""
    from mjlab.actuator.dc_actuator import DcMotorActuator
    if env_ids is None:
        env_ids = torch.arange(env.num_envs, device=env.device)
    s = torch.empty(len(env_ids), 1, device=env.device).uniform_(*scale_range)
    for a in env.scene["robot"].actuators:
        if not isinstance(a, DcMotorActuator):
            continue
        a.saturation_effort[env_ids] = float(a.cfg.saturation_effort) * s
        a.set_effort_limit(env_ids, effort_limit=a.default_force_limit[env_ids] * s)
