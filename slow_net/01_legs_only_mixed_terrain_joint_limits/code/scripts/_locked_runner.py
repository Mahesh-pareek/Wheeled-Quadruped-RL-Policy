"""Run a shared eval script with this policy's wheel armature reproduced.

Invoked by `scripts/python-locked`, never directly.  argv is exactly what the shared
`scripts/eval_hs_dhav1w.sh` would have handed to `python`:

    _locked_runner.py  <repo>/scripts/eval_policy_dhav1w.py  --policy <ckpt.pt> ...
"""

import pathlib      # resolve the repo layout from the script path we were handed
import runpy        # execute the shared script as if it were __main__
import sys          # argv rewriting and import path

HERE = pathlib.Path(__file__).resolve().parent          # .../iterations/legs_v5lim/scripts
MINE = HERE.parent                                      # .../iterations/legs_v5lim

if len(sys.argv) < 2:
    raise SystemExit("usage: python-locked <script.py> [args...]")

script = pathlib.Path(sys.argv[1]).resolve()            # the shared script to run
ROOT = script.parent.parent                             # <repo>/scripts/x.py -> <repo>

sys.path.insert(0, str(script.parent))                  # the shared eval modules
sys.path.insert(1, str(ROOT))                           # so `xterra_loco` resolves
sys.path.insert(2, str(MINE))                           # so `wheel_lock` resolves

import wheel_lock  # noqa: E402

# The checkpoint under test.  `eval_policy_dhav1w.py` spells it `--policy`;
# `sim2sim_mujoco_dhav1w.py` also accepts the short `-p`, so both are matched or the
# armature is silently skipped on the single-rollout driver.
policy = None
for i, a in enumerate(sys.argv):
    if a in ("--policy", "-p") and i + 1 < len(sys.argv):
        policy = sys.argv[i + 1]
    elif a.startswith("--policy="):
        policy = a.split("=", 1)[1]

if policy is None:
    print("[wheel-lock] WARNING: no --policy in the command line, so the training "
          "wheel armature cannot be looked up; running with stock physics.")
else:
    # Must happen BEFORE the shared script is executed, so that its
    # `from _scene_load import load_model` binds the patched function.
    wheel_lock.install(policy)

sys.argv = sys.argv[1:]                                 # the script sees its own argv
runpy.run_path(str(script), run_name="__main__")        # the shared script, unmodified
