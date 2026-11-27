"""Mixed surface training based on the team's explicit engineering proxies.

Sand uses terrain_catalog.py's friction/compliance range; it has no granular
sinkage model. Ice is an additional low-friction stress assumption.
"""
import os

import torch
from mjlab.managers.event_manager import requires_model_fields


def surface_level():
    """STRIDE_SURF_LEVEL in (0, 1]: phase difficulty of the mixed surfaces, 1 (default) = the full mix."""
    level = float(os.environ.get("STRIDE_SURF_LEVEL", "1"))
    if not 0.25 <= level <= 1:  # below 0.25 the rough bump range collapses to one 5 mm step
        raise ValueError("STRIDE_SURF_LEVEL must be between 0.25 and 1")
    return level


@requires_model_fields("geom_friction", "geom_solref", "geom_solimp")
def randomize_surfaces(env, env_ids, asset_cfg):
    if env_ids is None:
        env_ids = torch.arange(env.num_envs, device=env.device)
    env_ids = env_ids.to(device=env.device, dtype=torch.long)
    robot = env.scene[asset_cfg.name]
    ids = robot.indexing.geom_ids[asset_cfg.geom_ids].to(device=env.device, dtype=torch.long)
    # Per-reset surface selection, shared by all four wheel contacts.
    draw = torch.rand(env_ids.numel(), device=env.device)
    level = surface_level()  # fewer and grippier ice/sand draws at low level
    ice, sand = draw < .3*level, (draw >= .3*level) & (draw < .6*level)
    u = torch.rand_like(draw)
    mu = torch.where(ice, .05 + .25*(1 - level) + .13*u, torch.where(sand, .4 + .25*u, .7 + .3*u))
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


if __name__ == "__main__":  # self-check: python -m iterations.stride_control.surfaces
    from types import SimpleNamespace as NS
    for level, floor in ((1.0, .05), (.4, .2)):
        os.environ["STRIDE_SURF_LEVEL"] = str(level)
        model = NS(geom_friction=torch.zeros(4000, 4, 3), geom_solref=torch.zeros(4000, 4, 2), geom_solimp=torch.zeros(4000, 4, 5))
        robot = NS(indexing=NS(geom_ids=torch.arange(4)))
        env = NS(num_envs=4000, device="cpu", scene={"robot": robot}, sim=NS(model=model))
        randomize_surfaces(env, None, NS(name="robot", geom_ids=slice(None)))
        mu = model.geom_friction[:, 0, 0]
        assert mu.min() >= floor and abs((mu < .4).float().mean() - .3*level) < .03, (level, mu.min())
    print("surfaces ok")
