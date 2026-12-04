from mjlab.tasks.registry import register_mjlab_task

from iterations.hard_conditions import apply as _hard  # no-op unless XTH_*/XTC_* knobs are set

from .env_cfg import heading_env_cfg
from .rl import GuardedRunner, heading_runner_cfg

TASK_ID = "xTerra-Mjlab-Velocity-Heading-Dhav1w-Phase1"

register_mjlab_task(
    task_id=TASK_ID,
    env_cfg=_hard(heading_env_cfg()),
    play_env_cfg=_hard(heading_env_cfg(play=True), play=True),
    rl_cfg=heading_runner_cfg(),
    runner_cls=GuardedRunner,
)
