from mjlab.tasks.registry import register_mjlab_task

from iterations.it16_sprint.register import rl_cfg as it16_rl_cfg
from iterations.it16_sprint.rl import SprintRunner

from .env_cfg import fastcap_env_cfg

TASK_ID = "xTerra-Mjlab-Velocity-FastCap-Dhav1w-Phase1"

register_mjlab_task(
    task_id=TASK_ID,
    env_cfg=fastcap_env_cfg(),
    play_env_cfg=fastcap_env_cfg(play=True),
    rl_cfg=it16_rl_cfg,
    runner_cls=SprintRunner,
)
