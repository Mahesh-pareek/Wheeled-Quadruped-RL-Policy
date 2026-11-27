"""Simulate a stride-cpg checkpoint: 100 m dash from standstill + standing test, flat ground.

Run with the stage's environment variables (source scripts/stride_cpg/stages.sh; stage_env <stage>):
  python scripts/stride_cpg/sim_dash.py --checkpoint model.pt --out result.json [--video out.mp4]

Lanes: DASH_SPEEDS commanded forward from t=0 (straight, no yaw), plus STAND lanes at zero command.
Reports per lane: time to 100 m, peak pitch in the first 3 s and overall, peak |hip|, peak knee speed /
12.15, termination reason; standing lanes: axle-vs-shoulder offset (fore-aft, lateral) after 3 s.
"""
import argparse
import json
import math
import os
import sys
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("STRIDE_NAN_POLICY", "warn")

import torch  # noqa: E402
import xterra_loco.mjlab.tasks  # noqa: E402,F401
from mjlab.envs import ManagerBasedRlEnv  # noqa: E402
from mjlab.rl import RslRlVecEnvWrapper  # noqa: E402

from iterations.stride_cpg import curriculum, terms  # noqa: E402
from iterations.stride_cpg.env_cfg import env_cfg  # noqa: E402
from iterations.stride_cpg.runner import CpgRunner, runner_cfg  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--checkpoint", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--speeds", default="9.5,9.5,9.5,8.0,8.0,7.0")
ap.add_argument("--stand", type=int, default=2)
ap.add_argument("--seconds", type=float, default=25.0)
ap.add_argument("--video", default="")
ap.add_argument("--view", action="store_true", help="open the native MuJoCo viewer instead of measuring")
ap.add_argument("--device", default="cuda:0" if torch.cuda.is_available() else "cpu")
args = ap.parse_args()

SPEEDS = [float(s) for s in args.speeds.split(",")] + [0.0] * args.stand
N = len(SPEEDS)
CMD = torch.tensor(SPEEDS)


# Fixed commands: every lane gets its own constant forward speed, never resampled.
def _fixed(self, env_ids):
    c = CMD.to(self.device)[env_ids]
    self.vel_command_b[env_ids] = 0.0
    self.vel_command_b[env_ids, 0] = c
    self.vel_command_w[env_ids] = self.vel_command_b[env_ids]
    self.is_standing_env[env_ids] = c == 0
    self.is_forward_env[env_ids] = c > 0
    self.is_atcap_env[env_ids] = c > 0
    self.is_heading_env[env_ids] = False
    self.is_probe_env[env_ids] = False
    self.is_lowspeed_env[env_ids] = False
    self.time_left[env_ids] = 1e6


curriculum.GridCommand._resample_command = _fixed

cfg = env_cfg(play=False)
cfg.scene.num_envs = N
cfg.episode_length_s = args.seconds + 5.0
cfg.curriculum = {}
cfg.scene.terrain.terrain_type = "plane"
cfg.scene.terrain.terrain_generator = None
for name in list(cfg.events):
    if "push" in name:
        del cfg.events[name]
if args.video:
    cfg.viewer.height, cfg.viewer.width = 480, 854
env = ManagerBasedRlEnv(cfg=cfg, device=args.device, render_mode="rgb_array" if args.video else None)
venv = RslRlVecEnvWrapper(env, clip_actions=runner_cfg().clip_actions)
runner = CpgRunner(venv, asdict(runner_cfg()), device=args.device)
runner.load(args.checkpoint, load_cfg={"actor": True}, strict=True, map_location=args.device)
policy = runner.get_inference_policy(device=args.device)

if args.view:
    from mjlab.viewer import NativeMujocoViewer
    NativeMujocoViewer(venv, policy).run()
    sys.exit(0)

robot = env.scene["robot"]
obs = venv.get_observations()
dt = env.step_dt
start = robot.data.root_link_pos_w[:, :2].clone()
alive = torch.ones(N, dtype=torch.bool, device=env.device)
t100 = torch.full((N,), float("nan"), device=env.device)
pitch_launch = torch.zeros(N, device=env.device)
pitch_all = torch.zeros(N, device=env.device)
hip_max = torch.zeros(N, device=env.device)
knee_sat = torch.zeros(N, device=env.device)
vmax = torch.zeros(N, device=env.device)
reason = [""] * N
stand_fore = torch.zeros(N, device=env.device)
stand_lat = torch.zeros(N, device=env.device)
side = torch.tensor([1.0, -1.0, 1.0, -1.0], device=env.device)
frames = []
z = torch.zeros(N, device=env.device)
probe = {"f": z.clone(), "r": z.clone(), "n": 0, "wheel": z.clone(),
         "qmax": torch.full((N, 2), -9.0, device=env.device), "qmin": torch.full((N, 2), 9.0, device=env.device)}
