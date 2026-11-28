"""Sideways (v_y) tracking for every stage of a lineage retrain (27 Nov, user: retrain every network "as it is just
with sidetracking"). No-op unless XTY_W or XTY_ENVS is set, so the original recipes stay reproducible.

  XTY_W=<w>      weight of the existing sideways tracking terms (track_lin_vel_y, and track_lin_vel_y_lin where the
                 env has it). The legs-only stages used 0.3 ("stage 1 is about FORWARD speed").
  XTY_W_HIP=<w>  weight of the existing joint_deviation_hip term (hip side joint away from 0, i.e. hips tucked in or
                 splayed); set from the chain stages on (user, 27 Nov: "add the hip tuck in penalty somewhere in the middle").
  XTY_ENVS=<p>   share of resampled, moving envs (not standing, not in the at-cap lane) whose command gets a sideways
                 component v_y = +-U(XTY_MIN 0.2, range max) on top of the forward / yaw command they drew.
                 In the stock mix a sideways command only comes from the uniform lane, at |v_y| <= 0.5, rarely large.

  XTY_VSCALE=<v0:v1:min>  (28 Nov, user: "keep decreasing the sideways weight for higher speeds") multiplies both
                 sideways terms by a per-env factor of the forward COMMAND |vx|: 1 up to v0, falling linearly to <min> at
                 v1 and above, e.g. 1.0:7.0:0.1. Keyed on the command, not the measured speed, so rolling slowly at a high
                 command (lineage A rolled ~5 s on its wheels before galloping, keeping v_y ~ 0) earns no full v_y reward.

  XTY_HIP_CLIP_DEG=<deg>  (28 Nov, user: "i want the hips fixed no matter what") hard limit on the hip side-joint
                 position TARGET, +-deg around the default, through the Pos_* action terms' clip, in training AND play.
                 Replaces a strong joint_deviation_hip penalty, which (lineage A) paid the policy to roll on its wheels.

  XTY_STOCK_STRAIGHT=1  (28 Nov) the raised XTY_W applies only in envs whose sideways command |vy| >= 0.1; envs without one
                 keep the stage's stock weight (factor stock / XTY_W). Every sideways lineage learned to roll on its wheels at
                 low commands from it17_a on (vy = 0 exactly earns the full raised reward); the original chain does not.

The command edit wraps the runtime term that the env's twist cfg builds (instance-level, after its own resample and
ACS), so it works whatever command class a stage uses.
"""
import os

import torch

W = os.environ.get("XTY_W")
ENVS = float(os.environ.get("XTY_ENVS", "0"))
VY_MIN = float(os.environ.get("XTY_MIN", "0.2"))
W_HIP = os.environ.get("XTY_W_HIP")
VSCALE = os.environ.get("XTY_VSCALE")
HIP_CLIP = os.environ.get("XTY_HIP_CLIP_DEG")
STOCK_STRAIGHT = os.environ.get("XTY_STOCK_STRAIGHT", "0") == "1"


def vy_scale(cmd_vx, v0: float, v1: float, smin: float):
    """1 for |vx| <= v0, linear down to smin at |vx| >= v1."""
    f = ((cmd_vx.abs() - v0) / max(v1 - v0, 1e-6)).clamp(0.0, 1.0)
    return 1.0 - f * (1.0 - smin)


def _straight_stock(func, ratio):
    def f(env, **params):
        vy = env.command_manager.get_command("twist")[:, 1].abs()
        return func(env, **params) * torch.where(vy >= 0.1, torch.ones_like(vy), torch.full_like(vy, ratio))
    f.__name__ = getattr(func, "__name__", "vy_term") + "_straightstock"
    return f


def _scaled(func, v0, v1, smin):
    def scaled(env, **params):
        return func(env, **params) * vy_scale(env.command_manager.get_command("twist")[:, 0], v0, v1, smin)
    scaled.__name__ = getattr(func, "__name__", "vy_term") + "_vscaled"
    return scaled
