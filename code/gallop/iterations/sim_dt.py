"""Finer training physics (XT_DT knob).

    XT_DT   physics timestep [s], e.g. 0.0025. Decimation is rescaled so the policy still runs at the
            same rate (5 ms x 4 = 20 ms -> 2.5 ms x 8). Contact-sensor histories that were sized to the old
            decimation (one entry per physics substep) are resized to the new one, so first-contact
            impact peaks are not dropped.

Why: mjlab's 5 ms implicitfast physics cannot simulate a fast sprint; Stride v3 manages ~4.3 m/s
there but ~8 m/s at 2.5 ms. Every policy in this chain plateaus at 4.8-5.5 m/s.
"""

import os


def apply(cfg, play: bool = False):
    dt = os.environ.get("XT_DT")
    if not dt:
        return cfg
    dt = float(dt)
    old_dec = int(cfg.decimation)
    policy_dt = cfg.sim.mujoco.timestep * old_dec
    new_dec = int(round(policy_dt / dt))
    assert abs(new_dec * dt - policy_dt) < 1e-9, (policy_dt, dt)
    cfg.sim.mujoco.timestep = dt
    cfg.decimation = new_dec
    for s in cfg.scene.sensors or ():
        if getattr(s, "history_length", None) == old_dec:
            s.history_length = new_dec
    print(f"[sim_dt] timestep {dt} decimation {old_dec} -> {new_dec} (policy dt {policy_dt})", flush=True)
    return cfg
