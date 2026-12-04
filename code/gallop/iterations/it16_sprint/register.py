import os

from mjlab.tasks.registry import register_mjlab_task

from iterations.hard_conditions import apply as _hard  # no-op unless XTH_* knobs are set

from iterations.it10_heading.rl import heading_runner_cfg

from .env_cfg import sprint_env_cfg
from .rl import SprintRunner

TASK_ID = "xTerra-Mjlab-Velocity-Sprint-Dhav1w-Phase1"

# Warm-start shock: the adaptive schedule starts at 1e-3 and only reaches its
# floor partway through the first update, which moved it11_b600's action mean
# by MSE 0.074 in one iteration (anchor log, 16-env local run). Start lower.
rl_cfg = heading_runner_cfg("mjlab/dhav1w/it16_sprint")
rl_cfg.algorithm.learning_rate = float(os.environ.get("XT16_LR", "1e-4"))

register_mjlab_task(
    task_id=TASK_ID,
    env_cfg=_hard(sprint_env_cfg()),
    play_env_cfg=_hard(sprint_env_cfg(play=True), play=True),
    rl_cfg=rl_cfg,
    runner_cls=SprintRunner,
)
