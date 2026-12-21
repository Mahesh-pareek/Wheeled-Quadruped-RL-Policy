"""Reproduce a run's WHEEL ARMATURE inside the shared sim2sim evaluator.

The problem
-----------
`deploy.yaml` records stiffness / damping / effort_limit / saturation_effort /
velocity_limit per joint, but NOT armature.  The legs-only stage-1 task immobilises
the wheel by raising its armature (see `register.py`), so the deploy contract cannot
describe the physics that run trained in, and `scripts/eval_policy_dhav1w.py` rebuilds
the wheel from the stock MJCF.  It then reports ~0 m/s for a policy that walks at
2 m/s -- with no error and a full set of plots.

The fix
-------
The missing number is not actually missing: the trainer writes `params/env.yaml` next
to every checkpoint, and that dump DOES contain the wheel actuator's armature.  So
this reads the armature out of the run's own `env.yaml` and applies it to each model
the evaluator compiles.  Nothing is hardcoded and nothing detects "stage 1": a
legs-only run reproduces 20.0, an ordinary run reproduces the stock 0.01 and the patch
is a no-op.  Any future run that changes the value is reproduced too.

Used by `scripts/python-locked`, which lets the SHARED `scripts/eval_hs_dhav1w.sh`
run unmodified and still compute the right answer.
"""

from __future__ import annotations

import re                      # line-scan the env.yaml dump
from pathlib import Path       # locate params/env.yaml next to a checkpoint

WHEEL_JOINTS = ("FL_wheel_joint", "FR_wheel_joint", "RL_wheel_joint", "RR_wheel_joint")
_WHEEL_PATTERN = ".*_wheel_joint"

# Start of one actuator entry in the env.yaml actuator list.
_ENTRY = re.compile(r"^(\s*)-\s+target_names_expr:")
# `armature: <number>` inside an entry.
_ARM = re.compile(r"^\s*armature:\s*([-+0-9.eE]+)\s*$")


def armature_from_env_yaml(env_yaml: Path) -> float | None:
    """Wheel-actuator armature recorded in a run's `params/env.yaml`, or None.

    Parsed by line rather than with a YAML loader on purpose: the dump carries
    `!!python/object/apply:` tags, so `yaml.safe_load` refuses it and `unsafe_load`
    would execute constructors out of a file that lives in a results directory.
    A scan reads the one number without running anything.
    """
    try:
        lines = env_yaml.read_text().splitlines()
    except OSError:
        return None

    found: list[float] = []
    in_entry = False          # inside an actuator entry
    is_wheel = False          # ...and that entry targets the wheels
    indent = 0
    for line in lines:
        m = _ENTRY.match(line)
        if m:                                   # a new actuator entry begins
            in_entry, is_wheel, indent = True, False, len(m.group(1))
            continue
        if not in_entry:
            continue
        if line.strip() and not line.startswith(" " * (indent + 1)):
            in_entry = False                    # dedented out of the list
            continue
        if _WHEEL_PATTERN in line:
            is_wheel = True                     # this entry is the wheel actuator
        a = _ARM.match(line)
        if a and is_wheel:
            found.append(float(a.group(1)))
            in_entry = False                    # one armature per entry

    if not found:
        return None
    if len(set(found)) > 1:
        # Several articulations are dumped (e.g. delayed vs non-delayed). They must
        # agree, or the evaluator cannot know which one the policy trained under.
        raise RuntimeError(
            f"{env_yaml}: wheel armature is ambiguous ({sorted(set(found))}); "
            "refusing to guess which one the policy trained under."
        )
    return found[0]


def apply_to_model(model, armature: float) -> None:
    """Set the four wheel DOFs' armature on a compiled MjModel.

    Armature is that DOF's entry on the mass-matrix diagonal, which is exactly what
    `dataclasses.replace(actuator, armature=...)` produces on the training side --
    applied after compilation, because the evaluator compiles its own scene MJCF
    per terrain.
    """
    import mujoco

    for name in WHEEL_JOINTS:
        jid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, name)
        if jid < 0:
            raise RuntimeError(
                f"{name!r} is not in the evaluated scene, so the training wheel "
                "armature could NOT be reproduced; refusing to report numbers "
                "measured under different physics."
            )
        model.dof_armature[model.jnt_dofadr[jid]] = armature


def env_yaml_for(policy: str) -> Path:
    """`params/env.yaml` beside a checkpoint (`<run>/model_N.pt`)."""
    return Path(policy).resolve().parent / "params" / "env.yaml"


def install(policy: str) -> float | None:
    """Patch `_scene_load.load_model` to reproduce this policy's wheel armature.

    Call BEFORE the evaluator is imported: `eval_policy_dhav1w` and
    `sim2sim_mujoco_dhav1w` both do `from _scene_load import load_model`, which binds
    the function into their own namespace, so patching the definition site first means
    they import the patched version and no other module needs touching.

    Returns the armature applied, or None when it could not be determined.
    """
    import _scene_load

    env_yaml = env_yaml_for(policy)
    armature = armature_from_env_yaml(env_yaml)
    if armature is None:
        print(f"[wheel-lock] WARNING: no wheel armature found in {env_yaml} -- the "
              "evaluator will use the stock MJCF value. If this policy was trained "
              "with a modified wheel, these numbers are measured under the WRONG "
              "physics. Copy the run's params/ next to the checkpoint.")
        return None

    inner = _scene_load.load_model

    def load_model(*args, **kwargs):
        model = inner(*args, **kwargs)      # the shared loader, unchanged
        apply_to_model(model, armature)     # + the field deploy.yaml cannot carry
        return model

    _scene_load.load_model = load_model
    print(f"[wheel-lock] wheel armature {armature} (from {env_yaml.parent.parent.name}"
          f"/params/env.yaml) applied to every evaluated model")
    return armature
