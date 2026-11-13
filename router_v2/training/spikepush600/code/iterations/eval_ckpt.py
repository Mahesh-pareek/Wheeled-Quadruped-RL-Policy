"""Speed table for an rsl_rl checkpoint in any registered training env (copied from it24's check_teacher).

Pins one command per group of envs, drives with the checkpoint's mean action, reports falls and the
measured body velocity over the last 4 s.  Run with the SAME knobs the stage trained with (env vars).

  env <stage knobs> python iterations/eval_ckpt.py --module it10_heading --task <id> --ckpt X.pt [--rough]
"""
import argparse
import os
import sys

import torch

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import importlib  # noqa: E402
import mjlab.tasks  # noqa: E402,F401
import xterra_loco.mjlab.tasks  # noqa: E402,F401
from mjlab.tasks.registry import load_env_cfg  # noqa: E402
from mjlab.envs import ManagerBasedRlEnv  # noqa: E402
from mjlab.rl import RslRlVecEnvWrapper  # noqa: E402

GROUPS = [  # (name, vx, vy, wz)
    ("stand", 0.0, 0.0, 0.0), ("vx1", 1.0, 0.0, 0.0), ("vx3", 3.0, 0.0, 0.0),
    ("vx5", 5.0, 0.0, 0.0), ("vx7", 7.0, 0.0, 0.0), ("vy0.4", 0.0, 0.4, 0.0),
    ("wz0.8", 1.0, 0.0, 0.8), ("rev-1", -1.0, 0.0, 0.0),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--module", required=True)
    ap.add_argument("--task", required=True)
    ap.add_argument("--envs_per", type=int, default=8)
    ap.add_argument("--seconds", type=float, default=10.0)
    ap.add_argument("--rough", action="store_true", help="keep the terrain curriculum start level")
    ap.add_argument("--ckpt", required=True, help="rsl_rl training checkpoint (mean action, full actor obs)")
    ap.add_argument("--no_noise", action="store_true", help="disable observation corruption")
    ap.add_argument("--only_tile", help="terrain: use only this sub-terrain (e.g. stairs_down = climb from the pit)")
    ap.add_argument("--level", type=int, help="terrain level to spawn on (0-9)")
    a = ap.parse_args()
    dev = "cpu"
    n = a.envs_per * len(GROUPS)
    importlib.import_module(f"iterations.{a.module}.register")
    cfg = load_env_cfg(a.task)
    cfg.scene.num_envs = n
    cfg.events.pop("push_robot", None)
    if a.no_noise:
        cfg.observations["actor"].enable_corruption = False
    if not a.rough:
        cfg.scene.terrain.max_init_terrain_level = 0
    if a.only_tile:
        subs = cfg.scene.terrain.terrain_generator.sub_terrains
        for k, v in subs.items():
            v.proportion = 1.0 if k == a.only_tile else 0.0
    if a.level is not None:
        g = cfg.scene.terrain.terrain_generator
        g.curriculum = True
        cfg.scene.terrain.max_init_terrain_level = a.level
    if "base_pose" in cfg.commands:
        cfg.commands["base_pose"].rel_default_envs = 1.0
        cfg.commands["base_pose"].resampling_time_range = (1.0e6, 1.0e6)
    cfg.episode_length_s = a.seconds + 5.0
    env = RslRlVecEnvWrapper(ManagerBasedRlEnv(cfg=cfg, device=dev, render_mode=None), clip_actions=100.0)
    uw = env.unwrapped
    if a.level is not None:  # pin every env to exactly this level (the generator draws 0..max otherwise)
        t = uw.scene.terrain
        t.terrain_levels[:] = a.level
        t.env_origins[:] = t.terrain_origins[t.terrain_levels, t.terrain_types]
    cmd = uw.command_manager.get_term("twist")
    for name in ("rel_standing_envs", "rel_heading_envs", "rel_forward_envs", "rel_world_envs",
                 "rel_atcap_envs", "rel_lowspeed_envs", "rel_probe_envs"):
        if hasattr(cmd.cfg, name):
            setattr(cmd.cfg, name, 0.0)
    cmd.cfg.heading_command = False
    cmd.cfg.resampling_time_range = (1.0e6, 1.0e6)
    target = torch.zeros(n, 3)
    for g, (_, vx, vy, wz) in enumerate(GROUPS):
        target[g * a.envs_per:(g + 1) * a.envs_per] = torch.tensor([vx, vy, wz])

    def pin():
        cmd.vel_command_b[:] = target
        if hasattr(cmd, "is_standing_env"):
            cmd.is_standing_env[:] = target.abs().sum(1) == 0

    sd = torch.load(a.ckpt, map_location=dev, weights_only=False)["actor_state_dict"]
    ws = sorted({int(k.split(".")[1]) for k in sd if k.startswith("mlp.")})
    layers = []
    for j, i in enumerate(ws):
        w = sd[f"mlp.{i}.weight"]
        lin = torch.nn.Linear(w.shape[1], w.shape[0])
        lin.weight.data, lin.bias.data = w, sd[f"mlp.{i}.bias"]
        layers += [lin] + ([torch.nn.ELU()] if j < len(ws) - 1 else [])
    net = torch.nn.Sequential(*layers).eval()
    nact = layers[-1].out_features
    uw.reset()
    pin()
    obs = env.get_observations()
    # obs already computed with the old command; one zero-action step refreshes it
    obs, _, _, _ = env.step(torch.zeros(n, nact))
    robot = uw.scene["robot"]
    fell = torch.zeros(n, dtype=torch.bool)
    steps = int(round(a.seconds / uw.step_dt))
    late = steps - int(round(4.0 / uw.step_dt))
    vel = []
    for k in range(steps):
        pin()
        with torch.no_grad():
            act = net(obs["actor"].float())
        obs, _, dones, extras = env.step(act)
        to = extras.get("time_outs", torch.zeros(n, dtype=torch.bool)).bool()
        fell |= dones.bool() & ~to
        if k >= late:
            vel.append(torch.cat([robot.data.root_link_lin_vel_b[:, :2], robot.data.root_link_ang_vel_b[:, 2:3]], 1).clone())
    V = torch.stack(vel).mean(0)
    print(f"policy {a.ckpt}, {n} envs, {a.seconds:.0f} s, {'rough' if a.rough else 'flat'}, mean of last 4 s")
    print(f"{'group':7} {'cmd vx,vy,wz':>16} {'meas vx,vy,wz':>20} {'fell':>5}")
    for g, (name, vx, vy, wz) in enumerate(GROUPS):
        s = slice(g * a.envs_per, (g + 1) * a.envs_per)
        ok = ~fell[s]
        m = V[s][ok].mean(0) if ok.any() else torch.full((3,), float("nan"))
        print(f"{name:7} {vx:5.1f},{vy:4.1f},{wz:4.1f}   {m[0]:6.2f},{m[1]:6.2f},{m[2]:6.2f}   "
              f"{int(fell[s].sum())}/{a.envs_per}")


if __name__ == "__main__":
    main()
