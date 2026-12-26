"""4 Dec: rolling starts, so a trot net learns to take over a body that a slow rolling net is already driving.

The build switches from the slow net to the trot net at about 2.8 m/s. A net trained only from standing starts never sees a
body arriving at that speed with its wheels spinning, and the first trot candidate flipped at that hand-over.

STRIDE_ROLL_FRAC=f         fraction of resets that start rolling (default 0 = off, event not added)
STRIDE_ROLL_V=lo:hi        forward body speed at the reset (m/s, default 2.0:3.2), along the reset heading
STRIDE_ROLL_SLIP=lo:hi     wheel speed = v / 0.086 m x U(lo, hi) (default 0.95:1.15; the slow nets roll with a little slip)
STRIDE_ROLL_BANK=file.pt + STRIDE_ROLL_BANK_FRAC=f   start f of resets from recorded slow-net (r41) states at the hand-over
                           (scripts/stride_control/make_roll_bank.py), with a forward command from STRIDE_ROLL_HICMD=lo:hi
                           (default 3.5:7.0); these envs skip the synthetic rolling start
STRIDE_ROLL_WMAX=w         cap on that wheel speed (rad/s, default none): fast starts (trot at 5-7 m/s turns its wheels ~25 rad/s)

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


def rolling_start(env, env_ids, asset_cfg: SceneEntityCfg, frac: float, v_range, slip_range, wmax: float = 0.0):
    if env_ids is None:
        env_ids = torch.arange(env.num_envs, device=env.device)
    hic = getattr(env, "_roll_hicmd", None)
    if hic is not None:
        env_ids = env_ids[~hic[env_ids]]   # leave the slow-net bank starts alone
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
    if wmax > 0.0:
        wv = wv.clamp(max=wmax)
    jp = asset.data.joint_pos[ids][:, jid].clone()
    asset.write_joint_state_to_sim(jp, wv, env_ids=ids, joint_ids=jid)


def _quat_rpy(roll, pitch, yaw):
    cr, sr = torch.cos(roll / 2), torch.sin(roll / 2)
    cp, sp = torch.cos(pitch / 2), torch.sin(pitch / 2)
    cy, sy = torch.cos(yaw / 2), torch.sin(yaw / 2)
    return torch.stack([cr * cp * cy + sr * sp * sy, sr * cp * cy - cr * sp * sy,
                        cr * sp * cy + sr * cp * sy, cr * cp * sy - sr * sp * cy], -1)


def _rotate(q, v):
    w, u = q[:, :1], q[:, 1:]
    t = 2.0 * torch.cross(u, v, dim=-1)
    return v + w * t + torch.cross(u, t, dim=-1)


def bank_start(env, env_ids, asset_cfg: SceneEntityCfg, frac: float, path: str, hi_range):
    """4 Dec: start `frac` of resets from a recorded state of the slow (r41) net at the hand-over speed (bank built from
    backtester runs: joint pos / vel, body-frame linear + angular velocity, roll, pitch, base height), heading kept from the
    reset, and flag those envs so the command sampler asks for a forward speed in hi_range (well above the start speed)."""
    if env_ids is None:
        env_ids = torch.arange(env.num_envs, device=env.device)
    bank = getattr(env, "_roll_bank", None)
    if bank is None:
        raw = torch.load(path, map_location=env.device)
        asset = env.scene[asset_cfg.name]
        jid, _ = asset.find_joints(tuple(raw["joint_names"]), preserve_order=True)
        bank = env._roll_bank = {k: v.to(env.device).float() for k, v in raw.items() if torch.is_tensor(v)}
        bank["jid"] = torch.as_tensor(jid, device=env.device)
        env._roll_hicmd = torch.zeros(env.num_envs, dtype=torch.bool, device=env.device)
        env._roll_hi_range = hi_range
        print(f"[roll] state bank {path}: {bank['q'].shape[0]} states, joints {list(raw['joint_names'])}", flush=True)
    env._roll_hicmd[env_ids] = False
    pick = torch.rand(len(env_ids), device=env.device) < frac
    ids = env_ids[pick]
    if len(ids) == 0:
        return
    asset = env.scene[asset_cfg.name]
    k = torch.randint(0, bank["q"].shape[0], (len(ids),), device=env.device)
    q0 = asset.data.root_link_quat_w[ids]
    w, x, y, z = q0[:, 0], q0[:, 1], q0[:, 2], q0[:, 3]
    yaw = torch.atan2(2.0 * (w * z + x * y), 1.0 - 2.0 * (y * y + z * z))
    quat = _quat_rpy(bank["roll"][k], bank["pitch"][k], yaw)
    pos = asset.data.root_link_pos_w[ids].clone()
    pos[:, 2] = env.scene.env_origins[ids, 2] + bank["h"][k]
    asset.write_root_link_pose_to_sim(torch.cat([pos, quat], -1), env_ids=ids)
    vel = torch.cat([_rotate(quat, bank["vlin_b"][k]), _rotate(quat, bank["vang_b"][k])], -1)
    asset.write_root_link_velocity_to_sim(vel, env_ids=ids)
    asset.write_joint_state_to_sim(bank["q"][k], bank["dq"][k], env_ids=ids, joint_ids=bank["jid"])
    env._roll_hicmd[ids] = True


def apply(cfg):
    bfrac = float(os.environ.get("STRIDE_ROLL_BANK_FRAC", "0"))
    if bfrac > 0.0:
        path = os.environ["STRIDE_ROLL_BANK"]
        hi = _pair("STRIDE_ROLL_HICMD", "3.5:7.0")
        cfg.events["bank_start"] = EventTermCfg(func=bank_start, mode="reset", params={
            "asset_cfg": SceneEntityCfg("robot"), "frac": bfrac, "path": path, "hi_range": hi})
        print(f"[roll] slow-net hand-over starts: {bfrac:.2f} of resets from {path}, forward command {hi}", flush=True)
    frac = float(os.environ.get("STRIDE_ROLL_FRAC", "0"))
    if frac <= 0.0:
        return
    v, s = _pair("STRIDE_ROLL_V", "2.0:3.2"), _pair("STRIDE_ROLL_SLIP", "0.95:1.15")
    cfg.events["rolling_start"] = EventTermCfg(func=rolling_start, mode="reset", params={
        "asset_cfg": SceneEntityCfg("robot", joint_names=("FL_wheel_joint", "FR_wheel_joint", "RL_wheel_joint",
                                                          "RR_wheel_joint"), preserve_order=True),
        "frac": frac, "v_range": v, "slip_range": s, "wmax": float(os.environ.get("STRIDE_ROLL_WMAX", "0"))})
    print(f"[roll] rolling starts: {frac:.2f} of resets at {v} m/s, wheel slip {s}, wheel cap "
          f"{os.environ.get('STRIDE_ROLL_WMAX', 'none')}", flush=True)
