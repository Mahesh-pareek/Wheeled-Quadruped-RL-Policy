"""Combined-command check: yaw and lateral commands WHILE driving forward.

The shared `scripts/eval_hs_dhav1w.sh` sweeps each axis on its own (yaw only at
vx = 0), so it cannot show controllability at speed.  This drives the shared
evaluator's own rollout/summary functions with combined commands, on flat ground,
under stock physics, reading the policy contract from submission/deploy.yaml.

    python legs_only/scripts/eval_yaw_at_speed.py [submission/final.pt]
"""

import argparse
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]       # repo root
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT)]

import mujoco                                            # noqa: E402
import numpy as np                                       # noqa: E402

import eval_policy_dhav1w as E                           # noqa: E402

COMMANDS = [(1.0, 0.0, 0.5), (2.5, 0.0, 0.0), (2.5, 0.0, 0.5),
            (2.5, 0.0, -0.5), (2.5, 0.0, 1.0), (2.5, 0.5, 0.0)]


def main() -> None:
    policy = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "submission" / "final.pt")
    ap = argparse.ArgumentParser()
    E.add_actuator_args(ap)
    act_args = ap.parse_args([])
    rt = E.build_runtime("final", policy, None, False, None,
                         height_min=E.HEIGHT_MIN, actuator_args=act_args)
    rt.spawn_yaw = 0.0
    scene = E.scenebuild.resolve_scene(E.terrain_to_token("flat", 0.08, 0.06))
    model = E.load_model(str(scene), 0.0, 0.10)
    data = mujoco.MjData(model)
    idx = E.index_model(model)
    for cmd in COMMANDS:
        log = E.rollout(model, data, rt, idx, np.array(cmd, dtype=np.float32), 8.0)
        s = E.summarize(log, cmd, idx.mass, idx.wheel_radius, rt.policy_dt, 2.5)
        print(f"cmd vx={cmd[0]:+.1f} vy={cmd[1]:+.1f} wz={cmd[2]:+.1f} -> "
              f"vx {s['vx_mean']:+.2f}  vy {s['vy_mean']:+.2f}  wz {s['yaw_mean']:+.2f}  "
              f"fell={s['fell']}")


if __name__ == "__main__":
    main()
