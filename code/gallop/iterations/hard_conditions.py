"""Extreme conditions it21 failed on in the backtester, as a training add-on for any phase-1 env.

`apply(cfg)` is a no-op unless an XTH_* knob is set, so the original chain stays reproducible.
Hooked into the it16_sprint, it17_fastcap and it20_cheetah registers (chain stages 4-7).

it21 failures it targets:
  holdout_drop_2m             8/8 tilt   driving off a 2 m deck at 0.8 m/s, 0-5 kg, motors 0.85-1.0
  holdout_wet_marble          6/8 tilt   floor mu 0.25 x 0.35..1.25 (down to ~0.09) at 1.2 m/s
  holdout_10cm_steps_at_speed 5/8 self-collision (same-side wheels)   10 cm square steps at 2 m/s
  steps_ablation              6/10 bad   5-10 kg payload offset back + side, motors 0.85

Knobs:
  XTH_STAIRS        tile share of pyramid stairs, half up / half down (rise 0.02..XTH_STAIR_MAX on the
                    terrain ladder, run 0.20 m; the backtester's are 0.10 x 0.20)        e.g. 0.2
  XTH_STAIR_MAX     top rise [m], default 0.12
  XTH_DROP          tile share of "decks": a plateau with ledges of XTH_DROP_MIN..XTH_DROP_MAX
                    on the ladder; the robot spawns on top and drives off                e.g. 0.1
  XTH_DROP_MIN/MAX  ledge height range [m], default 0.10 / 2.0
  XTH_MOTOR_MIN     per-env motor strength scale U(min, 1) at each reset (backtester 0.85)
  XTH_VSAG          per-env supply-voltage scale U(XTH_VSAG, 1) at each reset (battery sag, ideal DC
                    motor): stall torque AND no-load speed scale with it, the continuous current cap does
                    not. Combines with XTH_MOTOR_MIN. The motor_limits penalties use the sagged curve.
                    Matches the backtester's voltage_scale.                                 e.g. 0.85
  XTH_LOWGRIP       share of resets whose wheel friction is drawn from XTH_LOWGRIP_RANGE instead of
                    the stock 0.04..1.5 startup draw                                     e.g. 0.25
  XTH_LOWGRIP_RANGE default 0.05:0.30
  XTH_W_SIDECOLL    contact penalty weight for FL|RL and FR|RR wheel contact             e.g. -5
  XTH_W_SIDECLEAR   weight of side_wheel_clearance (same-side wheel centres < 0.22 m)    e.g. -1
  XTH_HEAVY         share of the payload envs that get a HEAVY CORNER payload at each payload redraw
                    instead of the stock draw: XTH_HEAVY_KG (5..10 kg in 5 bins) at a random corner
                    +-XTH_HEAVY_XY (5..7 cm) in x and y, XTH_HEAVY_Z (10..24 cm) up, with the trunk COM
                    shift that mass really causes (m/(m+M) x offset, M = model trunk mass). The stock draw is independent
                    uniform mass and COM, so 9-10 kg pushed into a corner came up ~0.1% of the time;
                    steps_ablation's 5-10 kg back-left/right payloads failed it21 6/10.      e.g. 0.2
  XTH_SHOVE         force shoves like the arena's: every XTH_SHOVE_EVERY s (default 2:4) a horizontal force of
                    XTH_SHOVE N (min:max magnitude, random heading, 2/3 of them sideways +-30 deg) held for
                    XTH_SHOVE_DUR s (default 0.1:0.2) at a point 0.15 m up and +-0.15 m fore/aft of the trunk
                    origin, so it rolls and yaws the robot (the velocity kicks of push_robot don't)  e.g. 250:500
  XTH_SHOVE_RISE    shove jerk: rise time range, s (min:max, default 0:0 = instant step, the most jerk). Each shove's force
                    ramps linearly from 0 to full over its rise time and back down over the same time before it ends
                    (trapezoid, rise capped at half the duration), so jerk ~ force / rise^2; e.g. 0:0.08 mixes sharp and soft
The 1.5 cm self-clearance penalty (XTC_* knobs) lives in iterations/self_clearance.py and is applied here too.
The payload COM range is the existing XT10_COM_XY knob (trunk COM shift; it21 used 0.04).
"""

