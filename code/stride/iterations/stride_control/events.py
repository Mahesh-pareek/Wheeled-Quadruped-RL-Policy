import torch

from mjlab.envs.mdp.dr import pseudo_inertia
from mjlab.managers.event_manager import RecomputeLevel, requires_model_fields
from .payload import box_payload_pseudo_inertia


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


@requires_model_fields("body_mass", "body_ipos", "body_inertia", "body_iquat", recompute=RecomputeLevel.set_const)
def rigid_payload_reset(env, env_ids, asset_cfg, zero_frac=0.65, max_mass=5.0,
                        offset_xy=0.07, height=0.14, corner_fraction=0.5):
    """Match the evaluator's attached box, including full-load corner samples."""
    from mjlab.envs.mdp.dr._core import _get_entity_indices, _select_default_values
    from mjlab.envs.mdp.dr.body import _reconstruct_pseudo_inertia_J, _decompose_pseudo_inertia_J
    if env_ids is None:
        env_ids = torch.arange(env.num_envs, device=env.device)
    env_ids = env_ids.to(device=env.device, dtype=torch.long)
    ids = _get_entity_indices(env.scene[asset_cfg.name].indexing, asset_cfg, "body", False).long()
    if ids.numel() != 1:
        raise ValueError("Attach one payload to the base body only")
    fields = ["body_mass", "body_ipos", "body_inertia", "body_iquat"]
    defaults = [_select_default_values(env, field, env_ids, ids) for field in fields]
    base = _reconstruct_pseudo_inertia_J(*defaults)
    shape = defaults[0].shape
    nominal = torch.rand(shape, device=env.device) < zero_frac
    corners = torch.rand(shape, device=env.device) < corner_fraction
    mass = max_mass * torch.rand(shape, device=env.device)
    mass = torch.where(corners, max_mass, mass)
    mass = torch.where(nominal, 0.0, mass)
    position = mass.new_empty(*shape, 3)
    xy = torch.rand(*shape, 2, device=env.device) * 2.0 - 1.0
    position[..., :2] = offset_xy * torch.where(corners[..., None], xy.sign(), xy)
    position[..., 2] = height
    values = _decompose_pseudo_inertia_J(base + box_payload_pseudo_inertia(mass, position))
    eg, bg = torch.meshgrid(env_ids, ids, indexing="ij")
    for field, value in zip(fields, values):
        getattr(env.sim.model, field)[eg, bg] = value
