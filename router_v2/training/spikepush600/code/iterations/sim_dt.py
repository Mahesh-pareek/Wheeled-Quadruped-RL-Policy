"""Physics step override (XT_SIM_DT, default off).

mjlab's default is implicitfast at 5 ms / decimation 4. That step cannot reproduce sprints the scoring
backtester (RK4, 5 ms) shows: Stride v3 at cmd 8.5 holds 8.70 best-2 s in the backtester, 6.39 with
implicitfast 5 ms, 8.44 with implicitfast 2.5 ms; in mjlab at 2.5 ms / decimation 8 its best-2 s rose
5.2 -> 8.05 (measured 2026-11-13).

XT_SIM_DT=0.0025 sets the timestep, keeps the 0.02 s policy period (decimation = 0.02 / dt) and rescales every
delayed actuator's lag range (counted in PHYSICS steps: 1-4 steps = 5-20 ms at 5 ms) so the delay in seconds
is unchanged. Contact-sensor histories are re-raised to the decimation window by scripts/mjlab/train.py.
"""
import dataclasses
import os

SIM_DT = float(os.environ.get("XT_SIM_DT", "0") or 0)


def apply(cfg, play: bool = False):
    if SIM_DT <= 0:
        return cfg
    old_dt = float(cfg.sim.mujoco.timestep)
    period = old_dt * int(cfg.decimation)
    dec = int(round(period / SIM_DT))
    assert abs(dec * SIM_DT - period) < 1e-9, f"XT_SIM_DT {SIM_DT} does not divide the {period} s policy period"
    k = old_dt / SIM_DT
    cfg.sim.mujoco.timestep = SIM_DT
    cfg.decimation = dec
    n = 0
    for entity in (cfg.scene.entities or {}).values():
        art = getattr(entity, "articulation", None)
        acts = getattr(art, "actuators", None)
        if not acts:
            continue
        new = []
        for act in acts:
            if hasattr(act, "delay_min_lag") and hasattr(act, "delay_max_lag") and act.delay_max_lag > 0:
                act = dataclasses.replace(act, delay_min_lag=int(round(act.delay_min_lag * k)),
                                          delay_max_lag=int(round(act.delay_max_lag * k)))
                n += 1
            new.append(act)
        try:
            art.actuators = tuple(new) if isinstance(acts, tuple) else new
        except dataclasses.FrozenInstanceError:
            entity.articulation = dataclasses.replace(art, actuators=tuple(new) if isinstance(acts, tuple) else new)
    print(f"[sim_dt] timestep {old_dt} -> {SIM_DT}, decimation {dec}, {n} delayed actuator groups lag x{k:g}", flush=True)
    return cfg
