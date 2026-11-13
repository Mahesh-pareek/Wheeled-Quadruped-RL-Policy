"""xTerra task definitions. Importing this module registers all tasks."""

from xterra_loco.mjlab import sim_speed as _sim_speed

_sim_speed.install()   # light post-step refresh; XT_SIM_FORWARD=full disables

import xterra_loco.mjlab.tasks.velocity.config.dhav1w  # noqa: F401,E402
