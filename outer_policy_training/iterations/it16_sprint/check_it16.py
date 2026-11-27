"""it16 gate, CPU, small env count. Run with the run's env knobs plus
XT16_W_SPIN=1 to read the raw wheel pre-spin rate:

    XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 LEGS_WHEEL_ARMATURE=0.01 XT16_W_SPIN=1 \
    python iterations/it16_sprint/check_it16.py --src logs/runs/it11_b_600/model_600.pt

Checks, with the donor policy driving: the sprint share at reset, that every
sprint env holds one forward-only command through the 2.5 s resamples, the
sprint envs' time to 5 m/s, and wheel_touchdown_spin's per-second value for
sprint envs (finite, and its size for choosing XT16_W_SPIN).
"""

import argparse
import json
import os
import sys
from dataclasses import asdict

import torch

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from iterations.it10_heading.rl import GuardedRunner, heading_runner_cfg  # noqa: E402
from iterations.it16_sprint import env_cfg as E  # noqa: E402
from mjlab.envs import ManagerBasedRlEnv  # noqa: E402
from mjlab.rl import RslRlVecEnvWrapper  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--num_envs", type=int, default=16)
    ap.add_argument("--seconds", type=float, default=9.0)
    a = ap.parse_args()
    dev = "cpu"
    cfg = E.sprint_env_cfg()
    cfg.scene.num_envs = a.num_envs
    cfg.events.pop("push_robot", None)
    cfg.scene.terrain.max_init_terrain_level = 0
    cfg.commands["twist"].rel_sprint_envs = 0.5
    agent = heading_runner_cfg()
    env = RslRlVecEnvWrapper(ManagerBasedRlEnv(cfg=cfg, device=dev, render_mode=None),
                             clip_actions=agent.clip_actions)
    uw = env.unwrapped
    runner = GuardedRunner(env, asdict(agent), device=dev)
    runner.load(a.src, load_cfg={"actor": True}, strict=True, map_location=dev)
    policy = runner.get_inference_policy(device=dev)
    cmd = uw.command_manager.get_term("twist")
    uw.reset()
    obs = env.get_observations()
    sprint = cmd.is_sprint_env.clone()
    first = cmd.vel_command_b.clone()
    rm = uw.reward_manager
    spin_i = rm.active_terms.index("wheel_touchdown_spin") if "wheel_touchdown_spin" in rm.active_terms else None
    spin = torch.zeros(a.num_envs)
    held, t5 = True, torch.full((a.num_envs,), float("nan"))
    robot = uw.scene["robot"]
    steps = int(round(a.seconds / uw.step_dt))
    for k in range(steps):
        with torch.no_grad():
            obs, _, dones, _ = env.step(policy(obs))
        live = sprint & ~dones.bool()
        held &= bool(torch.allclose(cmd.vel_command_b[live], first[live]))
        vx = robot.data.root_link_lin_vel_b[:, 0]
        hit = live & torch.isnan(t5) & (vx > 5.0)
        t5[hit] = (k + 1) * uw.step_dt
        if spin_i is not None:
            spin += rm._step_reward[:, spin_i] / rm.get_term_cfg("wheel_touchdown_spin").weight
        sprint &= ~dones.bool()
    out = {
        "sprint_share_at_reset": round(float(cmd.is_sprint_env.float().mean()), 3),
        "sprint_cmd_vx": [round(float(v), 2) for v in first[cmd.is_sprint_env | sprint, 0]],
        "sprint_cmd_lat_yaw_zero": bool((first[sprint, 1:] == 0).all()),
        "sprint_cmd_held_through_resamples": held,
        "sprint_time_to_5mps_s": [round(float(v), 2) for v in t5[~torch.isnan(t5)]],
        "spin_per_s_sprint_envs": round(float(spin[sprint].mean()) / steps, 4) if spin_i is not None else None,
        "spin_finite": bool(torch.isfinite(spin).all()),
        "episode_length_s": cfg.episode_length_s,
    }
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
