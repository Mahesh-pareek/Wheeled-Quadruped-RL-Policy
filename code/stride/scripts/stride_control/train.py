import runpy
import sys
import argparse
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

# The registry builds the sensor buffers before the generic trainer applies its
# CLI overrides. Match the contact history to that actual decimation.
_physics = argparse.ArgumentParser(add_help=False)
_physics.add_argument('--decimation', type=int)
_known, _ = _physics.parse_known_args()
if _known.decimation is not None:
    os.environ['STRIDE_DECIMATION'] = str(_known.decimation)

import xterra_loco.mjlab.tasks
from mjlab.tasks.registry import register_mjlab_task
from iterations.stride_control.env_cfg import env_cfg
from iterations.stride_control.runner import StrideRunner, runner_cfg

register_mjlab_task(task_id="xTerra-StrideControl-Dhav1w-v1",
    env_cfg=env_cfg(), play_env_cfg=env_cfg(play=True),
    rl_cfg=runner_cfg(), runner_cls=StrideRunner)

if __name__ == "__main__":
    runpy.run_path(str(ROOT / "scripts" / "mjlab" / "train.py"), run_name="__main__")
