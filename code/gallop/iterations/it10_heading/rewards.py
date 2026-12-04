"""Left/right wheel clearance (it10).

Wheel-assist training (it10_sw / it10_sfw, model_500) learned to turn in
place by swinging the rear wheels inward, and the scorecard's
track_0_0_-1 ends in RL_wheel <-> RR_wheel contact at 1.3 s. donor_env only
senses the same-side pairs (FL/RL, FR/RR, wheel/calf), so this contact was
simulated but never priced, while the evaluator fails any robot-robot touch.

Wheels are cylinders r 0.086, half-width 0.027: their bounding spheres
(0.090 m) cannot touch beyond 0.18 m between centres. Nominal stance spacing
is 0.395 m. The shaping term charges ((d0 - d) / scale)^2 below d0.
"""

import torch

LATERAL_PAIRS = (("FL_wheel", "FR_wheel"), ("RL_wheel", "RR_wheel"))


def lateral_wheel_clearance(env, d0=0.22, scale=0.04):
    robot = env.scene["robot"]
    ids = getattr(env, "_xt10_lat_ids", None)
    if ids is None:
        ids = [[robot.find_bodies(n)[0][0] for n in pair] for pair in LATERAL_PAIRS]
        env._xt10_lat_ids = ids
    pos = robot.data.body_link_pos_w
    out = torch.zeros(env.num_envs, device=env.device)
    for a, b in ids:
        d = torch.linalg.vector_norm(pos[:, a] - pos[:, b], dim=-1)
        out = out + ((d0 - d) / scale).clamp(min=0.0, max=2.0).square()
    return out


def capped_directional_progress(env, command_name="twist", command_threshold=0.1,
                                max_progress_rate=6.0, rel_cap=1.15, margin=0.2):
    """donor_env's ``directional_progress`` with a cap relative to the command.

    The donor term caps the paid rate at an absolute 6 m/s, so at a 1 m/s
    command running at 1.6 m/s still earns +0.6 per step. The full scorecard
    on it10_sfw_500 shows exactly that overshoot: 1 -> 1.64, 2 -> 3.05 m/s,
    tracking 0.44-0.58. Here the paid rate is also capped at
    rel_cap * |cmd_xy| + margin (5.95 at the 5 m/s dash command).
    """
    from xterra_loco.mjlab.tasks.velocity.mdp import go2_parity_rewards as gpr

    rate = gpr.directional_progress(env, command_name=command_name,
                                    command_threshold=command_threshold,
                                    max_progress_rate=max_progress_rate)
    cmd = torch.linalg.vector_norm(env.command_manager.get_command(command_name)[:, :2], dim=1)
    return torch.minimum(rate, rel_cap * cmd + margin)
