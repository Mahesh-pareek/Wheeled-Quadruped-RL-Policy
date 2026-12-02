"""Entry wrapper for the IDH gallop stages: runs iterations/train.py with the Intrinsic Dynamics Head installed.

    python iterations/idh_run.py iterations/train.py <train.py arguments>      (scripts/chain/chain_stage.sh does this
                                                                                when XT_PY_ENTRY is set to it)

Before train.py runs, mjlab.tasks.registry.register_mjlab_task is wrapped so the task being trained (--task) gets
    env_cfg    = idh.augment_env(env_cfg)       an extra observation group for the torque targets (not an actor input)
    runner_cls = idh.make_runner(runner_cls)    the training-only torque head, its loss and the dynamics reward
With XT_IDH unset both are the identity, so the run is train.py's own run. The actor and critic are unchanged.

XT_QUIET_OVERFLOW=1 turns off mujoco_warp's per-step overflow printout (Option.warn_overflow). It only stops the
printing: contacts and physics are the same, and the per-world overflow flags are still set.
"""
import os
import runpy
import sys
from pathlib import Path


def install(task_id):
    import mjlab.tasks.registry as reg
    from iterations import idh

    inner = reg.register_mjlab_task

    def register_mjlab_task(*args, **kwargs):
        tid = kwargs.get("task_id", args[0] if args else None)
        if tid != task_id:
            return inner(*args, **kwargs)
        if "env_cfg" in kwargs:
            kwargs["env_cfg"] = idh.augment_env(kwargs["env_cfg"])
        if "runner_cls" in kwargs:
            kwargs["runner_cls"] = idh.make_runner(kwargs["runner_cls"])
        print(f"[idh_run] task {tid}: IDH {'on' if idh.ENABLED else 'off'}", flush=True)
        return inner(*args, **kwargs)

    reg.register_mjlab_task = register_mjlab_task

    if os.environ.get("XT_QUIET_OVERFLOW", "0") == "1":
        import mujoco_warp
        put = mujoco_warp.put_model

        def put_model(*a, **k):
            m = put(*a, **k)
            m.opt.warn_overflow = False
            return m

        mujoco_warp.put_model = put_model
        try:
            import mjlab.sim.sim as S
            if getattr(S, "mjwarp", None) is mujoco_warp:
                pass                                   # mjlab calls mjwarp.put_model through the module: patched above
        except Exception:
            pass
        print("[idh_run] mujoco_warp overflow printout off", flush=True)


if __name__ == "__main__":
    entry = Path(sys.argv[1]).resolve()
    sys.path.insert(0, str(Path.cwd()))
    task = None
    for i, a in enumerate(sys.argv):
        if a == "--task" and i + 1 < len(sys.argv):
            task = sys.argv[i + 1]
        elif a.startswith("--task="):
            task = a.split("=", 1)[1]
    if task is None:
        sys.exit("[idh_run] needs train.py's --task argument")
    install(task)
    sys.argv = [str(entry)] + sys.argv[2:]
    runpy.run_path(str(entry), run_name="__main__")
