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


# hwfaith: measured P50 leg-motor curve (organisers, 21 Nov), hip/thigh joint side
#   tau(w) = min(38.71, 53.34 - 0.9759 w - 0.04997 w^2), zero at 24.3 rad/s; knee = 2x torque, w / 2.
# As mjlab's linear DC law: the line through the corner (9.9, 38.71) and the zero (24.3, 0), which stays
# under the quadratic (15 rad/s: 25.0 vs 27.5 N.m).
HW_SAT, HW_VNL, HW_EFFORT = 65.32, 24.3, 38.71


def actuator_law_reset(env, env_ids, hw_frac, hw_lo=0.0):
    """Per episode, blend each leg motor from the evaluator's linear law towards the measured one.

    hw_frac of the episodes draw a blend u ~ U(hw_lo, 1); the rest keep the evaluator's law (u = 0).
    """
    if env_ids is None:
        env_ids = torch.arange(env.num_envs, device=env.device)
    u = (hw_lo + (1.0 - hw_lo) * torch.rand(env_ids.numel(), 1, device=env.device)) * (torch.rand(env_ids.numel(), 1, device=env.device) < hw_frac)
    if not hasattr(env, "hw_law_u"):   # read by observations.motor_law (STRIDE_LAW_CRITIC)
        env.hw_law_u = torch.zeros(env.num_envs, 1, device=env.device)
    env.hw_law_u[env_ids] = u
    for act in env.scene["robot"].actuators:
        if not hasattr(act, "velocity_limit_motor") or any("wheel" in n for n in act.target_names):
            continue
        k = act.cfg.saturation_effort / 40.0   # 1 hip/thigh, 2 knee (2:1 after the motor)
        for name, lo, hi in (("saturation_effort", act.cfg.saturation_effort, HW_SAT * k),
                             ("velocity_limit_motor", act.cfg.velocity_limit, HW_VNL / k),
                             ("force_limit", act.cfg.effort_limit, HW_EFFORT * k)):
            getattr(act, name)[env_ids] = lo + (hi - lo) * u   # in place: the fused group holds views
