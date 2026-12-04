import torch

LEG_SWAP = (1, 0, 3, 2)
FRAME_MAPS = {
    "command": ([0, 1, 2], [1.0, -1.0, -1.0]),
    "base_ang_vel": ([0, 1, 2], [-1.0, 1.0, -1.0]),
    "projected_gravity": ([0, 1, 2], [1.0, -1.0, 1.0]),
    "pose_commands": ([0, 1, 2], [1.0, 1.0, -1.0]),
}


def joint_map():
    perm = [4 * LEG_SWAP[leg] + j for leg in range(4) for j in range(4)]
    sign = [-1.0 if j == 0 else 1.0 for _ in range(4) for j in range(4)]
    return perm, sign


def _actor_maps(env):
    uenv = getattr(env, "unwrapped", env)
    cached = getattr(uenv, "_mirror_maps", None)
    if cached is not None:
        return cached
    om = uenv.observation_manager
    history = int(getattr(uenv.cfg.observations["actor"], "history_length", None) or 1)
    perm, sign, start = [], [], 0
    for name, dims in zip(om.active_terms["actor"], om.group_obs_term_dim["actor"]):
        width = 1
        for d in dims:
            width *= int(d)
        frame = width // history
        frame_perm, frame_sign = FRAME_MAPS.get(name, joint_map() if frame == 16 else (None, None))
        if frame_perm is None or len(frame_perm) != frame:
            raise ValueError(f"no mirror map for actor term {name} of width {frame}")
        for h in range(history):
            base = start + h * frame
            perm += [base + p for p in frame_perm]
            sign += frame_sign
        start += width
    action_perm, action_sign = joint_map()
    device = uenv.device
    maps = (
        torch.tensor(perm, device=device),
        torch.tensor(sign, device=device),
        torch.tensor(action_perm, device=device),
        torch.tensor(action_sign, device=device),
    )
    uenv._mirror_maps = maps
    return maps


def mirror(env, obs=None, actions=None):
    obs_perm, obs_sign, act_perm, act_sign = _actor_maps(env)
    out_obs = out_actions = None
    if obs is not None:
        flipped = obs.clone()
        flipped["actor"] = obs["actor"][:, obs_perm] * obs_sign
        out_obs = torch.cat([obs, flipped], dim=0)
    if actions is not None:
        out_actions = torch.cat([actions, actions[:, act_perm] * act_sign], dim=0)
    return out_obs, out_actions
