"""4 Dec: rolling starts, so a trot net learns to take over a body that a slow rolling net is already driving.

The build switches from the slow net to the trot net at about 2.8 m/s. A net trained only from standing starts never sees a
body arriving at that speed with its wheels spinning, and the first trot candidate flipped at that hand-over.

STRIDE_ROLL_FRAC=f         fraction of resets that start rolling (default 0 = off, event not added)
STRIDE_ROLL_V=lo:hi        forward body speed at the reset (m/s, default 2.0:3.2), along the reset heading
STRIDE_ROLL_SLIP=lo:hi     wheel speed = v / 0.086 m x U(lo, hi) (default 0.95:1.15; the slow nets roll with a little slip)

Runs after the base / joint resets (added last to the event dict), and only overwrites the chosen envs' root linear
velocity and the four wheel joints' velocities; pose, legs and everything else stay as the earlier resets left them.
"""
import os

import torch
from mjlab.managers import EventTermCfg, SceneEntityCfg

WHEEL_R = 0.086


def _pair(name, default):
    lo, hi = os.environ.get(name, default).split(":")
    return float(lo), float(hi)


def rolling_start(env, env_ids, asset_cfg: SceneEntityCfg, frac: float, v_range, slip_range):
    if env_ids is None:
        env_ids = torch.arange(env.num_envs, device=env.device)
    pick = torch.rand(len(env_ids), device=env.device) < frac
    ids = env_ids[pick]
    if len(ids) == 0:
        return
    asset = env.scene[asset_cfg.name]
    n = len(ids)
    v = torch.empty(n, device=env.device).uniform_(*v_range)
    # forward axis of each env's reset orientation in the world frame (quat w, x, y, z)
    q = asset.data.root_link_quat_w[ids]
    w, x, y, z = q[:, 0], q[:, 1], q[:, 2], q[:, 3]
    fx = 1.0 - 2.0 * (y * y + z * z)
    fy = 2.0 * (x * y + w * z)
    norm = torch.sqrt(fx * fx + fy * fy).clamp(min=1e-6)
    vel = torch.zeros(n, 6, device=env.device)
    vel[:, 0] = v * fx / norm
    vel[:, 1] = v * fy / norm
    asset.write_root_link_velocity_to_sim(vel, env_ids=ids)
    jid = asset_cfg.joint_ids
    if isinstance(jid, list):
        jid = torch.tensor(jid, device=env.device)
    slip = torch.empty(n, 1, device=env.device).uniform_(*slip_range)
    wv = (v.unsqueeze(1) / WHEEL_R) * slip * torch.ones(n, 4, device=env.device)
    jp = asset.data.joint_pos[ids][:, jid].clone()
    asset.write_joint_state_to_sim(jp, wv, env_ids=ids, joint_ids=jid)


def apply(cfg):
    frac = float(os.environ.get("STRIDE_ROLL_FRAC", "0"))
    if frac <= 0.0:
        return
    v, s = _pair("STRIDE_ROLL_V", "2.0:3.2"), _pair("STRIDE_ROLL_SLIP", "0.95:1.15")
    cfg.events["rolling_start"] = EventTermCfg(func=rolling_start, mode="reset", params={
        "asset_cfg": SceneEntityCfg("robot", joint_names=("FL_wheel_joint", "FR_wheel_joint", "RL_wheel_joint",
                                                          "RR_wheel_joint"), preserve_order=True),
        "frac": frac, "v_range": v, "slip_range": s})
    print(f"[roll] rolling starts: {frac:.2f} of resets at {v} m/s, wheel slip {s}", flush=True)
