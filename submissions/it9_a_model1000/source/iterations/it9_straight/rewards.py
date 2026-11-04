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
