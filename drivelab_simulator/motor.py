"""DriveLab leg-motor torque limit: the 21 Nov bench torque-speed fit (default) or the organisers' simulator law.

--motor bench   joint side, driving (the fit to the torque-sensor sweep of the leg actuator):
                    hip, thigh   tau_max(w) = min(38.71, 53.34 - 0.9759 w - 0.04997 w^2),  zero from w = 24.3 rad/s
                    calf         2:1 knee linkage: twice the torque at half the speed
                ASSUMED, not measured: driving in the negative direction is the mirror image, and (team rule from
                4 Dec 2026) braking uses the same curve mirrored, so above 24.3 rad/s (calf 12.15) a leg joint can't
                brake either. Until 4 Dec braking was flat at the plateau (38.71, calf 77.42 N·m). The wheels are not
                covered by the fit and keep the simulator law.
--motor sim     the organisers' linear DC-motor law from deploy.yaml on all 16 joints. This is what their evaluator
                (the scorer) runs, so use it to reproduce scorer results.
"""

from __future__ import annotations

import numpy as np

LAWS = ("bench", "sim")
DEFAULT = "bench"
PLATEAU = 38.71                                  # N·m, hip / thigh
NO_LOAD = 24.3                                   # rad/s, hip / thigh: no driving torque from here on
C0, C1, C2 = 53.34, 0.9759, 0.04997              # tau = C0 - C1 w - C2 w^2
# speed where the quadratic leaves the plateau (hip / thigh), "corner speed" of this law
CORNER = (-C1 + (C1 * C1 + 4 * C2 * (C0 - PLATEAU)) ** 0.5) / (2 * C2)
TEXT = {"bench": "21 Nov bench curve on the 12 leg joints (braking = driving curve mirrored, 4 Dec rule); wheels: simulator law",
        "sim": "organisers' simulator law on all joints"}


def drive_limit(speed, reduction=1.0):
    """Largest driving torque [N·m] at joint speed `speed` [rad/s]. reduction: 1 for hip / thigh, 2 for the calf."""
    w = np.abs(np.asarray(speed, float)) * reduction
    tau = np.clip(C0 - C1 * w - C2 * w * w, 0.0, PLATEAU)
    return np.where(w >= NO_LOAD, 0.0, tau) * reduction


def bench_limits(dq, reduction=1.0):
    """(tau_min, tau_max) at the signed joint speed dq: the driving curve on both sides (braking = driving mirrored,
    team rule 4 Dec 2026)."""
    drive = drive_limit(np.asarray(dq, float), reduction)
    return -drive, drive


def apply(actuator, joint_names, law=DEFAULT):
    """Put `law` on the evaluator's ActuatorModel instance (one per Sim). Returns the per-joint law names."""
    if law not in LAWS:
        raise ValueError(f"unknown motor law {law!r}; choose from {', '.join(LAWS)}")
    leg = np.array(["wheel" not in n for n in joint_names])
    if law == "sim":
        return ["sim"] * len(leg)
    red = np.array([2.0 if "calf" in n else 1.0 for n in joint_names])
    base = actuator.limits

    def limits(dq):
        lo, hi = (np.array(x, float) for x in base(dq))
        lo[leg], hi[leg] = bench_limits(np.asarray(dq, float)[leg], red[leg])
        return lo, hi

    # peak torque, stall torque, no-load and corner speed: what the logs, dash and web pages read
    for name, value in (("effort", PLATEAU * red), ("sat", PLATEAU * red), ("v_nl", NO_LOAD / red),
                        ("v_corner", CORNER / red)):
        arr = np.array(getattr(actuator, name), float)
        arr[leg] = value[leg]
        setattr(actuator, name, arr)
    actuator.limits = limits                     # actuator.clip() calls self.limits()
    return ["bench" if is_leg else "sim" for is_leg in leg]


def curve(joint_name):
    """Parameters the joint page needs to draw this joint's bench limit."""
    return {"plateau": PLATEAU, "c0": C0, "c1": C1, "c2": C2, "no_load": NO_LOAD,
            "reduction": 2.0 if "calf" in joint_name else 1.0}
