"""Register the isolated motion comparison. This file does not submit a job."""
import argparse
import hashlib
import os
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
parser = argparse.ArgumentParser(add_help=False)
parser.add_argument("--decimation", type=int)
parser.add_argument("--warm_start")
known, _ = parser.parse_known_args()
if known.decimation:
    os.environ["STRIDE_DECIMATION"] = str(known.decimation)
if not known.warm_start or hashlib.sha256(Path(known.warm_start).read_bytes()).hexdigest() != os.environ.get("MOTION_PARENT_SHA256"):
    raise ValueError("Explicit reviewed warm-start file/hash required before constructing an environment")

import xterra_loco.mjlab.tasks
from mjlab.tasks.registry import register_mjlab_task
from iterations.motion_control.config import motor_objective
from iterations.motion_control.env_cfg import env_cfg
from iterations.motion_control.runner import MotionRunner
from iterations.stride_control.runner import runner_cfg

ppo_cfg = runner_cfg()
ppo_cfg.actor.class_name = "iterations.actuator_control.aligned_model:AlignedMLPModel"
if motor_objective() == "frequency":
    ppo_cfg.algorithm.class_name = "iterations.constraint_control.algorithm:ConstraintPPO"
# Otherwise keep the original PPO class and its exact inherited behavior.
register_mjlab_task(task_id="xTerra-MotionControl-Dhav1w-v1", env_cfg=env_cfg(),
    play_env_cfg=env_cfg(play=True), rl_cfg=ppo_cfg, runner_cls=MotionRunner)
if __name__ == "__main__":
    runpy.run_path(str(ROOT / "scripts/mjlab/train.py"), run_name="__main__")
