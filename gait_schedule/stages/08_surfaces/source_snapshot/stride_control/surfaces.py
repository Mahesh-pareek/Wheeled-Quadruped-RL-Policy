"""Mixed surface training based on the team's explicit engineering proxies.

Sand uses terrain_catalog.py's friction/compliance range; it has no granular
sinkage model. Ice is an additional low-friction stress assumption.
"""
import os
import torch
from mjlab.managers.event_manager import requires_model_fields


MIX = [float(x) for x in os.environ["STRIDE_SURF_MIX"].split(":")] if os.environ.get("STRIDE_SURF_MIX") else None
if MIX is not None:
    print(f"[stride] surface mix ice:sand:normal:grass:gravel = {MIX}", flush=True)


@requires_model_fields("geom_friction", "geom_solref", "geom_solimp")
def randomize_surfaces(env, env_ids, asset_cfg):
    if env_ids is None:
        env_ids = torch.arange(env.num_envs, device=env.device)
    env_ids = env_ids.to(device=env.device, dtype=torch.long)
    robot = env.scene[asset_cfg.name]
    ids = robot.indexing.geom_ids[asset_cfg.geom_ids].to(device=env.device, dtype=torch.long)
    # Per-reset surface selection, shared by all four wheel contacts.
    draw = torch.rand(env_ids.numel(), device=env.device)
    u = torch.rand_like(draw)
    if MIX is None:
        ice, sand = draw < .3, (draw >= .3) & (draw < .6)
        mu = torch.where(ice, .05 + .13*u, torch.where(sand, .4 + .25*u, .7 + .3*u))
        rolling = torch.where(ice | sand, torch.full_like(u,.002), .007 + .005*u)
        timeconst = torch.where(sand, .045 + .02*u, torch.full_like(u,.02))
        soft = sand; grass = gravel = torch.zeros_like(sand)
    else:
        # 5 Dec: STRIDE_SURF_MIX=ice:sand:normal:grass:gravel shares. Grass = the evaluation's grass contact (friction 0.55,
        # rolling 0.015, solref 0.035, solimp 0.85/0.95/0.01). Gravel = a contact proxy for its loose-gravel soil model
        # (friction angle 33 deg -> 0.6-0.7, ~1.4 cm sinkage -> soft solref 0.04-0.06 and rolling 0.02-0.035).
        c = torch.tensor(MIX, device=env.device).cumsum(0) / sum(MIX)
        ice = draw < c[0]; sand = (draw >= c[0]) & (draw < c[1]); grass = (draw >= c[2]) & (draw < c[3]); gravel = draw >= c[3]
        mu = torch.where(ice, .05 + .13*u, torch.where(sand, .4 + .25*u, .7 + .3*u))
        mu = torch.where(grass, .50 + .10*u, torch.where(gravel, .60 + .10*u, mu))
        rolling = torch.where(ice | sand, torch.full_like(u,.002), .007 + .005*u)
        rolling = torch.where(grass, .012 + .006*u, torch.where(gravel, .02 + .015*u, rolling))
        timeconst = torch.where(sand, .045 + .02*u, torch.full_like(u,.02))
        timeconst = torch.where(grass, .03 + .01*u, torch.where(gravel, .04 + .02*u, timeconst))
        soft = sand | gravel
    eg, gg = torch.meshgrid(env_ids, ids, indexing="ij")
    env.sim.model.geom_friction[eg,gg,0] = mu[:,None]
    env.sim.model.geom_friction[eg,gg,1] = .02
    env.sim.model.geom_friction[eg,gg,2] = rolling[:,None]
    env.sim.model.geom_solref[eg,gg,0] = timeconst[:,None]
    env.sim.model.geom_solref[eg,gg,1] = 1.0
    for axis, nominal, sft in [(0,.95,.88),(1,.99,.98),(2,.001,.006),(3,.5,.5),(4,2.,2.)]:
        val = torch.where(soft, torch.full_like(u, sft), torch.full_like(u, nominal))
        if MIX is not None:
            val = torch.where(grass, torch.full_like(u, (.85, .95, .01, .5, 2.)[axis]), val)
        env.sim.model.geom_solimp[eg,gg,axis] = val[:,None]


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
