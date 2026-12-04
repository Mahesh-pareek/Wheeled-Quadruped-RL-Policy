from mjlab.tasks.registry import register_mjlab_task

from .env_cfg import straight_env_cfg
from .rl import GuardedRunner, straight_runner_cfg

TASK_ID = "xTerra-Mjlab-Velocity-Straight-Dhav1w-Phase1"

register_mjlab_task(
    task_id=TASK_ID,
    env_cfg=straight_env_cfg(),
    play_env_cfg=straight_env_cfg(play=True),
    rl_cfg=straight_runner_cfg(),
    runner_cls=GuardedRunner,
)
