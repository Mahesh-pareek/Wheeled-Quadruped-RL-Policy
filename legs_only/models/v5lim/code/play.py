"""View a legs-only stage-1 policy in the mjlab viewer, WITH the wheel lock.

    python iterations/legs_v5lim/play.py xTerra-Mjlab-Velocity-LegsOnly-Dhav1w-Phase0 \
        --checkpoint-file iterations/legs_v5lim/ckpt_local/<run>/model_400.pt --num-envs 1

Why this exists: `scripts/eval_hs_dhav1w.sh` and `sim2sim_mujoco_dhav1w.py` rebuild
the wheel from deploy.yaml, which knows nothing about the stage-1 armature lock, so
they replay a stage-1 policy under STOCK wheel physics -- different physics from the
one it trained in, and the robot just stands there.  This launcher goes through
mjlab's own play path, which builds the env from `register.legs_only_cfg(play=True)`
and therefore keeps the lock.
"""

import pathlib      # path arithmetic independent of the current directory
import sys          # to edit the import path

HERE = pathlib.Path(__file__).resolve().parent           # .../iterations/legs_v5lim
ROOT = HERE.parents[1]                                   # repo root
sys.path.insert(0, str(HERE))                            # so `import register` works
sys.path.insert(1, str(ROOT))                            # so `import xterra_loco` works

import mjlab.tasks            # noqa: E402,F401  -- register mjlab's built-in tasks
import xterra_loco.mjlab.tasks  # noqa: E402,F401 -- register the shared xTerra tasks
import register               # noqa: E402,F401  -- registers OUR legs-only task

from mjlab.scripts.play import main  # noqa: E402

if __name__ == "__main__":
    main()
