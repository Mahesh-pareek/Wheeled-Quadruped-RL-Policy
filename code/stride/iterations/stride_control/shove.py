"""Shove curriculum (27 Nov): the gl lineage was trained on side kicks of at most 0.6 m/s; the arena's 300-400 N x 0.15 s
offset shoves are ~2.5 m/s plus a twist, and the policy answers them with a huge folded step that hits its own hip.

    STRIDE_PUSH_MAX=<v>     final side kick |vy| (m/s); x kick = STRIDE_PUSH_X_FRAC (0.5) of it, yaw kick STRIDE_PUSH_YAW (1.0 rad/s)
    STRIDE_PUSH_RAMP=<it>   iterations over which the kick grows linearly from the stock (0.4, 0.6, 0.25) to the final range (600)
    STRIDE_PUSH_EVERY=a,b   interval between kicks in seconds (4,8)

The kick is mjlab's push_by_setting_velocity (root velocity offset) with its range scaled by training progress, read from
env.common_step_counter (24 env steps per iteration).

Force shoves (28 Nov): the velocity kick did not carry over to the arena (gsh: 13 falls / 12 self-collisions on its six worst
shove scenarios, speed bands v2: 3 / 3), because the arena pushes with a force at a point off the trunk's centre, so the robot also rolls
and twists. STRIDE_FORCE_SHOVE adds that shove, as in the gallop chain's hard_conditions.shove_impulse (its XTH_SHOVE):

    STRIDE_FORCE_SHOVE=lo:hi    final force range (N), random heading, 2/3 of shoves sideways +-30 deg, applied 0.15 m up and
                                +-0.15 m fore/aft of the trunk origin (torque = offset x force)
    STRIDE_FORCE_DUR=lo:hi      how long each shove is held (s, default 0.1:0.2; the arena's is 0.15)
    STRIDE_FORCE_EVERY=lo:hi    time between shoves per env (s, default 3:6)
    STRIDE_FORCE_RAMP=<it>      iterations over which the force grows linearly from STRIDE_FORCE_START (0.3) of the range to all of it (600)
"""
import os

import torch

from mjlab.envs.mdp.events import push_by_setting_velocity

START = {"x": 0.4, "y": 0.6, "yaw": 0.25}
STEPS_PER_ITER = 24


def final_range():
    vmax = float(os.environ["STRIDE_PUSH_MAX"])
    return {"x": float(os.environ.get("STRIDE_PUSH_X_FRAC", "0.5")) * vmax, "y": vmax,
            "yaw": float(os.environ.get("STRIDE_PUSH_YAW", "1.0"))}


def ramped_push(env, env_ids, asset_cfg=None, ramp_iters: float = 600.0, final=None):
    frac = min(1.0, float(env.common_step_counter) / max(1.0, ramp_iters * STEPS_PER_ITER))
    rng = {k: START[k] + frac * (final[k] - START[k]) for k in START}
    kw = {} if asset_cfg is None else {"asset_cfg": asset_cfg}
    push_by_setting_velocity(env, env_ids, {"x": (-rng["x"], rng["x"]), "y": (-rng["y"], rng["y"]),
                                            "yaw": (-rng["yaw"], rng["yaw"])}, **kw)


def _pair(name, default):
    lo, hi = (float(x) for x in os.environ.get(name, default).split(":"))
    return lo, hi