steps = int(args.seconds / dt)
for k in range(steps):
    with torch.no_grad():
        actions = policy(obs)
        obs, _, dones, _ = venv.step(actions)
    t = (k + 1) * dt
    g = robot.data.projected_gravity_b
    pitch = torch.rad2deg(torch.asin(g[:, 0].clamp(-1, 1))).abs()
    q = robot.data.joint_pos.reshape(-1, 4, 4)
    qd = robot.data.joint_vel.reshape(-1, 4, 4)
    dist = torch.linalg.vector_norm(robot.data.root_link_pos_w[:, :2] - start, dim=1)
    a = alive
    pitch_all = torch.where(a, torch.maximum(pitch_all, pitch), pitch_all)
    if t <= 3.0:
        pitch_launch = torch.where(a, torch.maximum(pitch_launch, pitch), pitch_launch)
    hip_max = torch.where(a, torch.maximum(hip_max, q[:, :, 0].abs().max(dim=1).values), hip_max)
    knee_sat = torch.where(a, torch.maximum(knee_sat, qd[:, :, 2].abs().max(dim=1).values / 12.15), knee_sat)
    vmax = torch.where(a, torch.maximum(vmax, robot.data.root_link_lin_vel_b[:, 0]), vmax)
    hit = a & torch.isnan(t100) & (dist >= 100.0)
    t100[hit] = t
    if 6.0 <= t <= 12.0:  # cruise gait probe
        legs = [env.action_manager.get_term(f"Pos_{l}") for l in ("FL", "FR", "RL", "RR")]
        th = torch.stack([g_.theta for g_ in legs], 1)
        if "prev_th" in dir():
            dth = torch.remainder(th - prev_th, 2 * math.pi)
            probe["f"] += dth.mean(1) / (2 * math.pi * dt)
        prev_th = th.clone()
        probe["r"] += torch.stack([g_.r for g_ in legs], 1).mean(1)
        probe["n"] += 1
        probe["qmax"] = torch.maximum(probe["qmax"], q[:, :, 1:3].amax(1))
        probe["qmin"] = torch.minimum(probe["qmin"], q[:, :, 1:3].amin(1))
        probe["wheel"] += qd[:, :, 3].abs().mean(1)
    if abs(t - 3.0) < dt / 2:
        d = terms._axle_vs_shoulder(env)
        stand_fore = d[..., 0].abs().max(dim=1).values
        stand_lat = (d[..., 1] - 0.04596966 * side).abs().max(dim=1).values
    if dones.any():
        tm = env.termination_manager
        for i in torch.nonzero(dones & a).flatten().tolist():
            names = [n for n in tm.active_terms if bool(tm.get_term(n)[i])]
            reason[i] = f"{','.join(names) or 'reset'} at {t:.2f}s"
        alive = alive & ~dones.bool()
    if args.video and k % 2 == 0:
        frames.append(env.render())
    if not alive.any() or (bool((~torch.isnan(t100) | (CMD.to(env.device) == 0) | ~alive).all()) and t > 4):
        break

lanes = []
for i in range(N):
    lane = {"cmd": SPEEDS[i], "t100_s": None if math.isnan(t100[i]) else round(float(t100[i]), 2),
            "end": reason[i] or "survived", "pitch_launch_deg": round(float(pitch_launch[i]), 1),
            "pitch_max_deg": round(float(pitch_all[i]), 1), "hip_max_rad": round(float(hip_max[i]), 3),
            "knee_speed_frac": round(float(knee_sat[i]), 2), "vmax": round(float(vmax[i]), 2),
            "dist_m": round(float(torch.linalg.vector_norm(robot.data.root_link_pos_w[i, :2] - start[i])), 1)}
    if probe["n"]:
        n = probe["n"]
        lane.update(cpg_amp_r=round(float(probe["r"][i] / n), 2), step_hz=round(float(probe["f"][i] / max(n - 1, 1)), 2),
                    thigh_swing_rad=round(float(probe["qmax"][i, 0] - probe["qmin"][i, 0]), 2),
                    calf_swing_rad=round(float(probe["qmax"][i, 1] - probe["qmin"][i, 1]), 2),
                    wheel_rad_s=round(float(probe["wheel"][i] / n), 1))
    if SPEEDS[i] == 0:
        lane.update(stand_fore_m=round(float(stand_fore[i]), 3), stand_lat_m=round(float(stand_lat[i]), 3))
    lanes.append(lane)
result = {"checkpoint": args.checkpoint, "stage": os.environ.get("STRIDE_STAGE"),
          "gait": os.environ.get("STRIDE_CPG_GAIT", "none"), "xt_real": os.environ.get("XT_REAL"), "lanes": lanes}
Path(args.out).write_text(json.dumps(result, indent=1))
print(json.dumps(result, indent=1))
if args.video and frames:
    import imageio
    imageio.mimsave(args.video, frames, fps=int(round(1 / (2 * dt))))
    print("video", args.video)
