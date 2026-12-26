"""(Copied 4 Dec from pc-e's capped Stride tree, wheelcap34_v1_2143_03dec/trees/stride, unchanged.)
Wheel-speed cap for the stage-20 fine-tune (3 Dec). Off unless XTWC_TARGET or XTWC_MOTOR_MAX is set.

  XTWC_MOTOR_MAX  the speed a free-spinning wheel reaches [rad/s] (e.g. 34). Changes the wheel MOTOR MODEL: the DC
                  curve's zero-torque speed (velocity_limit) is solved so that
                      saturation * (1 - W / v_nl) = frictionloss + joint_damping * W      at W = XTWC_MOTOR_MAX,
                  with the model's own frictionloss 0.2 and joint damping (dhav1w_constants.py). 34 gives v_nl 37.64
                  (was 45, free-spin max 40). The MJCF joint damping is left as it is.
  XTWC_TARGET     velocity-target clip of the four wheel actions [rad/s] (also written into deploy.yaml)   e.g. 33
  XTWC_W          weight (negative) of wheel_near_cap                                                      e.g. -0.5
  XTWC_MAX        the limit itself [rad/s]                                                                 34
  XTWC_START      where the shoulder starts [rad/s]                                                        32
  XTWC_W2         weight (negative) of wheel_over_limit: ((|w| - XTWC_MAX) / 2)^2 above the limit, summed over wheels   e.g. -10
  XTWC_SURFACES   'failed': wheel surfaces drawn from the terrains PR 52 and round 1 failed on (marble mu 0.2-0.3, wet patches
                  alternating 0.65 / 0.38 every ~1 s, soft grass with rolling resistance, plain floor)

The clip bounds what is commanded; the motor model bounds what the motor can drive. The measured speed can still
pass the limit when the ground or an airborne swing drives the wheel; CaT (XT15_CONSTRAINTS=wheel_speed) and the
shoulder act on that.
"""
import dataclasses
import os

import torch

E = os.environ.get
TARGET = float(E("XTWC_TARGET", "0"))
MOTOR_MAX = float(E("XTWC_MOTOR_MAX", "0"))
MAX = float(E("XTWC_MAX", "34"))
START = float(E("XTWC_START", "32"))
W = float(E("XTWC_W", "0"))
W2 = float(E("XTWC_W2", "0"))
SURF = E("XTWC_SURFACES", "")
# rounds 3.2 / 4 (4 Dec), all off unless set:
SLIP_W = float(E("XTWC_SLIP_W", "0"))          # weight (negative) of wheel_sweep: a loaded wheel's hub moving faster than the cap can roll
TERRAIN = E("XTWC_TERRAIN", "")                # "failed": add the shapes the evaluations failed on (curb/roots, tussock, slopes)
SELF_SCALE = float(E("XTWC_SELF_SCALE", "1"))   # round 4.1: multiplies every self-collision / clearance penalty
MANEUVER = E("XTWC_MANEUVER", "0") == "1"      # lane changes and full stops from speed, more often than the command sampler gives them
PATCH = E("XTWC_PATCH", "1") == "1"                       # wet patches alternate within an episode (interval event)
PATCH_S = tuple(float(x) for x in E("XTWC_PATCH_S", "0.5:1.2").split(":"))

FRICTIONLOSS = 0.2        # dhav1w_constants.WHEEL_JOINT_FRICTIONLOSS
SATURATION = 14.0         # dhav1w_constants.WHEEL_SATURATION_EFFORT
JOINT_DAMPING = (SATURATION * (1.0 - 40.0 / 45.0) - FRICTIONLOSS) / 40.0   # dhav1w_constants.WHEEL_JOINT_DAMPING


def no_load_speed(free_spin_max: float) -> float:
    """Zero-torque speed of the DC curve whose free-spin balance is free_spin_max."""
    return SATURATION * free_spin_max / (SATURATION - FRICTIONLOSS - JOINT_DAMPING * free_spin_max)


def wheel_near_cap(env, start: float = START, limit: float = MAX):
    """Sum over 4 wheels of clamp((|w| - start) / (limit - start), 0, 4)^2."""
    robot = env.scene["robot"]
    ids = getattr(env, "_xtwc_ids", None)
    if ids is None:
        found, _ = robot.find_joints(".*_wheel_joint")
        ids = env._xtwc_ids = torch.as_tensor(found, device=env.device)
    x = ((robot.data.joint_vel[:, ids].abs() - start) / (limit - start)).clamp(0.0, 4.0)
    return x.square().sum(dim=1)


