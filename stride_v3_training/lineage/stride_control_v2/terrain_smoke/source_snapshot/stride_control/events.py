import torch

from mjlab.envs.mdp.dr import pseudo_inertia
from mjlab.managers.event_manager import RecomputeLevel, requires_model_fields


@requires_model_fields("body_mass", "body_ipos", "body_inertia", "body_iquat", recompute=RecomputeLevel.set_const)
def payload_reset(env, env_ids, asset_cfg, alpha_range, t1_range, t2_range, t3_range, zero_frac):
    if env_ids is None:
        env_ids = torch.arange(env.num_envs, device=env.device)
    nominal = torch.rand(env_ids.numel(), device=env.device) < zero_frac
    for ids, ranges in ((env_ids[nominal], [(0.0, 0.0)] * 4),
                        (env_ids[~nominal], [alpha_range, t1_range, t2_range, t3_range])):
        if ids.numel():
            pseudo_inertia(env, ids, asset_cfg=asset_cfg, alpha_range=ranges[0],
                           t1_range=ranges[1], t2_range=ranges[2], t3_range=ranges[3])
