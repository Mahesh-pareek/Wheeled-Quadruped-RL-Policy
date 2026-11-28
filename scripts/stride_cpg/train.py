"""Register xTerra-StrideCpg-Dhav1w-v1 and run the generic mjlab trainer.

Example (S0 base, from scratch):
  STRIDE_PROFILE=mixed STRIDE_SPEED_CAP=9.5 XT_REAL=1 python scripts/stride_cpg/train.py \
      --task xTerra-StrideCpg-Dhav1w-v1 --num_envs 4096 --max_iterations 3000 --run_name s0_base \
      --headless --logger tensorboard

XT_VARIANT=IDH adds the Intrinsic Dynamics Head (iterations/stride_cpg/idh.py); default K = plain PPO.
"""
import argparse
import os
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

_physics = argparse.ArgumentParser(add_help=False)
_physics.add_argument("--decimation", type=int)
_known, _ = _physics.parse_known_args()
if _known.decimation is not None:
    os.environ["STRIDE_DECIMATION"] = str(_known.decimation)

import xterra_loco.mjlab.tasks  # noqa: E402,F401
from mjlab.tasks.registry import register_mjlab_task  # noqa: E402
from iterations.stride_cpg.env_cfg import env_cfg  # noqa: E402
from iterations.stride_cpg.runner import CpgRunner, runner_cfg  # noqa: E402

rl_cfg, runner_cls = runner_cfg(), CpgRunner
make_env = env_cfg
if os.environ.get("XT_VARIANT", "K").upper() != "K":
    from iterations.stride_cpg.idh import ACTOR_CLASS, CpgIdhRunner  # noqa: E402
    from iterations.stride_rmaid import envaug, variant  # noqa: E402
    rl_cfg.actor.class_name = ACTOR_CLASS
    runner_cls = CpgIdhRunner
    make_env = lambda play=False: envaug.augment(env_cfg(play=play))  # noqa: E731
    print(f"[stride-cpg] variant {variant.VARIANT}", flush=True)

register_mjlab_task(task_id="xTerra-StrideCpg-Dhav1w-v1",
    env_cfg=make_env(), play_env_cfg=make_env(play=True),
    rl_cfg=rl_cfg, runner_cls=runner_cls)

if __name__ == "__main__":
    runpy.run_path(str(ROOT / "scripts" / "mjlab" / "train.py"), run_name="__main__")