def wheel_over_limit(env, limit: float = MAX, width: float = 2.0):
    """Sum over 4 wheels of clamp((|w| - limit) / width, 0, 4)^2: zero up to the limit, steep beyond it."""
    robot = env.scene["robot"]
    ids = getattr(env, "_xtwc_ids", None)
    if ids is None:
        found, _ = robot.find_joints(".*_wheel_joint")
        ids = env._xtwc_ids = torch.as_tensor(found, device=env.device)
    return ((robot.data.joint_vel[:, ids].abs() - limit) / width).clamp(0.0, 4.0).square().sum(dim=1)


def _surface_values(cls, hi, u, v):
    """Per-env (mu, rolling, solref time constant, soft flag) from the surface class: 0 marble, 1 wet patches, 2 grass, 3 plain."""
    mu4 = torch.where(hi, 0.75 + 0.15 * u, 0.3 + 0.1 * u)      # grip drop
    mu = torch.where(cls == 4, mu4, torch.where(cls == 0, 0.2 + 0.1 * u,
         torch.where(cls == 1, torch.where(hi, 0.6 + 0.1 * u, 0.33 + 0.1 * u),
         torch.where(cls == 2, 0.55 + 0.15 * u, 0.7 + 0.5 * u))))
    rolling = torch.where(cls == 2, 0.008 + 0.008 * v, torch.where(cls == 3, 0.007 + 0.005 * v, torch.full_like(u, 0.002)))
    tc = torch.where(cls == 0, torch.full_like(u, 0.025),
         torch.where(cls == 1, torch.where(hi, torch.full_like(u, 0.035), torch.full_like(u, 0.04)),
         torch.where(cls == 2, 0.03 + 0.01 * v, torch.full_like(u, 0.02))))
    return mu, rolling, tc, cls == 2


def _failed_surfaces_event():
    from mjlab.managers.event_manager import requires_model_fields

    @requires_model_fields("geom_friction", "geom_solref", "geom_solimp")
    def failed_surfaces(env, env_ids, asset_cfg, reset: bool = True):
        """Reset: draw each env's surface class (25 % each). Interval (reset=False): wet-patch envs switch between the two
        patch types (60 % of the time the 0.65 one, like the scene's 9 m / 6 m patches)."""
        if env_ids is None:
            env_ids = torch.arange(env.num_envs, device=env.device)
        env_ids = env_ids.to(device=env.device, dtype=torch.long)
        if not hasattr(env, "_xtwc_cls"):
            env._xtwc_cls = torch.full((env.num_envs,), 3, dtype=torch.long, device=env.device)
            env._xtwc_hi = torch.ones(env.num_envs, dtype=torch.bool, device=env.device)
        n = env_ids.numel()
        if n == 0:
            return
        if reset:
            if SURF == "failed2":      # marble 0.25, wet 0.15, grass 0.20, plain 0.25, grip drop 0.15 (class 4)
                weights = torch.tensor([0.25, 0.15, 0.20, 0.25, 0.15], device=env.device)
                env._xtwc_cls[env_ids] = torch.multinomial(weights, n, replacement=True)
            else:
                env._xtwc_cls[env_ids] = torch.randint(0, 4, (n,), device=env.device)
            env._xtwc_hi[env_ids] = (torch.rand(n, device=env.device) < 0.6) | (env._xtwc_cls[env_ids] == 4)
        else:
            cls_now = env._xtwc_cls[env_ids]
            drop = env_ids[(cls_now == 4) & env._xtwc_hi[env_ids] & (torch.rand(env_ids.numel(), device=env.device) < 0.2)]
            wet = env_ids[cls_now == 1]
            env._xtwc_hi[wet] = torch.rand(wet.numel(), device=env.device) < 0.6
            env._xtwc_hi[drop] = False
            env_ids = torch.cat([wet, drop])
            n = env_ids.numel()
            if n == 0:
                return
        cls, hi = env._xtwc_cls[env_ids], env._xtwc_hi[env_ids]
        u, v = torch.rand(n, device=env.device), torch.rand(n, device=env.device)
        mu, rolling, tc, soft = _surface_values(cls, hi, u, v)
        robot = env.scene[asset_cfg.name]
        gids = robot.indexing.geom_ids[asset_cfg.geom_ids].to(device=env.device, dtype=torch.long)
        eg, gg = torch.meshgrid(env_ids, gids, indexing="ij")
        env.sim.model.geom_friction[eg, gg, 0] = mu[:, None]
        env.sim.model.geom_friction[eg, gg, 1] = 0.02
        env.sim.model.geom_friction[eg, gg, 2] = rolling[:, None]
        env.sim.model.geom_solref[eg, gg, 0] = tc[:, None]
        env.sim.model.geom_solref[eg, gg, 1] = 1.0
        for axis, nominal, softv in [(0, 0.95, 0.92), (1, 0.99, 0.99), (2, 0.001, 0.003), (3, 0.5, 0.5), (4, 2.0, 2.0)]:
            env.sim.model.geom_solimp[eg, gg, axis] = torch.where(soft, torch.full_like(mu, softv), torch.full_like(mu, nominal))[:, None]
    return failed_surfaces