import os

import torch
from mjlab.managers.event_manager import RecomputeLevel, requires_model_fields

E = os.environ.get
STAIRS = float(E("XTH_STAIRS", "0"))
STAIR_MAX = float(E("XTH_STAIR_MAX", "0.12"))
DROP = float(E("XTH_DROP", "0"))
DROP_MIN = float(E("XTH_DROP_MIN", "0.10"))
DROP_MAX = float(E("XTH_DROP_MAX", "2.0"))
MOTOR_MIN = float(E("XTH_MOTOR_MIN", "0"))
VSAG = float(E("XTH_VSAG", "0"))
LOWGRIP = float(E("XTH_LOWGRIP", "0"))
LOWGRIP_RANGE = tuple(float(x) for x in E("XTH_LOWGRIP_RANGE", "0.05:0.30").split(":"))
W_SIDECOLL = float(E("XTH_W_SIDECOLL", "0"))
W_SIDECLEAR = float(E("XTH_W_SIDECLEAR", "0"))
HEAVY = float(E("XTH_HEAVY", "0"))
SHOVE = tuple(float(x) for x in E("XTH_SHOVE", "0:0").split(":"))
SHOVE_DUR = tuple(float(x) for x in E("XTH_SHOVE_DUR", "0.1:0.2").split(":"))
SHOVE_RISE = tuple(float(x) for x in E("XTH_SHOVE_RISE", "0:0").split(":"))
SHOVE_EVERY = tuple(float(x) for x in E("XTH_SHOVE_EVERY", "2:4").split(":"))
HEAVY_KG = tuple(float(x) for x in E("XTH_HEAVY_KG", "5:6.25:7.5:8.75:10").split(":"))
HEAVY_XY = tuple(float(x) for x in E("XTH_HEAVY_XY", "0.05:0.07").split(":"))
HEAVY_Z = tuple(float(x) for x in E("XTH_HEAVY_Z", "0.10:0.24").split(":"))

WHEELS = ("FL_wheel_collision", "FR_wheel_collision", "RL_wheel_collision", "RR_wheel_collision")


@requires_model_fields("geom_friction")
def low_grip(env, env_ids, share, low_range, high_range=(0.04, 1.5)):
    """Reset event: redraw the wheel friction of resetting envs, `share` of them from low_range."""
    from mjlab.envs.mdp.dr import geom_friction
    from mjlab.managers import SceneEntityCfg
    if env_ids is None:
        env_ids = torch.arange(env.num_envs, device=env.device)
    if len(env_ids) == 0:
        return
    cfg = SceneEntityCfg("robot", geom_names=WHEELS)
    cfg.resolve(env.scene)
    lo = torch.rand(len(env_ids), device=env.device) < share
    for mask, rng in ((lo, low_range), (~lo, high_range)):
        ids = env_ids[mask]
        if len(ids):
            geom_friction(env, ids, ranges=rng, asset_cfg=cfg, operation="abs")


def motor_supply(env, env_ids, scale_range=(1.0, 1.0), volt_range=(1.0, 1.0)):
    """Reset event: per-env motor strength s (stall + continuous torque) and supply voltage v (stall torque
    and no-load speed). saturation = cfg x s x v, continuous = default x s, no-load = cfg x v.
    v is kept in env._xt_volt for the motor_limits penalties."""
    from mjlab.actuator.dc_actuator import DcMotorActuator
    if env_ids is None:
        env_ids = torch.arange(env.num_envs, device=env.device)
    k = len(env_ids)
    s = torch.empty(k, 1, device=env.device).uniform_(*scale_range)
    v = torch.empty(k, 1, device=env.device).uniform_(*volt_range)
    for a in env.scene["robot"].actuators:
        if not isinstance(a, DcMotorActuator):
            continue
        a.saturation_effort[env_ids] = float(a.cfg.saturation_effort) * s * v
        a.velocity_limit_motor[env_ids] = float(a.cfg.velocity_limit) * v
        a.set_effort_limit(env_ids, effort_limit=a.default_force_limit[env_ids] * s)
    volt = getattr(env, "_xt_volt", None)
    if volt is None:
        volt = env._xt_volt = torch.ones(env.num_envs, device=env.device)
    volt[env_ids] = v[:, 0]


