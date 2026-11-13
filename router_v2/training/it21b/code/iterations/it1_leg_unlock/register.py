from mjlab.tasks.registry import register_mjlab_task

from .env_cfg import leg_unlock_env_cfg
from .rl import GuardedRunner, leg_unlock_runner_cfg

TASK_ID = "xTerra-Mjlab-Velocity-LegUnlock-Dhav1w-Phase1"

register_mjlab_task(
    task_id=TASK_ID,
    env_cfg=leg_unlock_env_cfg(),
    play_env_cfg=leg_unlock_env_cfg(play=True),
    rl_cfg=leg_unlock_runner_cfg(),
    runner_cls=GuardedRunner,
)
