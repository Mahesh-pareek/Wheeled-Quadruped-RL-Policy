"""Environment side of the stability arms: augment_env(cfg) edits a task's env cfg in place and returns it.

With no STAB_* knob set it returns the cfg untouched. The actor and critic observation groups are never changed, so
every exported network keeps its input and output shape. Extra observation groups (stab_est, stab_facts, stab_cost)
are zero placeholders that only give the rollout storage a slot; the runner (learner.py) writes the real targets
into them after each step, the same way idh.py stores its torque targets.
"""
import dataclasses

import torch

from . import knobs as K
from .surfaces import randomize_material

LEGS = ("FL", "FR", "RL", "RR")
EST_DIM = 4       # body velocity (3, base frame) + body height over the wheel centres (1)
FACT_NAMES = ("wheel_slide", "wheel_rolling", "contact_timeconst", "base_mass", "com_x", "com_y")
FACT_DIM = len(FACT_NAMES)


def kim_rules():
    out = []
    for item in filter(None, K.KIM_RULES.split(",")):
        name, lim = item.split(":")
        out.append((name, lim))      # float string, or "a<x>": x times the first measured value (learner.py)
    return out


def kim_stored():
    """Kim constraints whose per-step cost is stored in the rollout (sym is computed in the loss)."""
    return [r for r in kim_rules() if r[0] != "sym"]


# ------------------------------------------------------------------ reward terms (new)
def _robot(env):
    return env.scene["robot"]


def leg_power(env):
    r = _robot(env).data
    p = (r.qfrc_actuator * r.joint_vel).abs()
    legs = [i for i in range(p.shape[1]) if i % 4 != 3]
    return p[:, legs].sum(-1) / 100.0


def wheel_power(env):
    r = _robot(env).data
    return (r.qfrc_actuator * r.joint_vel).abs()[:, 3::4].sum(-1) / 100.0


def quat_rotate_inverse(q, v):
    """Rotate world vectors v (N, B, 3) into the frame of unit quaternions q (N, 4, w x y z)."""
    w, xyz = q[:, None, :1], q[:, None, 1:]
    t = 2.0 * torch.cross(xyz.expand_as(v), v, dim=-1)
    return v - w * t + torch.cross(xyz.expand_as(v), t, dim=-1)


def wheels_in_base(env):
    robot = _robot(env)
    ids = getattr(env, "_stab_wheel_bodies", None)
    if ids is None:
        ids, _ = robot.find_bodies([f"{l}_wheel" for l in LEGS], preserve_order=True)
        ids = env._stab_wheel_bodies = torch.as_tensor(ids, device=env.device)
    d = robot.data
    rel = d.body_link_pos_w[:, ids] - d.root_link_pos_w[:, None]
    return quat_rotate_inverse(d.root_link_quat_w, rel)       # (N, 4, 3)


def stance_width(env, target_y):
    y = wheels_in_base(env)[..., 1].abs()
    return (y - target_y).square().sum(-1)


def _forward_command(env):
    cm = env.command_manager
    for name in ("twist", "base_velocity"):
        try:
            return cm.get_command(name)[:, 0]
        except Exception:   # noqa: BLE001 - task-specific command names
            continue
    return cm.get_command(list(cm.active_terms)[0])[:, 0]


def raibert_front(env, hip_x, d0, k):
    x = wheels_in_base(env)[:, :2, 0]                         # FL, FR
    target = hip_x + d0 + k * _forward_command(env).clamp(min=0.0)
    return torch.relu(target[:, None] - x).square().sum(-1)


def flat_tilt(env):
    g = _robot(env).data.projected_gravity_b
    return g[:, 0].square() + g[:, 1].square()


def zeros_like_group(dim):
    def f(env):
        return torch.zeros(env.num_envs, dim, device=env.device)
    f.__name__ = f"stab_slot_{dim}"
    return f