# Same field declaration as pseudo_inertia_with_zero_frac: without it mjlab keeps ONE body_mass/ipos for
# all worlds, so every env got the same payload (caught in the local check, 11 Nov).
@requires_model_fields("body_mass", "body_ipos", "body_inertia", "body_iquat", recompute=RecomputeLevel.set_const)
def payload_heavy_corner(env, env_ids, heavy_share, heavy_kg, heavy_xy, heavy_z, **base):
    """Stock payload draw (pseudo_inertia_with_zero_frac with `base`), then `heavy_share` of the payload
    envs are overwritten with a heavy corner payload (see XTH_HEAVY). The fixed nominal envs stay nominal."""
    import math
    from mjlab.envs.mdp.dr import pseudo_inertia
    from xterra_loco.mjlab.tasks.velocity.mdp.domain_randomization import pseudo_inertia_with_zero_frac
    pseudo_inertia_with_zero_frac(env, env_ids, **base)
    if env_ids is None:
        env_ids = torch.arange(env.num_envs, device=env.device, dtype=torch.int)
    n_zero = round(env_ids.numel() * base.get("zero_frac", 0.0)) if base.get("fixed_zero", False) else 0
    cand = env_ids[n_zero:]
    sel = cand[torch.rand(cand.numel(), device=cand.device) < heavy_share]
    if sel.numel() == 0:
        return
    trunk_kg = getattr(env, "_xth_trunk_kg", None)
    if trunk_kg is None:  # the model's default trunk mass (8.079 kg in this model; docs say 7.312)
        from mjlab.envs.mdp.dr.body import _get_entity_indices, _select_default_values
        asset = env.scene[base["asset_cfg"].name]
        ent = _get_entity_indices(asset.indexing, base["asset_cfg"], "body", False)
        trunk_kg = env._xth_trunk_kg = float(_select_default_values(env, "body_mass", sel[:1], ent).reshape(-1)[0])
    corner = torch.randint(0, 4, (sel.numel(),), device=sel.device)
    kbin = torch.randint(0, len(heavy_kg), (sel.numel(),), device=sel.device)
    asset_cfg = base.get("asset_cfg")
    extra = {"asset_cfg": asset_cfg} if asset_cfg is not None else {}
    for c in range(4):
        sx, sy = (1.0 if c & 1 else -1.0), (1.0 if c & 2 else -1.0)
        for b, kg in enumerate(heavy_kg):
            ids = sel[(corner == c) & (kbin == b)]
            if ids.numel() == 0:
                continue
            f = kg / (kg + trunk_kg)
            a = 0.5 * math.log((trunk_kg + kg) / trunk_kg)
            x0, x1 = sorted((sx * f * heavy_xy[0], sx * f * heavy_xy[1]))
            y0, y1 = sorted((sy * f * heavy_xy[0], sy * f * heavy_xy[1]))
            pseudo_inertia(env, ids, alpha_range=(a, a), t1_range=(x0, x1), t2_range=(y0, y1),
                           t3_range=(f * heavy_z[0], f * heavy_z[1]), **extra)