def wheel_sweep(env, limit: float = MAX - 1.0, radius: float = 0.086, sensor_name: str = "wheels_ground_contact"):
    """Sum over loaded wheels of clamp((hub ground speed - limit*radius) / (limit*radius), 0, 2)^2. A wheel in contact whose
    hub travels faster than the cap can roll must spin past the cap or skid; the legs have to sweep back (and retract
    before touchdown) to avoid it."""
    robot = env.scene["robot"]
    ids = getattr(env, "_xtwc_geoms", None)
    if ids is None:
        found, _ = robot.find_geoms(tuple(f"{leg}_wheel_collision" for leg in ("FL", "FR", "RL", "RR")), preserve_order=True)
        ids = env._xtwc_geoms = torch.as_tensor(found, device=env.device)
    v = torch.linalg.vector_norm(robot.data.geom_lin_vel_w[:, ids, :2], dim=-1)
    contact = env.scene[sensor_name].data.found.reshape(env.num_envs, -1)[:, :4] > 0
    free = limit * radius
    return (((v - free) / free).clamp(0.0, 2.0).square() * contact).sum(dim=1)


def maneuvers(env, env_ids, p_lane: float = 0.12, p_stop: float = 0.07, vmin: float = 4.0):
    """Interval event (1 s): at forward commands >= vmin start a lane change (+0.5 rad/s one second, -0.5 the next, then
    straight) or a full stop, like the evaluation's lane_change_7 and full_stop cases."""
    term = env.command_manager.get_term("twist")
    cmd = term.vel_command_b
    if not hasattr(env, "_xtwc_phase"):
        env._xtwc_phase = torch.zeros(env.num_envs, dtype=torch.long, device=env.device)
        env._xtwc_sign = torch.ones(env.num_envs, device=env.device)
    if env_ids is None:
        env_ids = torch.arange(env.num_envs, device=env.device)
    ids = env_ids.to(env.device).long()
    ph = env._xtwc_phase[ids].clone()
    two = ids[ph == 1]
    cmd[two, 2] = -0.5 * env._xtwc_sign[two]
    done = ids[ph == 2]
    cmd[done, 2] = 0.0
    env._xtwc_phase[two] = 2
    env._xtwc_phase[done] = 0
    idle = ids[(ph == 0) & (cmd[ids, 0] >= vmin)]
    r = torch.rand(len(idle), device=env.device)
    lane, stop = idle[r < p_lane], idle[(r >= p_lane) & (r < p_lane + p_stop)]
    env._xtwc_sign[lane] = torch.where(torch.rand(len(lane), device=env.device) < 0.5, 1.0, -1.0)
    cmd[lane, 2] = 0.5 * env._xtwc_sign[lane]
    cmd[lane, 1] = 0.0
    env._xtwc_phase[lane] = 1
    cmd[stop] = 0.0
    for t in ("is_heading_env", "is_standing_env"):
        flag = getattr(term, t, None)
        if isinstance(flag, torch.Tensor) and flag.dtype == torch.bool:
            flag[lane] = False
    if hasattr(term, "time_left"):
        hold = torch.cat([lane, two, stop])
        term.time_left[hold] = torch.clamp(term.time_left[hold], min=2.5)


def _failed_terrain(cfg):
    """Keep the tree's flat tile (and its name: the sprint lanes look it up) and add the failed shapes."""
    from mjlab.terrains import (BoxFlatTerrainCfg, BoxRandomSpreadTerrainCfg, HfDiscreteObstaclesTerrainCfg,
                                HfPyramidSlopedTerrainCfg, HfRandomUniformTerrainCfg, TerrainGeneratorCfg)
    terrain = cfg.scene.terrain
    gen = terrain.terrain_generator
    if terrain.terrain_type != "generator" or gen is None:
        terrain.terrain_type = "generator"
        gen = terrain.terrain_generator = TerrainGeneratorCfg(seed=7610, size=(16.0, 16.0), border_width=80.0, num_rows=5, num_cols=8,
                                                              curriculum=False, difficulty_range=(0.0, 1.0), sub_terrains={})
    subs = dict(gen.sub_terrains)
    flat = subs.get("flat") or BoxFlatTerrainCfg()
    new = {"flat": dataclasses.replace(flat, proportion=0.35),
           "rough_small": HfRandomUniformTerrainCfg(proportion=0.15, noise_range=(0.005, 0.025), noise_step=0.005, downsampled_scale=0.2, horizontal_scale=0.2),
           "tussock": HfRandomUniformTerrainCfg(proportion=0.15, noise_range=(0.01, 0.06), noise_step=0.005, downsampled_scale=0.4, horizontal_scale=0.2),
           "roots_curbs": HfDiscreteObstaclesTerrainCfg(proportion=0.2, obstacle_width_range=(0.15, 0.6), obstacle_height_range=(0.02, 0.09),
                                                        num_obstacles=40, platform_width=2.0, horizontal_scale=0.1),
           "slopes": HfPyramidSlopedTerrainCfg(proportion=0.15, slope_range=(0.0, 0.1), platform_width=2.0, horizontal_scale=0.2)}
    gen.sub_terrains = new
    print(f"[wheel_cap] failed-terrain shapes: {', '.join(f'{k} {v.proportion}' for k, v in new.items())}", flush=True)


