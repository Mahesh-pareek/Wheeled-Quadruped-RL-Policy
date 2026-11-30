"""Ground materials for training (STAB_SURFACES): grass, mud, sand, gravel and the rest.

Each value is copied from the back-tester's own tune scenes (xterra_loco/mjlab/assets/dhav1w/xmls/scene_surface_*.xml;
the same numbers in every seed of a material), so training and the surface tests use one physics model per material.
Holdout scenes (scene_adv_*_holdout, scene_competition_*_holdout, scene_terrain_uneven_holdout) are not read: they
stay test-only. The soft-ground scenes (scene_soft_*: deformed height fields with sinkage) are test-only too; mud and
sand here are their friction and contact-softness proxies, as in the surface scenes.

The material is written to the four wheel collision geoms. They have contact priority 1 in dhav1w.xml, so their
friction, solref and solimp decide every wheel-ground contact (the same mechanism as the stage's foot_friction and
low_grip events and Stride's surfaces.py).
"""
import torch
from mjlab.managers.event_manager import requires_model_fields

#            name        slide  torsion rolling  solref t  solimp (dmin, dmax, width)
MATERIALS = [
    ("pavement",   0.90, 0.02, 0.010, 0.020, (0.95, 0.99, 0.001)),
    ("wood",       0.75, 0.02, 0.010, 0.025, (0.94, 0.99, 0.002)),
    ("dirt",       0.72, 0.02, 0.013, 0.030, (0.93, 0.99, 0.002)),
    ("grass",      0.65, 0.02, 0.015, 0.035, (0.92, 0.99, 0.003)),
    ("gravel",     0.58, 0.02, 0.018, 0.030, (0.93, 0.99, 0.002)),
    ("sand",       0.52, 0.02, 0.025, 0.055, (0.88, 0.98, 0.006)),
    ("wet_grass",  0.38, 0.02, 0.015, 0.040, (0.90, 0.98, 0.004)),
    ("mud",        0.34, 0.02, 0.030, 0.075, (0.86, 0.97, 0.008)),
    ("wet_marble", 0.25, 0.02, 0.010, 0.025, (0.95, 0.99, 0.001)),
]
NAMES = [m[0] for m in MATERIALS]
WHEELS = ("FL_wheel_collision", "FR_wheel_collision", "RL_wheel_collision", "RR_wheel_collision")


def _table(device):
    t = torch.tensor([[m[1], m[2], m[3], m[4], *m[5]] for m in MATERIALS], device=device, dtype=torch.float32)
    return t   # (M, 7): slide, torsion, rolling, timeconst, dmin, dmax, width


@requires_model_fields("geom_friction", "geom_solref", "geom_solimp")
def randomize_material(env, env_ids, share: float, jitter: float = 0.1):
    """Reset event. A share of the resetting envs gets one material (uniform over MATERIALS, slide friction jittered
    by +-jitter relative); its index is kept in env._stab_material (-1 = the stage's own draw) for the RMA facts."""
    from mjlab.managers import SceneEntityCfg
    if env_ids is None:
        env_ids = torch.arange(env.num_envs, device=env.device)
    env_ids = env_ids.to(device=env.device, dtype=torch.long)
    if not hasattr(env, "_stab_material"):
        env._stab_material = torch.full((env.num_envs,), -1, device=env.device, dtype=torch.long)
    pick = torch.rand(env_ids.numel(), device=env.device) < share
    ids = env_ids[pick]
    env._stab_material[env_ids[~pick]] = -1
    if ids.numel() == 0:
        return
    cfg = SceneEntityCfg("robot", geom_names=WHEELS)
    cfg.resolve(env.scene)
    robot = env.scene["robot"]
    geoms = robot.indexing.geom_ids[cfg.geom_ids].to(device=env.device, dtype=torch.long)
    table = _table(env.device)
    m = torch.randint(0, len(MATERIALS), (ids.numel(),), device=env.device)
    env._stab_material[ids] = m
    row = table[m]
    slide = row[:, 0] * (1.0 + jitter * (2.0 * torch.rand_like(row[:, 0]) - 1.0))
    eg, gg = torch.meshgrid(ids, geoms, indexing="ij")
    model = env.sim.model
    model.geom_friction[eg, gg, 0] = slide[:, None]
    model.geom_friction[eg, gg, 1] = row[:, 1:2]
    model.geom_friction[eg, gg, 2] = row[:, 2:3]
    model.geom_solref[eg, gg, 0] = row[:, 3:4]
    model.geom_solref[eg, gg, 1] = 1.0
    for axis in range(3):
        model.geom_solimp[eg, gg, axis] = row[:, 4 + axis:5 + axis]
