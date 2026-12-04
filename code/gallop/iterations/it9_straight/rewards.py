"""Same-side wheel clearance for the bound.

Every self-collision measured on the donor and on it9_a (backtester vxmax and
badterrain_hs, scorecard pushes at 5 m/s) is a front wheel hitting the rear
wheel on the same side (FR/RR, FL/RL), up to 283 N. At full speed the bound's
gather phase brings those wheels together under the trunk: clearance reached
0.0 cm on 3/15 donor dashes and 5/15 it9_a model_500 dashes.

The donor env prices only actual contact (``undesired_contacts`` at 1 N,
weight -1, about 0.02 reward per contact step), which a faster stride can
outbid, and gives no gradient before contact. This term charges the gap
closing below ``margin``, so the policy is pulled away before the wheels touch.
"""

import torch

WHEEL_RADIUS = 0.086  # m, wheel collision cylinder (dhav1w.xml)
SIDE_PAIRS = (("FL_wheel", "RL_wheel"), ("FR_wheel", "RR_wheel"))


def wheel_clearance(env, margin=0.05):
    """Sum over sides of ((margin - gap) / margin)^2 for gap < margin, in [0, 2].

    gap = |p_front - p_rear| - 2 * radius between wheel centres. Same-side
    wheels are nearly coplanar, so this slightly underestimates the true gap
    whenever they are offset sideways, which errs toward more clearance.
    """
    robot = env.scene["robot"]
    ids = getattr(env, "_xt_wheel_pair_ids", None)
    if ids is None:
        ids = [[robot.find_bodies(name)[0][0] for name in pair] for pair in SIDE_PAIRS]
        env._xt_wheel_pair_ids = ids
    pos = robot.data.body_link_pos_w
    out = torch.zeros(env.num_envs, device=env.device)
    for front, rear in ids:
        gap = torch.linalg.vector_norm(pos[:, front] - pos[:, rear], dim=-1) - 2.0 * WHEEL_RADIUS
        out = out + ((margin - gap) / margin).clamp(min=0.0, max=1.0).square()
    return out


def heading_hold_long(env, command_name="twist", max_err=1.0, min_cmd=0.2,
                      tau=8.0, straight_wz=0.05):
    """it7's ``heading_hold``, but the reference survives forward-speed changes.

    it7 resets the reference on ANY command change. ACS resamples vx every
    2.5 s, so the term only ever saw 2.5 s of drift: a 0.03 rad/s bias costs
    0.075 rad and is nearly free, yet over a 20 s dash it builds to 35 deg
    and 20-54 m of lateral error (it9_a model_1000, vxmax). Here the reference
    survives vx changes.

    it9_d (model_300) ran the first version at weight -3 and lost 1.6-2 s of
    dash time plus two scorecard tracking falls. That version had three flaws:

    * The error was clamped at ``max_err`` and the reference never forgot, so
      after a push or a turn the robot could sit at the clamp, paying the full
      weight every step with zero gradient until the episode ended.
    * The reference integrated cmd wz, so every bit of turn-tracking lag
      accumulated into heading error: turning was taxed on top of
      ``yaw_rate_error``.
    * The reference kept running while standing or turning in place, so that
      drift was charged once the robot started moving.

    Now the term only applies to straight commands (|wz| < ``straight_wz``,
    moving); otherwise the reference follows the actual yaw. The reference
    leaks toward the heading with time constant ``tau``, so a steady bias b
    settles at error b * tau (0.03 rad/s -> 0.24 rad at 8 s) and a one-off
    yaw kick decays instead of being charged forever. The clamp is a smooth
    max_err * tanh(|err| / max_err), which keeps a gradient.
    """
    import math
    robot = env.scene["robot"]
    cmd = env.command_manager.get_command(command_name)
    q = robot.data.root_link_quat_w
    w, x, y, z = q.unbind(-1)
    yaw = torch.atan2(2.0 * (w * z + x * y), 1.0 - 2.0 * (y * y + z * z))
    ref = getattr(env, "_xt_hl_ref", None)
    last = getattr(env, "_xt_hl_cmd", None)
    if ref is None or ref.shape != yaw.shape:
        ref, last = yaw.clone(), cmd.clone()
    moving = torch.linalg.vector_norm(cmd[:, :2], dim=1) > min_cmd
    straight = moving & (cmd[:, 2].abs() < straight_wz)
    fresh = ((env.episode_length_buf <= 1) | ~straight
             | (cmd[:, 1] - last[:, 1]).abs().gt(1e-4))
    err = torch.remainder(yaw - ref + math.pi, 2.0 * math.pi) - math.pi
    # Leak: move the reference a fraction dt / tau of the way toward the heading.
    ref = ref + err * min(1.0, env.step_dt / tau)
    ref = torch.where(fresh, yaw, ref)
    env._xt_hl_ref, env._xt_hl_cmd = ref, cmd.clone()
    err = torch.where(fresh, torch.zeros_like(err), err)
    return max_err * torch.tanh(err.abs() / max_err)
