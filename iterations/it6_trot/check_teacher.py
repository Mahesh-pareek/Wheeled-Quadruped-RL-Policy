"""Gate 1 for it6: does the trot teacher run in the real training env?

Runs the it1 training env (same physics, actuators and randomisation, pushes
off, flat ground) with every env pinned to a forward command, and reports the
cruise speed and fall rate for:

  roll      scripted rolling (the probe's stabilised baseline)
  trot      scripted rolling, then blend into the trot from 3 s to 4 s
  distill   baseline_v2 drives until 3 s, then blends into the trot -- the
            exact teacher the distillation stage labels with

    .venv/bin/python iterations/it6_trot/check_teacher.py --modes roll,trot,distill
"""

import argparse
import json
import os
import sys
import time
from dataclasses import asdict

import torch

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import iterations.it1_leg_unlock.register as it1  # noqa: E402
from iterations.it6_trot.teacher import TrotTeacher  # noqa: E402
from mjlab.envs import ManagerBasedRlEnv  # noqa: E402
from mjlab.rl import RslRlVecEnvWrapper  # noqa: E402
from mjlab.tasks.registry import load_env_cfg, load_rl_cfg, load_runner_cls  # noqa: E402

T_ROLL, T_BLEND, T_WHEEL_RAMP, T_MEAS0 = 3.0, 1.0, 1.5, 5.0
BASELINE = os.path.join(ROOT, "iterations/xterra_baseline_package/final.pt")


def make_env(num_envs, device, task=it1.TASK_ID, friction=None):
    cfg = load_env_cfg(task)
    cfg.scene.num_envs = num_envs
    cfg.scene.terrain.terrain_type = "plane"
    cfg.scene.terrain.terrain_generator = None
    cfg.events.pop("push_robot", None)
    if friction is not None:
        cfg.events["foot_friction"].params["ranges"] = tuple(friction)
    cfg.curriculum = {}
    agent_cfg = load_rl_cfg(task)
    env = RslRlVecEnvWrapper(ManagerBasedRlEnv(cfg=cfg, device=device, render_mode=None),
                             clip_actions=agent_cfg.clip_actions)
    return env, agent_cfg


def pin(cmd, vx):
    cmd.cfg.ranges.lin_vel_x = (vx, vx)
    cmd.cfg.ranges.lin_vel_y = (0.0, 0.0)
    cmd.cfg.ranges.ang_vel_z = (0.0, 0.0)
    for name in ("rel_standing_envs", "rel_heading_envs", "rel_forward_envs", "rel_world_envs",
                 "rel_atcap_envs", "rel_lowspeed_envs", "rel_probe_envs"):
        if hasattr(cmd.cfg, name):
            setattr(cmd.cfg, name, 0.0)
    cmd.cfg.heading_command = False
    cmd.vel_command_b[:, 0] = vx
    cmd.vel_command_b[:, 1:] = 0.0
    cmd.is_standing_env[:] = False


def run(env, mode, vx, seconds, baseline=None, sync=True):
    uw = env.unwrapped
    robot = uw.scene["robot"]
    cmd = uw.command_manager.get_term("twist")
    dt = uw.step_dt
    teacher = TrotTeacher(robot.joint_names, uw.num_envs, uw.device, policy_dt=dt)
    uw.reset()
    pin(cmd, vx)
    obs = env.get_observations()
    t_env = torch.zeros(uw.num_envs, device=uw.device)
    falls, speeds, drift = 0, [], []
    for k in range(int(round(seconds / dt))):
        pin(cmd, vx)
        if mode == "roll":
            blend = torch.zeros_like(t_env)
        else:
            blend = ((t_env - T_ROLL) / T_BLEND).clamp(0.0, 1.0)
        if mode == "distill":
            wheel_cap = None
        else:
            wheel_cap = teacher.wheel_target * (t_env / T_WHEEL_RAMP).clamp(max=1.0)
        a = teacher.act(blend, robot.data.joint_pos, robot.data.projected_gravity_b,
                        robot.data.root_link_ang_vel_b, wheel_cap=wheel_cap, sync=sync)
        if mode == "distill":
            with torch.no_grad():
                a_base = baseline(obs)
            a = torch.lerp(a_base, a, blend[:, None])
        obs, _, dones, _ = env.step(a)
        t_env += dt
        done = dones.bool()
        terminated = uw.termination_manager.terminated & done
        if k * dt >= T_MEAS0:
            falls += int(terminated.sum())
            live = ~done
            speeds.append(robot.data.root_link_lin_vel_b[live, 0])
            drift.append(robot.data.root_link_lin_vel_b[live, 1].abs())
        t_env[done] = 0.0
        teacher.reset(done.nonzero().flatten())
    v = torch.cat(speeds)
    meas_s = seconds - T_MEAS0
    return {
        "mode": mode, "sync": sync, "cmd_vx": vx,
        "cruise_vx_mean": round(float(v.mean()), 3),
        "cruise_vx_p10": round(float(v.quantile(0.1)), 3),
        "cruise_vx_p90": round(float(v.quantile(0.9)), 3),
        "lateral_v_mean": round(float(torch.cat(drift).mean()), 3),
        "falls_per_env_min": round(falls / uw.num_envs / (meas_s / 60.0), 3),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modes", default="roll,trot,distill")
    ap.add_argument("--vx", type=float, default=4.0)
    ap.add_argument("--num-envs", type=int, default=32)
    ap.add_argument("--seconds", type=float, default=12.0)
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--no-sync", action="store_true")
    ap.add_argument("--out", default=os.path.join(ROOT, "results/feasibility/it6_teacher_check.json"))
    a = ap.parse_args()
    env, agent_cfg = make_env(a.num_envs, a.device)
    baseline = None
    if "distill" in a.modes:
        runner = load_runner_cls(it1.TASK_ID)(env, asdict(agent_cfg), device=a.device)
        runner.load(BASELINE, load_cfg={"actor": True}, strict=True, map_location=a.device)
        baseline = runner.get_inference_policy(device=a.device)
    results = []
    for mode in a.modes.split(","):
        t0 = time.time()
        res = run(env, mode, a.vx, a.seconds, baseline, sync=not a.no_sync)
        res["wall_s"] = round(time.time() - t0, 1)
        print("CHECK", json.dumps(res), flush=True)
        results.append(res)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w") as f:
        json.dump(results, f, indent=2)


if __name__ == "__main__":
    main()
