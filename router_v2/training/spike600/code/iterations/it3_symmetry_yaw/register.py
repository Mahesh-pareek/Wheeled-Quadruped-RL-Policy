from mjlab.tasks.registry import register_mjlab_task

from iterations.it1_leg_unlock.rl import GuardedRunner

from .env_cfg import symmetry_yaw_env_cfg
from .rl import symmetry_runner_cfg

TASK_ID = "xTerra-Mjlab-Velocity-SymmetryYaw-Dhav1w-Phase1"

register_mjlab_task(
    task_id=TASK_ID,
    env_cfg=symmetry_yaw_env_cfg(),
    play_env_cfg=symmetry_yaw_env_cfg(play=True),
    rl_cfg=symmetry_runner_cfg(),
    runner_cls=GuardedRunner,
)