def _motor(cfg):
    vnl = no_load_speed(MOTOR_MAX)
    ent = cfg.scene.entities["robot"]
    ent.articulation = dataclasses.replace(ent.articulation, actuators=tuple(
        dataclasses.replace(a, velocity_limit=vnl) if any("wheel" in e for e in a.target_names_expr) else a
        for a in ent.articulation.actuators))
    try:        # the motor-limit penalties read the same constant (gallop tree)
        from iterations import motor_limits
        t = motor_limits._TYPES["wheel"]
        motor_limits._TYPES["wheel"] = (t[0], t[1], t[2], t[3], vnl)
    except Exception:
        pass
    print(f"[wheel_cap] motor model: wheel zero-torque speed {vnl:.2f} rad/s (free-spin max {MOTOR_MAX} rad/s; was 45 / 40)", flush=True)


def apply(cfg, play: bool = False):
    if MOTOR_MAX > 0:
        _motor(cfg)
    if TERRAIN == "failed" and not play:
        _failed_terrain(cfg)
    if MANEUVER and not play:
        from mjlab.managers import EventTermCfg
        cfg.events["xtwc_maneuvers"] = EventTermCfg(func=maneuvers, mode="interval", interval_range_s=(1.0, 1.0), params={})
        print("[wheel_cap] lane changes (12 % per second) and full stops (7 %) at commands >= 4 m/s", flush=True)
    if SELF_SCALE != 1.0 and not play:
        import re
        hit = {}
        for name, term in cfg.rewards.items():
            if term.weight < 0 and re.search(r"self|collision|clearance|gap_violation", name):
                term.weight = term.weight * SELF_SCALE
                hit[name] = round(float(term.weight), 3)
        if not hit:
            raise RuntimeError("[wheel_cap] XTWC_SELF_SCALE set but no self-collision / clearance penalty found")
        print(f"[wheel_cap] self-collision / clearance penalties x{SELF_SCALE}: {hit}", flush=True)
    if SLIP_W != 0 and not play:
        from mjlab.managers.reward_manager import RewardTermCfg
        cfg.rewards["wheel_sweep"] = RewardTermCfg(func=wheel_sweep, weight=SLIP_W, params={})
        print(f"[wheel_cap] wheel_sweep weight {SLIP_W}", flush=True)
    if SURF in ("failed", "failed2") and not play:
        from mjlab.managers import EventTermCfg, SceneEntityCfg
        func = _failed_surfaces_event()
        wheels = SceneEntityCfg("robot", geom_names=tuple(f"{leg}_wheel_collision" for leg in ("FL", "FR", "RL", "RR")))
        for k in ("foot_friction", "rolling_friction", "low_grip", "surface_reset"):
            cfg.events.pop(k, None)
        cfg.events["xtwc_surface_reset"] = EventTermCfg(func=func, mode="reset", params={"asset_cfg": wheels, "reset": True})
        if PATCH:
            cfg.events["xtwc_surface_patch"] = EventTermCfg(func=func, mode="interval", interval_range_s=PATCH_S,
                                                            params={"asset_cfg": wheels, "reset": False})
        print(f"[wheel_cap] surfaces {SURF}: " + ("marble 25, wet 15, grass 20, plain 25, grip drop 15 %" if SURF == "failed2" else "marble / wet / grass / plain 25 % each"), flush=True)
    if TARGET <= 0:
        return cfg
    names = [n for n in cfg.actions if n.startswith("Vel_")]
    if len(names) != 4:
        raise RuntimeError(f"[wheel_cap] expected 4 wheel velocity actions, found {names}")
    for n in names:
        cfg.actions[n].clip = {".*_wheel_joint": (-TARGET, TARGET)}
    if W != 0 and not play:
        from mjlab.managers.reward_manager import RewardTermCfg
        cfg.rewards["wheel_near_cap"] = RewardTermCfg(func=wheel_near_cap, weight=W, params={})
    if W2 != 0 and not play:
        from mjlab.managers.reward_manager import RewardTermCfg
        cfg.rewards["wheel_over_limit"] = RewardTermCfg(func=wheel_over_limit, weight=W2, params={})
    print(f"[wheel_cap] target clip +-{TARGET} rad/s, limit {MAX}, shoulder from {START}, weight {W}, over-limit weight {W2}", flush=True)
    return cfg
