"""Mixed surface training based on the team's explicit engineering proxies.

Sand uses terrain_catalog.py's friction/compliance range; it has no granular
sinkage model. Ice is an additional low-friction stress assumption.
"""
import torch
from mjlab.managers.event_manager import requires_model_fields


@requires_model_fields("geom_friction", "geom_solref", "geom_solimp")
def randomize_surfaces(env, env_ids, asset_cfg):
    if env_ids is None:
        env_ids = torch.arange(env.num_envs, device=env.device)
    env_ids = env_ids.to(device=env.device, dtype=torch.long)
    robot = env.scene[asset_cfg.name]
    ids = robot.indexing.geom_ids[asset_cfg.geom_ids].to(device=env.device, dtype=torch.long)
    # Per-reset surface selection, shared by all four wheel contacts.
    draw = torch.rand(env_ids.numel(), device=env.device)
    ice, sand = draw < .3, (draw >= .3) & (draw < .6)
    u = torch.rand_like(draw)
    mu = torch.where(ice, .05 + .13*u, torch.where(sand, .4 + .25*u, .7 + .3*u))
    rolling = torch.where(ice | sand, torch.full_like(u,.002), .007 + .005*u)
    timeconst = torch.where(sand, .045 + .02*u, torch.full_like(u,.02))
    eg, gg = torch.meshgrid(env_ids, ids, indexing="ij")
    env.sim.model.geom_friction[eg,gg,0] = mu[:,None]
    env.sim.model.geom_friction[eg,gg,1] = .02
    env.sim.model.geom_friction[eg,gg,2] = rolling[:,None]
    env.sim.model.geom_solref[eg,gg,0] = timeconst[:,None]
    env.sim.model.geom_solref[eg,gg,1] = 1.0
    for axis, nominal, soft in [(0,.95,.88),(1,.99,.98),(2,.001,.006),(3,.5,.5),(4,2.,2.)]:
        env.sim.model.geom_solimp[eg,gg,axis] = torch.where(sand, soft, nominal)[:,None]


def strict_self_contact(env, sensor_name):
    data = env.scene[sensor_name].data
    result = (data.found > 0).any(dim=-1)
    # Catch contacts that resolve between policy ticks; no 1 N grace threshold.
    if data.force_history is not None:
        result = result | (data.force_history.abs().sum(dim=-1) > 0).any(dim=-1).any(dim=-1)
    return result


def self_contact_penalty(env):
    contacts = torch.zeros(env.num_envs, device=env.device, dtype=torch.bool)
    for i in range(4):
        contacts = contacts | strict_self_contact(env, f"stride_self_{i}")
    return contacts.float()
