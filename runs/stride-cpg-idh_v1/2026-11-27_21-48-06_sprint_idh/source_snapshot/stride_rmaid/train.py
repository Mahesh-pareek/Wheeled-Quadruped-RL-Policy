"""Train one PR #14 stage, with that stage's own source snapshot, as one of the four variants.

    XT_VARIANT=RMA python iterations/stride_rmaid/train.py --snapshot <dir> \
        --task xTerra-StrideControl-Dhav1w-v1 --warm_start <final_weights.pt> ...

``--snapshot`` is the stage's saved ``source_snapshot/stride_control`` folder
(PR #14 reproduces a stage with the code it originally ran). It is loaded as
``iterations.stride_control`` for this process only. Everything after it is
passed to the team's ``scripts/mjlab/train.py`` exactly like PR #14's
``scripts/stride_control/train.py``.
"""
import argparse
import importlib.util
import os
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

parser = argparse.ArgumentParser(add_help=False)
parser.add_argument("--snapshot", type=Path, default=ROOT / "iterations" / "stride_control")
parser.add_argument("--decimation", type=int)
known, rest = parser.parse_known_args()
if known.decimation is not None:
    os.environ["STRIDE_DECIMATION"] = str(known.decimation)
    rest += ["--decimation", str(known.decimation)]
sys.argv = [sys.argv[0]] + rest

snapshot = known.snapshot.resolve()
if not (snapshot / "env_cfg.py").exists():
    raise SystemExit(f"Not a stride_control source snapshot: {snapshot}")
spec = importlib.util.spec_from_file_location("iterations.stride_control", snapshot / "__init__.py",
                                              submodule_search_locations=[str(snapshot)])
package = importlib.util.module_from_spec(spec)
sys.modules["iterations.stride_control"] = package
spec.loader.exec_module(package)

import xterra_loco.mjlab.tasks  # noqa: E402,F401
from mjlab.tasks.registry import register_mjlab_task  # noqa: E402
from iterations.stride_control.env_cfg import env_cfg  # noqa: E402
from iterations.stride_control.runner import StrideRunner, runner_cfg  # noqa: E402
from iterations.stride_rmaid import envaug, variant  # noqa: E402
from iterations.stride_rmaid.runner import make_runner  # noqa: E402

rl_cfg = runner_cfg()
runner_cls = StrideRunner
if variant.AUGMENTED:
    rl_cfg.actor.class_name = "iterations.stride_rmaid.model:AugActorModel"
    runner_cls = make_runner(StrideRunner)
print(f"[rmaid] variant {variant.VARIANT} | snapshot {snapshot}", flush=True)
register_mjlab_task(task_id="xTerra-StrideControl-Dhav1w-v1",
                    env_cfg=envaug.augment(env_cfg()), play_env_cfg=envaug.augment(env_cfg(play=True)),
                    rl_cfg=rl_cfg, runner_cls=runner_cls)

if __name__ == "__main__":
    runpy.run_path(str(ROOT / "scripts" / "mjlab" / "train.py"), run_name="__main__")