class force_shove:
    """Step event: per-env horizontal force shoves on the trunk, held for a random duration, then cleared."""

    def __init__(self, cfg, env):
        from mjlab.managers import SceneEntityCfg
        ac = SceneEntityCfg("robot", body_names=("base",))
        ac.resolve(env.scene)
        self.asset, self.body_ids = env.scene["robot"], ac.body_ids
        n, d = env.num_envs, env.device
        self.dt, self.n, self.dev = env.step_dt, n, d
        self.force, self.dur, self.every = _pair("STRIDE_FORCE_SHOVE", "0:0"), _pair("STRIDE_FORCE_DUR", "0.1:0.2"), \
            _pair("STRIDE_FORCE_EVERY", "3:6")
        self.ramp = float(os.environ.get("STRIDE_FORCE_RAMP", "600")) * STEPS_PER_ITER
        self.start = float(os.environ.get("STRIDE_FORCE_START", "0.3"))
        self.left = torch.zeros(n, device=d)
        self.wait = torch.empty(n, device=d).uniform_(*self.every)
        self.on = torch.zeros(n, dtype=torch.bool, device=d)

    def _clear(self, ids):
        z = torch.zeros(len(ids), len(self.body_ids), 3, device=self.dev)
        self.asset.write_external_wrench_to_sim(z, z, env_ids=ids, body_ids=self.body_ids)

    def reset(self, env_ids=None):
        if env_ids is None:
            env_ids = torch.arange(self.n, device=self.dev)
        ids = env_ids[self.on[env_ids]]
        if len(ids):
            self._clear(ids)
        self.on[env_ids] = False
        self.left[env_ids] = 0.0
        self.wait[env_ids] = torch.empty(len(env_ids), device=self.dev).uniform_(*self.every)

    def __call__(self, env, env_ids, **kw):
        d = self.dev
        self.left[self.on] -= self.dt
        done = self.on & (self.left <= 0)
        if done.any():
            ids = done.nonzero(as_tuple=False).squeeze(-1)
            self._clear(ids)
            self.on[ids] = False
            self.wait[ids] = torch.empty(len(ids), device=d).uniform_(*self.every)
        self.wait[~self.on] -= self.dt
        go = (~self.on) & (self.wait <= 0)
        if not go.any():
            return
        ids = go.nonzero(as_tuple=False).squeeze(-1); k = len(ids)
        from mjlab.utils.lab_api.math import quat_apply, yaw_quat
        frac = min(1.0, float(env.common_step_counter) / max(1.0, self.ramp))
        scale = self.start + (1.0 - self.start) * frac
        q = yaw_quat(self.asset.data.root_link_quat_w[ids])
        side = torch.rand(k, device=d) < 2.0 / 3.0
        ang = torch.where(side, torch.sign(torch.rand(k, device=d) - 0.5) * 1.5708, torch.zeros(k, device=d))
        ang = ang + torch.where(side, (torch.rand(k, device=d) - 0.5) * 1.0472, torch.rand(k, device=d) * 6.2832)
        mag = torch.empty(k, device=d).uniform_(*self.force) * scale
        f_b = torch.stack([mag * torch.cos(ang), mag * torch.sin(ang), torch.zeros(k, device=d)], -1)
        off_b = torch.stack([torch.sign(torch.rand(k, device=d) - 0.5) * 0.15, torch.zeros(k, device=d),
                             torch.full((k,), 0.15, device=d)], -1)
        f_w, off_w = quat_apply(q, f_b), quat_apply(self.asset.data.root_link_quat_w[ids], off_b)
        tq = torch.cross(off_w, f_w, dim=-1)
        self.asset.write_external_wrench_to_sim(f_w[:, None, :], tq[:, None, :], env_ids=ids, body_ids=self.body_ids)
        self.left[ids] = torch.empty(k, device=d).uniform_(*self.dur)
        self.on[ids] = True


def apply(cfg):
    if _pair("STRIDE_FORCE_SHOVE", "0:0")[1] > 0:
        from mjlab.managers import EventTermCfg
        cfg.events["force_shove"] = EventTermCfg(func=force_shove, mode="step", params={})
        print(f"[shove] force shoves {_pair('STRIDE_FORCE_SHOVE', '0:0')} N, held {_pair('STRIDE_FORCE_DUR', '0.1:0.2')} s, every "
              f"{_pair('STRIDE_FORCE_EVERY', '3:6')} s, from {os.environ.get('STRIDE_FORCE_START', '0.3')} of the force over "
              f"{os.environ.get('STRIDE_FORCE_RAMP', '600')} it", flush=True)
    if not os.environ.get("STRIDE_PUSH_MAX"):
        return cfg
    ev = cfg.events["push_robot"]
    a, b = (float(x) for x in os.environ.get("STRIDE_PUSH_EVERY", "4,8").split(","))
    params = {k: v for k, v in ev.params.items() if k == "asset_cfg"}
    params.update(ramp_iters=float(os.environ.get("STRIDE_PUSH_RAMP", "600")), final=final_range())
    ev.func = ramped_push
    ev.params = params
    ev.interval_range_s = (a, b)
    print(f"[shove] push curriculum {START} -> {params['final']} over {params['ramp_iters']:.0f} it, every {a}-{b} s", flush=True)
    return cfg
