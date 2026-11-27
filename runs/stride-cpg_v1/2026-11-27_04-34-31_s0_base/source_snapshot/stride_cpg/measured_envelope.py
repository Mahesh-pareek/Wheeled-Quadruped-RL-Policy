"""Organisers' measured o40 leg-actuator torque-speed envelope (joint side).

Motoring quadrant, p50 fit over 12 units (hip and thigh):
    tau(w) = min(38.71, 53.34 - 0.9759 w - 0.04997 w^2),  0 <= w <= 24.3 rad/s
Knee: torque x2, speed /2.  Braking-side data is not yet available, so the
braking quadrant keeps the current DC model's constant clamp (`brake_limit`).
`strength` scales torque per env/joint for domain randomisation.
"""

import torch

PLATEAU = 38.71
C0, C1, C2 = 53.34, 0.9759, 0.04997
ZERO_SPEED = 24.3
BRAKE_LIMIT = 40.0


def motoring_limit(speed: torch.Tensor, ratio: float = 1.0) -> torch.Tensor:
    """Available |torque| when driving at |speed|; `ratio` 2 for the knee."""
    w = speed.abs() * ratio
    tau = torch.clamp(C0 - C1 * w - C2 * w * w, max=PLATEAU)
    return tau.clamp(min=0.0) * ratio


def clip_effort(effort, vel, ratio=1.0, strength=1.0, brake_limit=BRAKE_LIMIT):
    """Clip desired joint torque to the measured envelope.

    Driving (torque and velocity same sign, or vel ~ 0): measured curve.
    Braking (opposite signs): constant `brake_limit * ratio`.
    """
    drive = motoring_limit(vel, ratio) * strength
    brake = torch.full_like(drive, brake_limit * ratio) * strength
    driving = (effort * vel) >= 0
    lim = torch.where(driving, drive, brake)
    return torch.clamp(effort, -lim, lim)
