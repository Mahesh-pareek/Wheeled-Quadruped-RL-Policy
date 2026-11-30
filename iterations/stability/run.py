"""Entry wrapper: run any of the three training trees' own entry scripts with the stability hooks installed.

    python iterations/stability/run.py <entry.py> [entry args...]

  gallop / slow net:  <entry.py> = iterations/train.py <module>      (the chain driver's call, unchanged)
  Stride (sprint, robust):          scripts/stride_control/train.py

Before the entry runs, mjlab.tasks.registry.register_mjlab_task is wrapped, so every task the entry registers gets
    env_cfg      = env_hooks.augment_env(env_cfg)
    play_env_cfg = env_hooks.augment_env(play_env_cfg, play=True)
    runner_cls   = learner.make_runner(idh.make_runner(runner_cls))
and no file of the training trees is edited. With no STAB_* / XT_IDH knob set, all three are the identity, so the
run is the tree's own run.
"""
import os
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def install(task_id=None):
    import mjlab.tasks.registry as reg
    from iterations.stability import env_hooks, idh, learner

    inner = reg.register_mjlab_task
    if getattr(inner, "_stab", False):
        return

    def register_mjlab_task(*args, **kwargs):
        tid = kwargs.get("task_id", args[0] if args else None)
        if task_id is not None and tid != task_id:      # only the task being trained gets the hooks
            return inner(*args, **kwargs)
        print(f"[stab] hooks on task {tid}", flush=True)
        if "env_cfg" in kwargs:
            kwargs["env_cfg"] = idh.augment_env(env_hooks.augment_env(kwargs["env_cfg"]))
        if kwargs.get("play_env_cfg") is not None:
            kwargs["play_env_cfg"] = env_hooks.augment_env(kwargs["play_env_cfg"], play=True)
        if "runner_cls" in kwargs:
            kwargs["runner_cls"] = learner.make_runner(idh.make_runner(kwargs["runner_cls"]))
        return inner(*args, **kwargs)

    register_mjlab_task._stab = True
    reg.register_mjlab_task = register_mjlab_task


if __name__ == "__main__":
    entry = Path(sys.argv[1]).resolve()
    # the tree root is the folder that holds iterations/ (gallop root, slow-net tree, Stride overlay)
    root = Path.cwd()
    sys.path.insert(0, str(root))
    task = None
    for i, a in enumerate(sys.argv):
        if a == "--task" and i + 1 < len(sys.argv):
            task = sys.argv[i + 1]
        elif a.startswith("--task="):
            task = a.split("=", 1)[1]
    if task is None:
        sys.exit("[stab] run.py needs the entry's --task argument")
    install(task)
    sys.argv = [str(entry)] + sys.argv[2:]
    os.environ.setdefault("STAB_ENTRY", str(entry))
    runpy.run_path(str(entry), run_name="__main__")
