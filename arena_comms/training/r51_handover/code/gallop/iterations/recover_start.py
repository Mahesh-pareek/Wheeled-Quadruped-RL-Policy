"""Disturbed starts in the gallop band, for a gallop-band recovery net (XTR_* knobs, off unless XTR_FRAC > 0).

The deploy tree has a recovery net only above 7 m/s (Stride's slot). Between about 4 and 7 m/s the gallop drives alone and the
arena's falls concentrate there (hw: 16-21 % of runs at command 5-7 fall, 1.6 % above 8). With XTR_FRAC > 0 that share of episode
resets starts already disturbed at gallop speed: driving at U(XTR_V) m/s in the body frame (wheels spinning to match), sliding
sideways at U(-XTR_VY, XTR_VY) m/s, body rolled / pitched by U(-XTR_TILT, XTR_TILT) deg each, with angular-velocity kicks
U(-XTR_ANGV, XTR_ANGV) rad/s about roll / pitch / yaw, under a forward command U(XTR_CMD) (no sideways / yaw command) held
U(XTR_HOLD) s; then the lane's normal commands resume. The base is lifted XTR_DZ m so a tilted body starts with wheels at or
just above the ground.

  XTR_FRAC   share of resets that start disturbed (0 = off)
  XTR_V      start forward speed, m/s       (default 4.0:7.0)
  XTR_CMD    forward command range, m/s     (default 3.0:7.0)
  XTR_HOLD   command hold range, s          (default 3.0:5.0)
  XTR_TILT   max start roll and pitch, deg  (default 20)
  XTR_ANGV   max start angular rate, rad/s  (default 2.5)
  XTR_VY     max start sideways speed, m/s  (default 1.0)
  XTR_DZ     start lift, m                  (default 0.04)

Same mechanics as brake_start.py (reset event after reset_base + a wrapper on the twist command's reset).
"""
import math
import os

import torch

E = os.environ.get
FRAC = float(E("XTR_FRAC", "0"))
V = tuple(float(x) for x in E("XTR_V", "4.0:7.0").split(":"))
CMD = tuple(float(x) for x in E("XTR_CMD", "3.0:7.0").split(":"))
HOLD = tuple(float(x) for x in E("XTR_HOLD", "3.0:5.0").split(":"))
TILT = math.radians(float(E("XTR_TILT", "20")))
ANGV = float(E("XTR_ANGV", "2.5"))
VY = float(E("XTR_VY", "1.0"))
DZ = float(E("XTR_DZ", "0.04"))
WHEEL_RADIUS = 0.086


def _wrap_command(env):
    term = env.command_manager.get_term("twist")
    if getattr(term, "_xtr_wrapped", False):
        return term
    inner = term.reset

    def reset(*args, **kwargs):
        out = inner(*args, **kwargs)
        flag = getattr(env, "_xtr_pending", None)
        if flag is not None and bool(flag.any()):
            ids = flag.nonzero().flatten(); n = len(ids); d = env.device
            term.vel_command_b[ids, 0] = torch.empty(n, device=d).uniform_(*CMD)
            term.vel_command_b[ids, 1:] = 0.0
            if hasattr(term, "vel_command_w"):
                term.vel_command_w[ids] = term.vel_command_b[ids]
            for a in ("is_sprint_env", "is_atcap_env", "is_heading_env", "is_standing_env"):
                t = getattr(term, a, None)
                if isinstance(t, torch.Tensor) and t.dtype == torch.bool:
                    t[ids] = False
            t = getattr(term, "is_forward_env", None)
            if isinstance(t, torch.Tensor) and t.dtype == torch.bool:
                t[ids] = True
            term.time_left[ids] = torch.empty(n, device=d).uniform_(*HOLD)
            flag[ids] = False
        return out

    term.reset = reset
    term._xtr_wrapped = True
    return term


def recover_start(env, env_ids, frac: float = FRAC):
    """Reset event: a share frac of env_ids starts disturbed at gallop speed."""
    _wrap_command(env)
    if env_ids is None:
        env_ids = torch.arange(env.num_envs, device=env.device)
    if not hasattr(env, "_xtr_pending"):
        env._xtr_pending = torch.zeros(env.num_envs, dtype=torch.bool, device=env.device)
    ids = env_ids[torch.rand(len(env_ids), device=env.device) < frac]
    n = len(ids)
    if n == 0:
        return
    from mjlab.utils.lab_api.math import quat_apply, quat_from_euler_xyz, quat_mul
    d = env.device
    robot = env.scene["robot"]
    u = lambda lo, hi: torch.empty(n, device=d).uniform_(lo, hi)
    pos = robot.data.root_link_pos_w[ids].clone(); pos[:, 2] += DZ
    dq = quat_from_euler_xyz(u(-TILT, TILT), u(-TILT, TILT), torch.zeros(n, device=d))
    quat = quat_mul(robot.data.root_link_quat_w[ids], dq)
    robot.write_root_link_pose_to_sim(torch.cat([pos, quat], dim=-1), env_ids=ids)
    v0 = u(*V)
    body = torch.zeros(n, 3, device=d); body[:, 0] = v0; body[:, 1] = u(-VY, VY)
    lin_w = quat_apply(quat, body); lin_w[:, 2] = 0.0
    vel = torch.zeros(n, 6, device=d); vel[:, :3] = lin_w
    vel[:, 3] = u(-ANGV, ANGV); vel[:, 4] = u(-ANGV, ANGV); vel[:, 5] = u(-ANGV, ANGV)
    robot.write_root_link_velocity_to_sim(vel, env_ids=ids)
    wid = getattr(env, "_xtr_wheels", None)
    if wid is None:
        w, _ = robot.find_joints((".*_wheel_joint",))
        wid = env._xtr_wheels = torch.as_tensor(w, device=d)
    spin = (v0 / WHEEL_RADIUS).clamp(max=float(E("XTWC_TARGET", "1e9")))   # never start above the wheel cap
    robot.write_joint_velocity_to_sim(spin[:, None].expand(n, len(wid)).contiguous(), joint_ids=wid, env_ids=ids)
    env._xtr_pending[ids] = True
    if not getattr(env, "_xtr_logged", False):
        env._xtr_logged = True
        print(f"[recover_start] {n} of {len(env_ids)} resets, v0 {v0.min().item():.2f}-{v0.max().item():.2f} m/s, cmd {CMD}, "
              f"tilt <= {math.degrees(TILT):.0f} deg, angv <= {ANGV}, vy <= {VY}, hold {HOLD}, wheels {wid.tolist()}", flush=True)


def apply(cfg, play: bool = False):
    if FRAC <= 0 or play:
        return cfg
    from mjlab.managers import EventTermCfg
    cfg.events["xtr_recover_start"] = EventTermCfg(func=recover_start, mode="reset", params={"frac": FRAC})
    return cfg
