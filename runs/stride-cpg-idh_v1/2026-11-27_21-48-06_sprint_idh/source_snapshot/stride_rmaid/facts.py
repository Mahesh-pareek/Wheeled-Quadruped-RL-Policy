"""RMA's environment facts e: what PR #14 already randomises, read from the simulator.

    index   fact                                          source in PR #14            scale
    0       payload mass added to the trunk [kg]          payload_reset / rigid box    /5
    1-3     trunk centre-of-mass shift x, y, z [m]        payload_reset / rigid box    x10
    4-7     wheel sliding friction, FL FR RL RR           foot_friction / surfaces     as is
    8-11    wheel rolling friction [m]                    rolling_friction / surfaces  x100
    12-15   wheel contact time constant [s] (sand = soft) surfaces (solref)            x50
    16-19   ground height under each wheel minus the      rough / bump terrain         x10
            mean of the four [m] (0 on flat ground)

Not included: action delay. PR #14 resamples the lag every control step
(``delay_update_period = 0``), so it is not a lasting property of the world that
the robot could adapt to. Motor strength and PD gains are not randomised in
PR #14 (adding them is in LATER.md).

Everything here is simulator truth: it feeds only the encoder mu during
training and never reaches the deployed policy.
"""
import torch

WHEELS = ("FL", "FR", "RL", "RR")
WHEEL_GEOMS = tuple(f"{w}_wheel_collision" for w in WHEELS)
E_DIM = 20
TERRAIN_SENSOR = "rmaid_wheel_terrain"


def _model_field(env, name):
    field = getattr(env.sim.model, name)
    if field.dim() >= 2 and field.shape[0] == env.num_envs:
        return field
    return field.unsqueeze(0).expand(env.num_envs, *field.shape)


def _cache(env):
    cache = getattr(env, "_rmaid_facts", None)
    if cache is not None:
        return cache
    robot = env.scene["robot"]
    trunk, _ = robot.find_bodies(["base"], preserve_order=True)
    geoms, _ = robot.find_geoms(list(WHEEL_GEOMS), preserve_order=True)
    model = env.sim.mj_model
    trunk_global = int(robot.indexing.body_ids[trunk[0]])
    cache = dict(
        trunk=trunk_global,
        geoms=torch.tensor([int(robot.indexing.geom_ids[g]) for g in geoms], device=env.device),
        mass0=float(model.body_mass[trunk_global]),
        ipos0=torch.tensor(model.body_ipos[trunk_global], device=env.device, dtype=torch.float32),
    )
    env._rmaid_facts = cache
    return cache


def env_facts(env):
    """(num_envs, 20) scaled env facts; see the module table."""
    c = _cache(env)
    mass = _model_field(env, "body_mass")[:, c["trunk"]]
    ipos = _model_field(env, "body_ipos")[:, c["trunk"]]
    friction = _model_field(env, "geom_friction")[:, c["geoms"]]
    solref = _model_field(env, "geom_solref")[:, c["geoms"]]
    payload = torch.cat([((mass - c["mass0"]) / 5.0).unsqueeze(1), (ipos - c["ipos0"]) * 10.0], dim=1)
    terrain = torch.zeros(env.num_envs, 4, device=env.device)
    if TERRAIN_SENSOR in env.scene.sensors:
        data = env.scene[TERRAIN_SENSOR].data
        ground = data.frame_pos_w[:, :, 2] - data.heights          # (B, 4) terrain z under each axle
        terrain = (ground - ground.mean(dim=1, keepdim=True)) * 10.0
    facts = torch.cat([payload, friction[:, :, 0], friction[:, :, 2] * 100.0,
                       solref[:, :, 0] * 50.0, terrain], dim=1)
    return facts.float().clamp(-20.0, 20.0)


def id_target_placeholder(env):
    """(num_envs, 16) zeros. The runner writes the measured torques of each
    transition into this slot of the rollout storage after the env step."""
    return torch.zeros(env.num_envs, 16, device=env.device)
