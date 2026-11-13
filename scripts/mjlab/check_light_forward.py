#!/usr/bin/env python3
"""Check that the light post-step refresh (xterra_loco/mjlab/sim_speed.py) gives the
same observations as mjlab's full sim.forward(), and time both.

    XT_SIM_FORWARD=full python scripts/mjlab/check_light_forward.py [--task ...] [--num_envs 2048]

Runs the decimation loop without env.step's final forward (a real post-step state,
derived quantities one substep stale), then evaluates every observation term with no
refresh, after the light refresh and after the full forward, on the same qpos/qvel.
Exit code 0 = every term identical (max |diff| < 1e-6).
"""
import argparse
import os
import sys
import time

os.environ["XT_SIM_FORWARD"] = "full"   # build the env with mjlab's own forward

import torch  # noqa: E402
import warp as wp  # noqa: E402
import mujoco_warp as mjw  # noqa: E402
import mjlab.tasks  # noqa: F401,E402
import xterra_loco.mjlab.tasks  # noqa: F401,E402
from mjlab.envs import ManagerBasedRlEnv  # noqa: E402
from mjlab.tasks.registry import load_env_cfg  # noqa: E402
from xterra_loco.mjlab.sim_speed import light_forward  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--task", default="xTerra-Mjlab-Velocity-HighSpeed-Dhav1w-Phase1")
ap.add_argument("--num_envs", type=int, default=2048)
ap.add_argument("--warm_steps", type=int, default=60)
args = ap.parse_args()

cfg = load_env_cfg(args.task)
cfg.scene.num_envs = args.num_envs
env = ManagerBasedRlEnv(cfg=cfg, device="cuda:0")
sim, om = env.sim, env.observation_manager
env.reset()
gen = torch.Generator(device="cuda:0").manual_seed(0)
dim = env.action_manager.total_action_dim
act = lambda: 0.3 * torch.randn(args.num_envs, dim, device="cuda:0", generator=gen)  # noqa: E731
for _ in range(args.warm_steps):
    env.step(act())


def terms():
    sim.sense()
    out = {}
    for g in om._group_obs_term_names:
        for n, tc in zip(om._group_obs_term_names[g], om._group_obs_term_cfgs[g]):
            out[f"{g}.{n}"] = tc.func(env, **tc.params).clone()
    return out


env.action_manager.process_action(act())
for _ in range(cfg.decimation):
    env.action_manager.apply_action()
    env.scene.write_data_to_sim()
    sim.step()
    env.scene.update(dt=env.physics_dt)
stale = terms()
with wp.ScopedDevice(sim.wp_device):
    light_forward(sim.wp_model, sim.wp_data)
lit = terms()
with wp.ScopedDevice(sim.wp_device):
    mjw.forward(sim.wp_model, sim.wp_data)
full = terms()
bad = 0
for k in full:
    dl = (full[k] - lit[k]).abs().max().item()
    ds = (full[k] - stale[k]).abs().max().item()
    bad += dl >= 1e-6
    print(f"{k:34s} light {dl:.2e}   no-refresh {ds:.2e}{'   <-- DIFFERS' if dl >= 1e-6 else ''}")
with wp.ScopedDevice(sim.wp_device):
    graphs = {}
    for name, fn in (("full forward", mjw.forward), ("light refresh", light_forward)):
        with wp.ScopedCapture() as c:
            fn(sim.wp_model, sim.wp_data)
        graphs[name] = c.graph
    for name, g in graphs.items():
        for _ in range(5):
            wp.capture_launch(g)
        wp.synchronize()
        t = time.perf_counter()
        for _ in range(50):
            wp.capture_launch(g)
        wp.synchronize()
        print(f"{name}: {1000 * (time.perf_counter() - t) / 50:.2f} ms per call ({args.num_envs} envs)")
print("IDENTICAL" if not bad else f"{bad} term(s) differ")
sys.exit(1 if bad else 0)
