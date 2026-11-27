"""Stride (PR #14) fine-tune with a next-state dynamics head on the actor's middle layer (it28). See dyn_runner.py."""
import argparse
import os
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

_physics = argparse.ArgumentParser(add_help=False)
_physics.add_argument('--decimation', type=int)
_known, _ = _physics.parse_known_args()
if _known.decimation is not None:
    os.environ['STRIDE_DECIMATION'] = str(_known.decimation)

import xterra_loco.mjlab.tasks  # noqa: E402,F401
from mjlab.tasks.registry import register_mjlab_task  # noqa: E402
from iterations.stride_control.env_cfg import env_cfg  # noqa: E402
from iterations.stride_control.runner import runner_cfg  # noqa: E402
from iterations.it28_dynamics.dyn_runner import DynamicsRunner  # noqa: E402

register_mjlab_task(task_id="xTerra-StrideDynamics-Dhav1w-v1",
    env_cfg=env_cfg(), play_env_cfg=env_cfg(play=True),
    rl_cfg=runner_cfg(), runner_cls=DynamicsRunner)

if __name__ == "__main__":
    runpy.run_path(str(ROOT / "scripts" / "mjlab" / "train.py"), run_name="__main__")
