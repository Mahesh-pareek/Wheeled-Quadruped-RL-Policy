"""21-Nov joint-side P50 motoring fit. Braking is an explicit assumption.

The published 24.3 rad/s endpoint takes precedence over the rounded polynomial
(which is still 0.115 N m there). Both signs of motoring use the positive-speed
fit; negative-speed symmetry has not been measured. Wheels are not covered.
This median curve is NOT a continuous/thermal rating.
"""
from __future__ import annotations

import numpy as np

PLATEAU = 38.71
NO_LOAD = 24.3


def p50_drive_limit(velocity, reduction=1.0, capacity_scale=1.0):
    """Joint-side positive magnitude; reduction=2 for the knee."""
    speed = np.abs(np.asarray(velocity, dtype=np.float64)) * reduction
    polynomial = 53.34 - 0.9759 * speed - 0.04997 * speed * speed
    torque = np.clip(polynomial, 0.0, PLATEAU)
    return np.where(speed >= NO_LOAD, 0.0, torque) * reduction * capacity_scale


def p50_limits(velocity, reduction=1.0, capacity_scale=1.0, braking="plateau"):
    """Return signed bounds. Plateau and mirrored braking are hypotheses.

    plateau: full 38.71 N m braking, as assumed in the measured motor-curve model.
    mirrored: use the drive magnitude for braking too; a sensitivity case for
    the meeting's provisional 'flip the curve' instruction. Above no-load,
    drive is zero and this hypothesis also loses braking. Neither is data.
    """
    velocity = np.asarray(velocity, dtype=np.float64)
    drive = p50_drive_limit(velocity, reduction, capacity_scale)
    if braking == "plateau":
        brake = np.ones_like(drive) * PLATEAU * reduction * capacity_scale
    elif braking == "mirrored":
        brake = drive
    else:
        raise ValueError(f"Unknown braking assumption {braking!r}")
    return np.where(velocity >= 0.0, -brake, -drive), np.where(velocity >= 0.0, drive, brake)