class shove_impulse:
    """Step event: per-env force shoves on the trunk (XTH_SHOVE). Writes the wrench with
    write_external_wrench_to_sim and clears it when the shove ends; torque = offset x force (world frame)."""

    def __init__(self, cfg, env):
        from mjlab.managers import SceneEntityCfg
        ac = SceneEntityCfg("robot", body_names=("base",))
        ac.resolve(env.scene)
        self.asset, self.body_ids = env.scene["robot"], ac.body_ids
        n, d = env.num_envs, env.device
        self.dt, self.n, self.dev = env.step_dt, n, d
        self.left = torch.zeros(n, device=d)
        self.wait = torch.empty(n, device=d).uniform_(*SHOVE_EVERY)
        self.on = torch.zeros(n, dtype=torch.bool, device=d)
        self.ramp = SHOVE_RISE[1] > 0
        if self.ramp:   # full wrench, elapsed, duration and rise per env for the trapezoid
            self.f_full = torch.zeros(n, 3, device=d); self.t_full = torch.zeros(n, 3, device=d)
            self.el = torch.zeros(n, device=d); self.dur = torch.ones(n, device=d); self.rise = torch.zeros(n, device=d)

    def reset(self, env_ids=None):
        if env_ids is None:
            env_ids = torch.arange(self.n, device=self.dev)
        ids = env_ids[self.on[env_ids]]
        if len(ids):
            z = torch.zeros(len(ids), len(self.body_ids), 3, device=self.dev)
            self.asset.write_external_wrench_to_sim(z, z, env_ids=ids, body_ids=self.body_ids)
        self.on[env_ids] = False
        self.left[env_ids] = 0.0
        self.wait[env_ids] = torch.empty(len(env_ids), device=self.dev).uniform_(*SHOVE_EVERY)

    def __call__(self, env, env_ids, **kw):
        d = self.dev
        self.left[self.on] -= self.dt
        done = self.on & (self.left <= 0)
        if self.ramp:
            self.el[self.on] += self.dt
            live = self.on & ~done
            if live.any():
                ids = live.nonzero(as_tuple=False).squeeze(-1)
                r = self.rise[ids].clamp(min=1e-6)
                sc = torch.minimum(torch.ones_like(r), torch.minimum(self.el[ids] / r, (self.dur[ids] - self.el[ids]) / r)).clamp(min=0.0)
                self.asset.write_external_wrench_to_sim((self.f_full[ids] * sc[:, None])[:, None, :], (self.t_full[ids] * sc[:, None])[:, None, :],
                                                        env_ids=ids, body_ids=self.body_ids)
        if done.any():
            ids = done.nonzero(as_tuple=False).squeeze(-1)
            z = torch.zeros(len(ids), len(self.body_ids), 3, device=d)
            self.asset.write_external_wrench_to_sim(z, z, env_ids=ids, body_ids=self.body_ids)
            self.on[ids] = False
            self.wait[ids] = torch.empty(len(ids), device=d).uniform_(*SHOVE_EVERY)
        self.wait[~self.on] -= self.dt
        go = (~self.on) & (self.wait <= 0)
        if not go.any():
            return
        ids = go.nonzero(as_tuple=False).squeeze(-1); k = len(ids)
        from mjlab.utils.lab_api.math import quat_apply, yaw_quat
        q = yaw_quat(self.asset.data.root_link_quat_w[ids])
        side = torch.rand(k, device=d) < 2.0 / 3.0
        ang = torch.where(side, torch.sign(torch.rand(k, device=d) - 0.5) * 1.5708, torch.zeros(k, device=d))
        ang = ang + torch.where(side, (torch.rand(k, device=d) - 0.5) * 1.0472, torch.rand(k, device=d) * 6.2832)
        mag = torch.empty(k, device=d).uniform_(*SHOVE)
        f_b = torch.stack([mag * torch.cos(ang), mag * torch.sin(ang), torch.zeros(k, device=d)], -1)
        off_b = torch.stack([torch.sign(torch.rand(k, device=d) - 0.5) * 0.15, torch.zeros(k, device=d),
                             torch.full((k,), 0.15, device=d)], -1)
        f_w, off_w = quat_apply(q, f_b), quat_apply(self.asset.data.root_link_quat_w[ids], off_b)
        tq = torch.cross(off_w, f_w, dim=-1)
        dur = torch.empty(k, device=d).uniform_(*SHOVE_DUR)
        if self.ramp:   # first step of the ramp; later steps rescale in __call__
            rise = torch.minimum(torch.empty(k, device=d).uniform_(*SHOVE_RISE), 0.5 * dur)
            self.f_full[ids], self.t_full[ids], self.dur[ids], self.rise[ids] = f_w, tq, dur, rise
            self.el[ids] = self.dt   # this first write is the ramp at t = dt
            sc = torch.minimum(torch.ones(k, device=d), self.dt / rise.clamp(min=1e-6))
            f_w, tq = f_w * sc[:, None], tq * sc[:, None]
        self.asset.write_external_wrench_to_sim(f_w[:, None, :], tq[:, None, :], env_ids=ids, body_ids=self.body_ids)
        self.left[ids] = dur
        self.on[ids] = True


