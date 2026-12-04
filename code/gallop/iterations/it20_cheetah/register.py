import os

from mjlab.tasks.registry import register_mjlab_task

from iterations.hard_conditions import apply as _hard  # no-op unless XTH_* knobs are set

from iterations.it16_sprint.register import rl_cfg
from iterations.it16_sprint.rl import SprintRunner

from .env_cfg import cheetah_env_cfg

TASK_ID = "xTerra-Mjlab-Velocity-Cheetah-Dhav1w-Phase1"

# XT20_ARCH=simba swaps actor and critic for models.SimbaModel, XT20_SIMBA=<width>x<blocks>
# with obs normalization on; mlp keeps it16's ELU MLP.
if os.environ.get("XT20_ARCH", "mlp") == "simba":
    dims = tuple(int(x) for x in os.environ.get("XT20_SIMBA", "256x2").split("x"))
    for part in (rl_cfg.actor, rl_cfg.critic):
        part.class_name = "iterations.it20_cheetah.models:SimbaModel"
        part.hidden_dims = dims
        part.obs_normalization = True

register_mjlab_task(
    task_id=TASK_ID,
    env_cfg=_hard(cheetah_env_cfg()),
    play_env_cfg=_hard(cheetah_env_cfg(play=True), play=True),
    rl_cfg=rl_cfg,
    runner_cls=SprintRunner,
)
