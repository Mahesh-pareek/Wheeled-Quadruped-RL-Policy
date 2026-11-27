"""Parity: the TorchScript deploy module vs the training env (same checkpoint, same observations).

Each step: the env's actor observation (444) -> trained MLP -> env step; the first 360 values -> deploy
module -> 16 actions. Compares the module's actions with the env's target_equivalent_action after the
step, and the module's internal heading + cpg history with the env's observation columns 360..443.
"""
import argparse
import os
import sys
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import torch  # noqa: E402
import xterra_loco.mjlab.tasks  # noqa: E402,F401
from mjlab.envs import ManagerBasedRlEnv  # noqa: E402
from mjlab.rl import RslRlVecEnvWrapper  # noqa: E402

from iterations.stride_cpg import terms  # noqa: E402
from iterations.stride_cpg.deploy import build  # noqa: E402
from iterations.stride_cpg.env_cfg import env_cfg  # noqa: E402
from iterations.stride_cpg.runner import CpgRunner, runner_cfg  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--checkpoint", required=True)
ap.add_argument("--steps", type=int, default=150)
args = ap.parse_args()
gait = os.environ.get("STRIDE_CPG_GAIT", "free")

cfg = env_cfg()
cfg.scene.num_envs = 1
cfg.curriculum = {}
cfg.scene.terrain.terrain_type = "plane"
cfg.scene.terrain.terrain_generator = None
for name in list(cfg.events):
    if "push" in name:
        del cfg.events[name]
env = ManagerBasedRlEnv(cfg=cfg, device="cpu")
venv = RslRlVecEnvWrapper(env, clip_actions=runner_cfg().clip_actions)
runner = CpgRunner(venv, asdict(runner_cfg()), device="cpu")
runner.load(args.checkpoint, load_cfg={"actor": True}, strict=True, map_location="cpu")
policy = runner.get_inference_policy(device="cpu")
module = build(args.checkpoint, gait)

obs = venv.get_observations()
# warm up 20 steps in the env, then copy its oscillator / heading / history state into the module
for _ in range(20):
    h = env._stride_heading if hasattr(env, "_stride_heading") else None
    prev = (h["integral"][:1].clone(), h["filtered"][:1].clone()) if h else None
    with torch.no_grad():
        obs, _, _, _ = venv.step(policy(obs))
actor = obs["actor"] if hasattr(obs, "keys") else obs
core = module.core
for i, leg in enumerate(("FL", "FR", "RL", "RR")):
    term = env.action_manager.get_term(f"Pos_{leg}")
    core.r[i] = term.r[0]
    core.theta[i] = term.theta[0]
core.history.copy_(actor[:, 372:444])
core.started.fill_(True)
module.integral.copy_(prev[0])   # heading filter state before this observation's update
module.filtered.copy_(prev[1])
module.feature_history.copy_(actor[:, 360:372])
module.started.fill_(True)
# the module shifts its histories before use, so step it back one frame
core.history.copy_(torch.cat([core.history[:, :12], core.history[:, :60]], dim=1))
module.feature_history.copy_(torch.cat([module.feature_history[:, :2], module.feature_history[:, :10]], dim=1))
worst_a, worst_h = 0.0, 0.0
for k in range(args.steps):
    actor = obs["actor"] if hasattr(obs, "keys") else obs
    with torch.no_grad():
        out = module(actor[:, :360].clone())
        hist = torch.cat([module.feature_history, module.core.history], dim=1)
        worst_h = max(worst_h, float((hist - actor[:, 360:]).abs().max()))
        obs, _, dones, _ = venv.step(policy(obs))
    ref = terms.target_equivalent_action(env)
    worst_a = max(worst_a, float((out - ref).abs().max()))
    if k in (0, 1, 2, 10, args.steps - 1):
        print(f"step {k}: max|action diff| {float((out - ref).abs().max()):.2e}  max|hist diff| so far {worst_h:.2e}")
    if bool(dones.any()):
        print("episode ended at step", k)
        break
print(f"WORST action diff {worst_a:.2e}, WORST heading/cpg history diff {worst_h:.2e}")