def active() -> bool:
    return any((STAIRS, DROP, MOTOR_MIN, VSAG, LOWGRIP, W_SIDECOLL, W_SIDECLEAR, HEAVY, SHOVE[1]))


def apply(cfg, play: bool = False):
    from iterations import side_track   # sideways tracking + hip tuck for the lineage retrain (XTY_* knobs)
    side_track.apply(cfg, play)
    from iterations import gallop_terms    # gallop edits + v6w5 yaw fix, XTG_* knobs
    gallop_terms.apply(cfg, play)
    from iterations import motor_limits    # DC-curve torque / hard-stop / speed penalties, XTM_* knobs
    motor_limits.apply(cfg, play)
    from iterations import stiff_knee      # stiff-knee gait terms, XTS_* knobs
    stiff_knee.apply(cfg, play)
    from iterations import self_clearance  # 1.5 cm self-clearance penalty, XTC_* knobs
    self_clearance.apply(cfg, play)
    from iterations import imu_robust      # IMU latency / bias / gain, XTI_* knobs (training only)
    imu_robust.apply(cfg, play)
    if os.environ.get("XTF_W_WHEELV"):   # fast_teacher is not shipped with this tree
        from iterations.fast_teacher import terms as fast_terms
        fast_terms.apply(cfg, play)
    from iterations import bench_motor     # bench-measured leg-actuator curve + 90 % torque penalty, LEGS_BENCH_MOTOR / LEGS_W_TRQ90
    bench_motor.apply(cfg, play)
    from iterations import gate            # review-meet gate terms, GATE_* knobs
    gate.apply(cfg, play)
    from iterations import posture_guard   # knee floor / pitch dive / body floor / hip tuck, XTP_* knobs (off unless set)
    posture_guard.apply(cfg, play)
    from iterations import brake_start     # brake starts at sprint speed with a low command, XTB_* knobs (off unless set)
    brake_start.apply(cfg, play)
    from iterations import recover_start   # disturbed starts at gallop speed (gallop-band recovery net), XTR_* knobs (off unless set)
    recover_start.apply(cfg, play)
    from iterations import reward_weights  # XTW_<term>=<weight> overrides (after every term-adding hook)
    reward_weights.apply(cfg, play)
    from iterations import wheel_cap       # hard wheel-speed cap, XTWC_* knobs (off unless set)
    wheel_cap.apply(cfg, play)
    from iterations import sim_dt          # finer training physics, XT_DT knob (last: resizes sensor histories)
    return sim_dt.apply(_hard_body(cfg, play), play)


