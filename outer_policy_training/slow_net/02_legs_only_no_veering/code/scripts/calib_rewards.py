"""Roll a finished checkpoint at a fixed forward command and print each reward term's
per-episode sum, so new penalty weights can be chosen against directional_progress
instead of guessed.

    CKPT=<model.pt> CMD=4.0 [LEGS_*=...] python -I iterations/legs_v6w5/scripts/calib_rewards.py

Set the LEGS_W_* weights to -1 to read each new term at unit weight.  Sums include
dt (the numbers are per episode, not per step).  Also prints the mean yaw rate and
|yaw rate| so a yaw term can be sized against the measured bias.
"""
import os, sys, pathlib
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ.pop("MUJOCO_GL", None)
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(1, str(ROOT))

import torch, torch.nn as nn
import register
from mjlab.envs import ManagerBasedRlEnv

CKPT = os.environ["CKPT"]
CMD = float(os.environ.get("CMD", "4.0"))
STEPS = int(os.environ.get("STEPS", "400"))

cfg = register.legs_only_cfg(play=True)
cfg.scene.num_envs = 8
cfg.sim.render = None
env = ManagerBasedRlEnv(cfg, device="cpu")

sd = torch.load(CKPT, map_location="cpu", weights_only=False)["actor_state_dict"]
mlp = nn.Sequential(nn.Linear(360, 512), nn.ELU(), nn.Linear(512, 256), nn.ELU(),
                    nn.Linear(256, 128), nn.ELU(), nn.Linear(128, 16))
mlp.load_state_dict({k[len("mlp."):]: v for k, v in sd.items() if k.startswith("mlp.")})
mlp.eval()

robot = env.scene["robot"]
twist = env.command_manager.get_term("twist")
obs, _ = env.reset()
wz = []
for i in range(STEPS):
    twist.vel_command_b[:, 0] = CMD
    twist.vel_command_b[:, 1:] = 0.0
    with torch.no_grad():
        a = mlp(obs["actor"])
    obs, *_ = env.step(a)
    if i > STEPS // 4:
        wz.append(robot.data.root_link_ang_vel_b[:, 2].clone())
wz = torch.stack(wz)
print(f"\nckpt {pathlib.Path(CKPT).parent.name}/{pathlib.Path(CKPT).name}  cmd {CMD} m/s  {STEPS*0.02:.0f} s")
print(f"yaw rate:  mean {float(wz.mean()):+.3f}   mean|w| {float(wz.abs().mean()):.3f}   rms {float(wz.pow(2).mean().sqrt()):.3f}  rad/s")
print(f"{'term':28s} {'episode sum':>14s}")
for k, v in env.reward_manager._episode_sums.items():
    print(f"{k:28s} {float(v.mean()):+14.4f}")
