"""Identical transition and loaded-push exposure in both motion arms."""
import torch
import os
from mjlab.managers.event_manager import RecomputeLevel, requires_model_fields
from iterations.stride_control.events import rigid_payload_reset
from .math import lane_mask, push_ceiling, sample_push_times


def _ids(env, env_ids):
    all_ids = torch.arange(env.num_envs, device=env.device)
    return all_ids if env_ids is None else all_ids[env_ids] if isinstance(env_ids, slice) else env_ids


@requires_model_fields("body_mass", "body_ipos", "body_inertia", "body_iquat", recompute=RecomputeLevel.set_const)
def payload_with_loaded_lanes(env, env_ids, asset_cfg, motion, zero_frac=.65,
                              max_mass=5., offset_xy=.07, height=.14, corner_fraction=.5):
    ids = _ids(env, env_ids)
    loaded = lane_mask(ids, motion.loaded_push_lanes)
    if os.environ.get("STOP_TRAINING") == "1":
        loaded = loaded | lane_mask(ids, motion.transition_lanes[2:])
    for selected, zero, corners in ((ids[~loaded], zero_frac, corner_fraction), (ids[loaded], 0., 1.)):
        if selected.numel():
            rigid_payload_reset(env, selected, asset_cfg=asset_cfg, zero_frac=zero,
                max_mass=max_mass, offset_xy=offset_xy, height=height, corner_fraction=corners)


def reset_push_schedule(env, env_ids, motion):
    ids = _ids(env, env_ids)
    if not hasattr(env, "_motion_push"):
        env._motion_push = dict(
            start=torch.zeros(env.num_envs, dtype=torch.long, device=env.device),
            due_s=torch.zeros(env.num_envs, device=env.device),
            pending=torch.zeros(env.num_envs, dtype=torch.bool, device=env.device),
            count=torch.zeros(env.num_envs, device=env.device),
            cap_at_push=torch.zeros(env.num_envs, device=env.device),
            last_delta=torch.zeros(env.num_envs, device=env.device),
            last_step=torch.full((env.num_envs,), -2, dtype=torch.long, device=env.device),
            total_count=torch.zeros(env.num_envs, device=env.device),
            total_delta=torch.zeros(env.num_envs, device=env.device))
    state = env._motion_push
    state["start"][ids] = env.common_step_counter
    state["due_s"][ids] = sample_push_times(torch.rand(len(ids), device=env.device), motion)
    state["pending"][ids] = lane_mask(ids, motion.loaded_push_lanes)
    state["count"][ids] = 0.
    state["cap_at_push"][ids] = 0.
    state["last_delta"][ids] = 0.
    state["last_step"][ids] = -2


def ordinary_push(env, env_ids, push_func, velocity_range, motion, asset_cfg=None):
    """Retain the original random pushes, except in the dedicated push lanes."""
    ids = _ids(env, env_ids)
    ids = ids[~lane_mask(ids, motion.loaded_push_lanes)]
    kwargs = {} if asset_cfg is None else {"asset_cfg": asset_cfg}
    if ids.numel():
        push_func(env, ids, velocity_range=velocity_range, **kwargs)


def scheduled_loaded_push(env, env_ids, motion, asset_cfg=None):
    """One additive positive world-x velocity impulse per loaded episode.

    Same write path as installed push_by_setting_velocity, with an explicitly
    sampled delta so actual kicks are logged. This is a velocity impulse, not
    an applied force. It runs after rewards and before the next observation.
    """
    if not hasattr(env, "_motion_push"):
        return  # Event manager may inspect terms before the first reset.
    state = env._motion_push
    ids = _ids(env, env_ids)
    age = (env.common_step_counter - state["start"][ids]).float() * env.step_dt
    due = state["pending"][ids] & (age >= state["due_s"][ids])
    ids = ids[due]
    if not ids.numel():
        return
    # The runner resets this origin after smoke verification. Count collection
    # steps since training began, not wall time or summed parallel env steps.
    origin = getattr(env, "_motion_training_start", 0)
    upper = push_ceiling(env.common_step_counter - origin, motion)
    asset = env.scene["robot" if asset_cfg is None else asset_cfg.name]
    velocity = asset.data.root_link_vel_w[ids].clone()
    delta = velocity.new_empty(len(ids)).uniform_(motion.push_start_mps, upper)
    velocity[:, 0] += delta
    asset.write_root_link_velocity_to_sim(velocity, env_ids=ids)
    state["pending"][ids] = False
    state["count"][ids] += 1.
    state["cap_at_push"][ids] = upper
    state["last_delta"][ids] = delta
    state["last_step"][ids] = env.common_step_counter
    state["total_count"][ids] += 1.
    state["total_delta"][ids] += delta