# ------------------------------------------------------------------ terrain
def terrain_mix(cfg):
    import mjlab.terrains.heightfield_terrains as hf
    import mjlab.terrains.primitive_terrains as pr
    from mjlab.terrains.terrain_generator import TerrainGeneratorCfg
    terrain = cfg.scene.terrain
    gen = terrain.terrain_generator
    if gen is None:
        # Stride's task trains on a plane. Give it the gallop chain's generator (24 m tiles, 10 x 10, flat + its
        # random-rough settings) before the mix below. Stride has no terrain-level curriculum term, so robots start on
        # every difficulty row (max_init_terrain_level = last row) instead of climbing them.
        gen = TerrainGeneratorCfg(seed=42, curriculum=True, size=(24.0, 24.0), border_width=50.0, border_height=1.0,
                                  num_rows=10, num_cols=10, color_scheme="height", sub_terrains={
                                      "flat": pr.BoxFlatTerrainCfg(proportion=0.5, size=(24.0, 24.0)),
                                      "random_rough": hf.HfRandomUniformTerrainCfg(
                                          proportion=0.5, size=(24.0, 24.0), noise_range=(0.005, 0.1), noise_step=0.005,
                                          downsampled_scale=0.2, horizontal_scale=0.2, vertical_scale=0.005)})
        terrain.terrain_type = "generator"
        terrain.terrain_generator = gen
        terrain.max_init_terrain_level = gen.num_rows - 1
        print("[stab] STAB_TERRAIN: the task trained on a plane; added a terrain generator", flush=True)
    size = tuple(gen.size)
    old = dict(gen.sub_terrains)
    kept = {k: v for k, v in old.items() if k not in ("flat", "random_rough")}   # e.g. hard_conditions' decks
    kept_share = sum(v.proportion for v in kept.values())
    # Heightfields and box pyramids only: a box grid at 0.45-1 m cells is thousands of geoms per 24 m tile and ran the
    # model compile out of memory (local check, 30 Nov). The rough, Perlin and obstacle tiles cover broken ground.
    mix = {
        "flat": (0.15, old.get("flat")),
        "random_rough": (0.20, old.get("random_rough")),
        "slope_up": (0.075, hf.HfPyramidSlopedTerrainCfg(slope_range=(0.0, 0.36), platform_width=2.0, inverted=False)),
        "slope_down": (0.075, hf.HfPyramidSlopedTerrainCfg(slope_range=(0.0, 0.36), platform_width=2.0, inverted=True)),
        "waves": (0.10, hf.HfWaveTerrainCfg(amplitude_range=(0.02, 0.15), num_waves=4)),
        "perlin": (0.15, hf.HfPerlinNoiseTerrainCfg(height_range=(0.0, 0.12))),
        "stairs_up": (0.05, pr.BoxPyramidStairsTerrainCfg(step_height_range=(0.02, 0.12), step_width=0.30,
                                                           platform_width=3.0)),
        "stairs_down": (0.05, pr.BoxInvertedPyramidStairsTerrainCfg(step_height_range=(0.02, 0.12), step_width=0.30,
                                                                     platform_width=3.0)),
        "obstacles": (0.15, hf.HfDiscreteObstaclesTerrainCfg(obstacle_width_range=(0.3, 1.0),
                                                             obstacle_height_range=(0.03, 0.10), num_obstacles=40,
                                                             platform_width=2.0)),
    }
    new = {}
    scale = 1.0 - kept_share
    for name, (share, sub) in mix.items():
        if sub is None:
            continue
        sub = dataclasses.replace(sub, proportion=share * scale, size=size)
        new[name] = sub
    new.update(kept)
    gen.sub_terrains = new
    gen.curriculum = True
    print("[stab] terrain mix: " + ", ".join(f"{k} {v.proportion:.3f}" for k, v in new.items()), flush=True)