def _hard_body(cfg, play):
    if not active():
        return cfg
    from mjlab.managers import EventTermCfg, RewardTermCfg
    from iterations.it22_track import rewards as r22
    subs = cfg.scene.terrain.terrain_generator.sub_terrains
    new = STAIRS + DROP
    if new:
        for sub in subs.values():
            sub.proportion *= 1.0 - new
    if STAIRS:
        from mjlab.terrains import BoxInvertedPyramidStairsTerrainCfg, BoxPyramidStairsTerrainCfg
        common = dict(proportion=STAIRS / 2, size=(24.0, 24.0), step_height_range=(0.02, STAIR_MAX),
                      step_width=0.20, platform_width=3.0, border_width=1.0)
        subs["stairs_up"] = BoxPyramidStairsTerrainCfg(**common)
        subs["stairs_down"] = BoxInvertedPyramidStairsTerrainCfg(**common)
    if DROP:
        from mjlab.terrains import BoxPyramidStairsTerrainCfg
        # a stepped plateau: 4 m top (spawn), then 3 m-deep ledges of one height each
        subs["deck_drop"] = BoxPyramidStairsTerrainCfg(
            proportion=DROP, size=(24.0, 24.0), step_height_range=(DROP_MIN, DROP_MAX),
            step_width=3.0, platform_width=4.0, border_width=1.0)
    if new:
        # base_height measures ABSOLUTE world z (height_sensor_name=None, exact only on flat ground), so on a
        # stairs pyramid or a 2 m deck it reads metres of error. Measure it above the terrain instead, with
        # it1's ray grid under the base, and clamp the error at 0.3 m (it16_c v1 hit this: base_height -3/ep).
        from mjlab.sensor import GridPatternCfg, ObjRef, TerrainHeightSensorCfg
        if not any(s.name == "base_height_scan" for s in (cfg.scene.sensors or ())):
            cfg.scene.sensors = (cfg.scene.sensors or ()) + (TerrainHeightSensorCfg(
                name="base_height_scan", frame=ObjRef(type="body", name="base", entity="robot"),
                pattern=GridPatternCfg(size=(0.4, 0.3), resolution=0.1), max_distance=5.0,
                include_geom_groups=(0,), ray_alignment="yaw", reduction="mean"),)
        if "base_height" in cfg.rewards:
            cfg.rewards["base_height"].params.update(height_sensor_name="base_height_scan", max_error=0.3)
    if play:
        return cfg
    if HEAVY and "base_inertia" in cfg.events:
        from xterra_loco.mjlab.tasks.velocity.mdp.domain_randomization import pseudo_inertia_with_zero_frac
        ev = cfg.events["base_inertia"]
        assert ev.func is pseudo_inertia_with_zero_frac, ev.func
        ev.func = payload_heavy_corner
        ev.params = {**ev.params, "heavy_share": HEAVY, "heavy_kg": HEAVY_KG, "heavy_xy": HEAVY_XY,
                     "heavy_z": HEAVY_Z}
    if VSAG:
        cfg.events["motor_strength"] = EventTermCfg(
            func=motor_supply, mode="reset",
            params={"scale_range": (MOTOR_MIN or 1.0, 1.0), "volt_range": (VSAG, 1.0)})
    elif MOTOR_MIN:
        cfg.events["motor_strength"] = EventTermCfg(
            func=r22.motor_strength, mode="reset", params={"scale_range": (MOTOR_MIN, 1.0)})
    if SHOVE[1] > 0:
        cfg.events["shove_impulse"] = EventTermCfg(func=shove_impulse, mode="step", params={})
    if LOWGRIP:
        cfg.events["low_grip"] = EventTermCfg(
            func=low_grip, mode="reset", params={"share": LOWGRIP, "low_range": LOWGRIP_RANGE})
    if W_SIDECOLL:
        from mjlab.sensor import ContactMatch, ContactSensorCfg
        from xterra_loco.mjlab.tasks.velocity.mdp import go2_parity_rewards as gpr
        pairs = (("FL_wheel_collision", "RL_wheel_collision"), ("FR_wheel_collision", "RR_wheel_collision"))
        cfg.scene.sensors = (cfg.scene.sensors or ()) + tuple(
            ContactSensorCfg(
                name=f"hard_sidecoll_{i}",
                primary=ContactMatch(mode="geom", entity="robot", pattern=(a,)),
                secondary=ContactMatch(mode="geom", entity="robot", pattern=b),
                fields=("found", "force"), reduce="none", num_slots=1, history_length=4)
            for i, (a, b) in enumerate(pairs))
        for i in range(len(pairs)):
            cfg.rewards[f"hard_side_collision_{i}"] = RewardTermCfg(
                func=gpr.undesired_contacts, weight=W_SIDECOLL,
                params={"sensor_name": f"hard_sidecoll_{i}", "threshold": 1.0})
    if W_SIDECLEAR:
        cfg.rewards["hard_side_wheel_clearance"] = RewardTermCfg(
            func=r22.side_wheel_clearance, weight=W_SIDECLEAR, params={})
    return cfg
