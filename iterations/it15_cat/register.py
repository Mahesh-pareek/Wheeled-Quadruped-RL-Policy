from mjlab.tasks.registry import register_mjlab_task

from iterations.it10_heading.rl import heading_runner_cfg
from iterations.it14_hwlimits.env_cfg import hwlimits_env_cfg

from .cat import CatRunner

TASK_ID = "xTerra-Mjlab-Velocity-Cat-Dhav1w-Phase1"

register_mjlab_task(
    task_id=TASK_ID,
    env_cfg=hwlimits_env_cfg(),
    play_env_cfg=hwlimits_env_cfg(play=True),
    rl_cfg=heading_runner_cfg("mjlab/dhav1w/it15_cat"),
    runner_cls=CatRunner,
)