# ------------------------------------------------------------------ main entry
def augment_env(cfg, play: bool = False):
    if not K.any_env():
        return cfg
    from mjlab.managers.event_manager import EventTermCfg
    from mjlab.managers.observation_manager import ObservationGroupCfg, ObservationTermCfg
    from mjlab.managers.reward_manager import RewardTermCfg
    notes = []

    if K.TERRAIN and not play:
        terrain_mix(cfg)
        notes.append("terrain")

    if K.SURFACES > 0 and not play:
        cfg.events["stab_surface"] = EventTermCfg(func=randomize_material, mode="reset",
                                                  params={"share": K.SURFACES})
        notes.append(f"surfaces {K.SURFACES}")

    robot = cfg.scene.entities["robot"]
    if K.BENCH > 0:
        from .bench_motor import to_bench
        robot.articulation = dataclasses.replace(robot.articulation, actuators=tuple(
            to_bench(a, K.BENCH) for a in robot.articulation.actuators))
        notes.append(f"measured motor curve on {K.BENCH:.2f} of worlds")
    if K.ACT_DELAY > 0 and not play:
        robot.articulation = dataclasses.replace(robot.articulation, actuators=tuple(
            dataclasses.replace(a, delay_min_lag=0, delay_max_lag=K.ACT_DELAY, delay_update_period=0)
            for a in robot.articulation.actuators))
        notes.append(f"actuator delay 0..{K.ACT_DELAY} physics steps")

    if K.KP_RANGE and not play:
        from mjlab.envs.mdp.dr import pd_gains
        cfg.events["stab_pd_gains"] = EventTermCfg(func=pd_gains, mode="reset",
                                                   params={"kp_range": K.KP_RANGE, "kd_range": K.KP_RANGE})
        notes.append(f"pd gains x U{K.KP_RANGE}")

    if K.NOISE_SCALE != 1.0 and not play:
        for name, term in cfg.observations["actor"].terms.items():
            n = getattr(term, "noise", None)
            if n is None:
                continue
            for attr in ("n_min", "n_max", "std"):
                if hasattr(n, attr) and isinstance(getattr(n, attr), (int, float)):
                    setattr(n, attr, getattr(n, attr) * K.NOISE_SCALE)
        notes.append(f"actor noise x{K.NOISE_SCALE}")

    rw = cfg.rewards
    for name, w in K.REW.items():
        if name not in rw:
            raise KeyError(f"[stab] STAB_REW: no reward term {name!r} (have {sorted(rw)})")
        rw[name].weight = w
    for name, x in K.REW_SCALE.items():
        if name not in rw:
            raise KeyError(f"[stab] STAB_REW_SCALE: no reward term {name!r} (have {sorted(rw)})")
        rw[name].weight = rw[name].weight * x
    if K.REW or K.REW_SCALE:
        notes.append("reward weights " + " ".join(f"{k}={rw[k].weight:g}" for k in {**K.REW, **K.REW_SCALE}))
    if K.W_LEGPOWER:
        rw["stab_leg_power"] = RewardTermCfg(func=leg_power, weight=K.W_LEGPOWER)
    if K.W_WHEELPOWER:
        rw["stab_wheel_power"] = RewardTermCfg(func=wheel_power, weight=K.W_WHEELPOWER)
    if K.W_STANCE:
        rw["stab_stance_width"] = RewardTermCfg(func=stance_width, weight=K.W_STANCE,
                                                params={"target_y": K.STANCE_Y})
    if K.W_RAIBERT:
        rw["stab_raibert_front"] = RewardTermCfg(func=raibert_front, weight=K.W_RAIBERT,
                                                 params={"hip_x": K.HIP_X, "d0": K.RAIBERT_D0, "k": K.RAIBERT_K})

    if K.W_FLAT:
        rw["stab_flat_tilt"] = RewardTermCfg(func=flat_tilt, weight=K.W_FLAT)

    if K.SELF_SENSOR:
        from mjlab.sensor import ContactMatch, ContactSensorCfg
        sensors = list(cfg.scene.sensors or ())
        for i, leg in enumerate(LEGS):
            sensors.append(ContactSensorCfg(
                name=f"stab_self_{i}",
                primary=ContactMatch(mode="geom", entity="robot", pattern=(f"{leg}_.*_collision.*",)),
                secondary=ContactMatch(mode="subtree", entity="robot", pattern="base"),
                fields=("found", "force"), reduce="maxforce", secondary_policy="error", num_slots=1,
                history_length=8))
        cfg.scene.sensors = tuple(sensors)
        notes.append("self-contact sensors")

    slots = {}
    if K.EST:
        slots["stab_est"] = EST_DIM
    if K.RMA:
        slots["stab_facts"] = FACT_DIM
    if K.KIM:
        slots["stab_cost"] = len(kim_stored())
    for group, dim in slots.items():
        cfg.observations[group] = ObservationGroupCfg(
            terms={"v": ObservationTermCfg(func=zeros_like_group(dim))},
            concatenate_terms=True, enable_corruption=False)
    if slots:
        notes.append("rollout slots " + " ".join(f"{k}:{v}" for k, v in slots.items()))

    print("[stab] env: " + "; ".join(notes) + ("" if not play else " (play)"), flush=True)
    return cfg
