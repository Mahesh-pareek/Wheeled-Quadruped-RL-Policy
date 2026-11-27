"""Launcher: register the legs-only task, then run the starter trainer unchanged.

    python gallop_chain/legs_only_trainer/train.py --task xTerra-Mjlab-Velocity-LegsOnly-Dhav1w-Phase0 \
        --num_envs 4096 --max_iterations 3000 --run_name legs_a

Run it from gallop_chain/legs_only_trainer/ so the trainer's relative logs/ folder lands here.
"""

import pathlib
import runpy
import sys

HERE = pathlib.Path(__file__).resolve().parent  
ROOT = HERE.parents[1]  
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(ROOT)) 

import register 

SHARED_TRAIN = ROOT / "scripts" / "mjlab" / "train.py"
sys.argv[0] = str(SHARED_TRAIN)
runpy.run_path(str(SHARED_TRAIN), run_name="__main__")