DEBUG = os.environ.get("XTY_DEBUG", "0") == "1"   # print the sideways-command share every 5 resamples (tests)


def _wrap_term(term, vy_max):
    orig = term._resample_command

    calls = [0]

    def _resample_command(env_ids):
        orig(env_ids)
        if DEBUG:
            calls[0] += 1
            if calls[0] % 5 == 0:
                vy = term.vel_command_b[:, 1].abs()
                print(f"[side_track] |vy| >= {VY_MIN}: {(vy >= VY_MIN - 1e-6).float().mean():.2f} of envs, "
                      f"mean |vy| {vy.mean():.3f}", flush=True)
        if env_ids.numel() == 0:
            return
        sel = torch.rand(env_ids.numel(), device=term.device) < ENVS
        for flag in ("is_standing_env", "is_atcap_env"):
            f = getattr(term, flag, None)
            if f is not None:
                sel &= ~f[env_ids]
        ids = env_ids[sel]
        if ids.numel() == 0:
            return
        mag = torch.empty(ids.numel(), device=term.device).uniform_(min(VY_MIN, vy_max), vy_max)
        sign = torch.where(torch.rand(ids.numel(), device=term.device) < 0.5, -1.0, 1.0)
        term.vel_command_b[ids, 1] = mag * sign
        if hasattr(term, "vel_command_w"):
            term.vel_command_w[ids] = term.vel_command_b[ids]

    term._resample_command = _resample_command
    if DEBUG:
        print(f"[side_track] wrapped {type(term).__name__} (sideways share {ENVS}, |vy| {VY_MIN}..{vy_max})", flush=True)
    return term


def hip_clip(cfg):
    import math
    r = math.radians(float(HIP_CLIP))
    n = 0
    for name, a in cfg.actions.items():
        if name.startswith("Pos_"):
            clip = dict(a.clip or {})
            clip[".*_hip_joint"] = (-r, r)
            a.clip = clip
            n += 1
    if n == 0:
        raise KeyError("XTY_HIP_CLIP_DEG: no Pos_* action terms")
    print(f"[side_track] hip side-joint target clipped to +-{HIP_CLIP} deg on {n} position action terms", flush=True)


def apply(cfg, play: bool = False):
    if HIP_CLIP:
        hip_clip(cfg)
    if play:
        return cfg
    if W is not None:
        for name in ("track_lin_vel_y", "track_lin_vel_y_lin"):
            if name in cfg.rewards:
                stock = float(cfg.rewards[name].weight)
                cfg.rewards[name].weight = float(W)
                if STOCK_STRAIGHT and float(W) != 0.0:
                    cfg.rewards[name].func = _straight_stock(cfg.rewards[name].func, stock / float(W))
                    print(f"[side_track] {name}: weight {W} with a sideways command, stock {stock} without", flush=True)
    if VSCALE:
        v0, v1, smin = (float(x) for x in VSCALE.split(":"))
        for name in ("track_lin_vel_y", "track_lin_vel_y_lin"):
            t = cfg.rewards.get(name) if hasattr(cfg.rewards, "get") else None
            if t is None:
                continue
            if isinstance(t.func, type):
                raise TypeError(f"XTY_VSCALE: {name} is a class term, not supported")
            t.func = _scaled(t.func, v0, v1, smin)
        print(f"[side_track] sideways weight x1 up to |vx| {v0}, down to x{smin} at {v1}", flush=True)
    if W_HIP is not None:
        if "joint_deviation_hip" not in cfg.rewards:
            raise KeyError("XTY_W_HIP: this env has no joint_deviation_hip term")
        cfg.rewards["joint_deviation_hip"].weight = float(W_HIP)
    if ENVS > 0 and "twist" in cfg.commands:
        cls = type(cfg.commands["twist"])
        if not getattr(cls, "_xty_wrapped", False):
            build = cls.build

            def _build(self, env):
                return _wrap_term(build(self, env), float(self.ranges.lin_vel_y[1]))

            cls.build = _build
            cls._xty_wrapped = True
    return cfg
