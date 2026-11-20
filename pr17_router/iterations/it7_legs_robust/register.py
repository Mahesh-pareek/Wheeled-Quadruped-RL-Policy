from mjlab.tasks.registry import register_mjlab_task

from .env_cfg import legs_robust_env_cfg
from .rl import CriticWarmupRunner, legs_robust_runner_cfg

TASK_ID = "xTerra-Mjlab-Velocity-LegsRobust-Dhav1w-Phase1"

register_mjlab_task(
    task_id=TASK_ID,
    env_cfg=legs_robust_env_cfg(),
    play_env_cfg=legs_robust_env_cfg(play=True),
    rl_cfg=legs_robust_runner_cfg(),
    runner_cls=CriticWarmupRunner,
)
