"""Brake starts for a recovery-net retrain from the gallop (XTB_* knobs, off unless XTB_FRAC > 0).

In the deploy tree the recovery net drives above 7 m/s when the sprint guard trips, with its forward command capped
at 3 m/s, so its job is to brake from sprint speed without diving or rolling. The gallop was never trained above
about 6 m/s or for braking from there. With XTB_FRAC > 0 that share of episode resets starts driving straight ahead
at U(XTB_V) m/s in the body frame (wheels spinning to match, 0.086 m radius), with a forward command of U(XTB_CMD),
no sideways or yaw command, held U(XTB_HOLD) s; then the lane's normal commands resume.

  XTB_FRAC   share of resets that brake-start (0 = off)
  XTB_V      start speed range, m/s           (default 5.5:9.0)
  XTB_CMD    forward command range, m/s       (default 0.0:3.0)
  XTB_HOLD   command hold range, s            (default 4.0:6.0)

Implemented as a reset event (sets the root and wheel velocities after reset_base has written the pose) plus a wrapper
on the twist command term's reset, which runs after the events and would otherwise overwrite the command.
"""
import os

import torch

FRAC = float(os.environ.get("XTB_FRAC", "0"))
V = tuple(float(x) for x in os.environ.get("XTB_V", "5.5:9.0").split(":"))
CMD = tuple(float(x) for x in os.environ.get("XTB_CMD", "0.0:3.0").split(":"))
HOLD = tuple(float(x) for x in os.environ.get("XTB_HOLD", "4.0:6.0").split(":"))
WHEEL_RADIUS = 0.086


def _wrap_command(env):
    term = env.command_manager.get_term("twist")
    if getattr(term, "_xtb_wrapped", False):
        return term
    inner = term.reset

    def reset(*args, **kwargs):
        out = inner(*args, **kwargs)
        flag = getattr(env, "_xtb_pending", None)
        if flag is not None and bool(flag.any()):
            ids = flag.nonzero().flatten(); n = len(ids); d = env.device
            term.vel_command_b[ids, 0] = torch.empty(n, device=d).uniform_(*CMD)
            term.vel_command_b[ids, 1:] = 0.0
            if hasattr(term, "vel_command_w"):
                term.vel_command_w[ids] = term.vel_command_b[ids]
            for a in ("is_sprint_env", "is_forward_env", "is_atcap_env", "is_heading_env", "is_standing_env"):
                t = getattr(term, a, None)
                if isinstance(t, torch.Tensor) and t.dtype == torch.bool:
                    t[ids] = False
            term.time_left[ids] = torch.empty(n, device=d).uniform_(*HOLD)
            flag[ids] = False
        return out

    term.reset = reset
    term._xtb_wrapped = True
    return term


def brake_start(env, env_ids, frac: float = FRAC):
    """Reset event: a share frac of env_ids starts at U(V) m/s straight ahead, wheels spinning to match."""
    _wrap_command(env)
    if env_ids is None:
        env_ids = torch.arange(env.num_envs, device=env.device)
    if not hasattr(env, "_xtb_pending"):
        env._xtb_pending = torch.zeros(env.num_envs, dtype=torch.bool, device=env.device)
    ids = env_ids[torch.rand(len(env_ids), device=env.device) < frac]
    n = len(ids)
    if n == 0:
        return
    from mjlab.utils.lab_api.math import quat_apply
    robot = env.scene["robot"]
    v0 = torch.empty(n, device=env.device).uniform_(*V)
    fwd = torch.zeros(n, 3, device=env.device); fwd[:, 0] = v0
    lin_w = quat_apply(robot.data.root_link_quat_w[ids], fwd); lin_w[:, 2] = 0.0
    vel = torch.zeros(n, 6, device=env.device); vel[:, :3] = lin_w
    robot.write_root_link_velocity_to_sim(vel, env_ids=ids)
    wid = getattr(env, "_xtb_wheels", None)
    if wid is None:
        w, _ = robot.find_joints((".*_wheel_joint",))
        wid = env._xtb_wheels = torch.as_tensor(w, device=env.device)
    robot.write_joint_velocity_to_sim((v0 / WHEEL_RADIUS)[:, None].expand(n, len(wid)).contiguous(),
                                      joint_ids=wid, env_ids=ids)
    env._xtb_pending[ids] = True
    if not getattr(env, "_xtb_logged", False):
        env._xtb_logged = True
        print(f"[brake_start] {n} of {len(env_ids)} resets, v0 {v0.min().item():.2f}-{v0.max().item():.2f} m/s, "
              f"cmd {CMD}, hold {HOLD}, wheels {wid.tolist()}", flush=True)


def apply(cfg, play: bool = False):
    if FRAC <= 0 or play:
        return cfg
    from mjlab.managers import EventTermCfg
    cfg.events["xtb_brake_start"] = EventTermCfg(func=brake_start, mode="reset", params={"frac": FRAC})
    return cfg
