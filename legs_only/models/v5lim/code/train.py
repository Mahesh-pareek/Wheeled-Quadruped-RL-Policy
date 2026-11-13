"""Launcher: register the legs-only task, then run the shared trainer unchanged.

    python iterations/legs_v5lim/train.py --task xTerra-Mjlab-Velocity-LegsOnly-Dhav1w-Phase0 \
        --num_envs 4096 --max_iterations 3000 --run_name legs_a

Run it from iterations/legs_v5lim/ (scripts/train_legs_only.sh does the cd) so the
trainer's relative `logs/` directory lands inside this folder, not in the shared one.
"""

import pathlib      # path arithmetic that does not depend on the current directory
import runpy        # lets us execute the shared train.py as if it were the main script
import sys          # to edit the import path and argv

HERE = pathlib.Path(__file__).resolve().parent           # .../iterations/legs_v5lim
ROOT = HERE.parents[1]                                   # repo root
sys.path.insert(0, str(HERE))                            # so `import register` finds our register.py
sys.path.insert(1, str(ROOT))                            # so `import xterra_loco` finds the shared package

import register  # noqa: E402,F401  -- side effect only: register_mjlab_task(...) runs at import

# Run the shared trainer in THIS process (single GPU).  A multi-GPU launch would
# start fresh worker processes that never import register.py, so use one GPU.
SHARED_TRAIN = ROOT / "scripts" / "mjlab" / "train.py"
sys.argv[0] = str(SHARED_TRAIN)                          # argparse prog name / error messages
runpy.run_path(str(SHARED_TRAIN), run_name="__main__")   # same as `python scripts/mjlab/train.py ...`
