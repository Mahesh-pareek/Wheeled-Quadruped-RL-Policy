"""Rigid top-box payload reset, available to every stage whatever its snapshot.

Copied unchanged from PR #14 lineage/stride_control_v3/selected_sprint/source_snapshot/stride_control/
events.py (rigid_payload_reset) and payload.py (box_payload_pseudo_inertia); the v2 snapshots predate them.
"""
import torch

from mjlab.managers.event_manager import RecomputeLevel, requires_model_fields


def box_payload_pseudo_inertia(mass, position, half_size=(0.10, 0.08, 0.05)):
    """Return additive 4x4 mass moments, including the payload's own inertia.

    This describes a rigid attached box at ``position``, rather than translating
    or scaling the robot trunk. A zero-mass sample contributes exactly zero.
    """
    half = mass.new_tensor(half_size)
    second_moment = position.unsqueeze(-1) * position.unsqueeze(-2)
    second_moment = second_moment + torch.diag(half.square() / 3.0)
    result = mass.new_zeros(*mass.shape, 4, 4)
    result[..., :3, :3] = mass[..., None, None] * second_moment
    result[..., :3, 3] = mass[..., None] * position
    result[..., 3, :3] = mass[..., None] * position
    result[..., 3, 3] = mass
    return result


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
