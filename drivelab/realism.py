"""Realism layer for DriveLab: what the organisers' loop treats as ideal, made explicit and switchable.

The organisers' loop (copied in drivelab.Sim.step) gives the policy the simulator's exact IMU state,
applies a position target the instant the policy emits it, and lets a motor above its no-load speed
brake but not drive. Each option below replaces one of those idealisations with a modelled one. All
defaults reproduce the organisers' loop exactly. See drivelab/realism.md for the mechanics and sources.
"""

from __future__ import annotations

from collections import deque
from dataclasses import asdict, dataclass

import numpy as np


@dataclass(frozen=True)
class Realism:
    action_delay_s: float = 0.0     # policy target reaches the motor PD this late (bus + inference latency)
    overspeed: str = "brake"        # above no-load: brake (organisers' law) | coast (driver tripped) | clamp (full brake)
    target_clamp: bool = False      # clip leg position targets to the joint range (a firmware soft limit)
    imu_tau_s: float = 0.0          # >0: projected gravity from a complementary IMU filter with this time constant
    gyro_bias: tuple = (0.0, 0.0, 0.0)  # rad/s added to the gyro observation (x, y, z body axes)
    integrator: str | None = None   # override the MJCF integrator: euler | implicitfast | rk4
    impratio: float | None = None   # override the MJCF friction-cone impratio

    def __post_init__(self):
        if self.action_delay_s < 0 or self.imu_tau_s < 0:
            raise ValueError("action_delay_s and imu_tau_s cannot be negative")
        if self.overspeed not in ("brake", "coast", "clamp"):
            raise ValueError(f"overspeed must be brake/coast/clamp, got {self.overspeed!r}")
        if self.integrator not in (None, "euler", "implicitfast", "rk4"):
            raise ValueError(f"integrator must be euler/implicitfast/rk4, got {self.integrator!r}")
        if len(self.gyro_bias) != 3 or not np.all(np.isfinite(self.gyro_bias)):
            raise ValueError("gyro_bias must be three finite numbers")

    def as_dict(self) -> dict:
        return asdict(self)


PROFILES = {
    # The organisers' loop as received.
    "ideal": Realism(),
    # What the robot should see: 5 ms latency (low end of the template's 1-4 x 5 ms training lag), an IMU whose
    # attitude feels body acceleration (1 s filter), a calibrated gyro's residual yaw bias. Motor law and targets
    # stay as the organisers model them: the reference MIT-style driver brakes above no-load and does not clamp
    # targets to joint limits.
    "realistic": Realism(action_delay_s=0.005, imu_tau_s=1.0, gyro_bias=(0.0, 0.0, 0.01)),
}


def complementary_gravity(g, gyro, specific_force, dt: float, tau: float):
    """One IMU attitude-filter step: the body-frame "down" estimate.

    The gyro propagates it (dg/dt = -w x g); the accelerometer's direction pulls it back with time
    constant tau. An accelerometer reads specific force, so sustained acceleration tilts the estimate.
    """
    g = g - dt * np.cross(gyro, g)
    norm_f = np.linalg.norm(specific_force)
    if norm_f > 1e-6:
        g = g + (dt / tau) * (-specific_force / norm_f - g)
    return g / np.linalg.norm(g)


class RealismState:
    """Per-episode state the options need: target history, IMU filter, joint ranges."""

    def __init__(self, r: Realism, sim):
        import mujoco

        self.r, self.sim = r, sim
        m = sim.model
        if r.integrator:
            m.opt.integrator = getattr(mujoco.mjtIntegrator, f"mjINT_{r.integrator.upper()}")
        if r.impratio:
            m.opt.impratio = float(r.impratio)
        self.dt = float(m.opt.timestep)
        self.hist = deque(maxlen=int(round(r.action_delay_s / self.dt)) + 1)
        self.g = None  # filtered "down" in the body frame
        self.v = None  # last base velocity (world), for the accelerometer
        jnt = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, n) for n in sim.smod.POLICY_JOINT_NAMES]
        limited = np.array([j >= 0 and bool(m.jnt_limited[j]) for j in jnt]) & sim.is_pos
        self.lo = np.where(limited, [m.jnt_range[j][0] if j >= 0 else -np.inf for j in jnt], -np.inf)
        self.hi = np.where(limited, [m.jnt_range[j][1] if j >= 0 else np.inf for j in jnt], np.inf)

    def targets(self, targets):
        """Targets the PD sees this substep: clamped to the joint range if asked, then delayed."""
        t = np.clip(targets, self.lo, self.hi) if self.r.target_clamp else targets
        self.hist.append(np.array(t, dtype=np.float64))
        return self.hist[0]

    def clip(self, actuator, tau_des, dq):
        """The organisers' DC-motor clip, then the chosen law above no-load speed."""
        tau, _, _ = actuator.clip(tau_des, dq)
        if self.r.overspeed != "brake":
            over = actuator.active & (np.abs(dq) > actuator.v_nl)
            tau = np.array(tau, dtype=np.float64)
            tau[over] = 0.0 if self.r.overspeed == "coast" else -np.sign(dq[over]) * actuator.effort[over]
        return tau

    def after_substep(self, rot, ang_vel_body, base_lin_vel_world, gravity):
        if self.r.imu_tau_s <= 0:
            return
        if self.g is None:
            self.g = rot.T @ np.array([0.0, 0.0, -1.0])
        else:  # accelerometer: specific force (acceleration minus gravity) in the body frame
            f = rot.T @ ((base_lin_vel_world - self.v) / self.dt - gravity)
            self.g = complementary_gravity(self.g, ang_vel_body, f, self.dt, self.r.imu_tau_s)
        self.v = np.array(base_lin_vel_world, dtype=np.float64)

    def observe(self, proj_grav, ang_vel):
        """IMU observations the policy gets: filtered gravity and biased gyro."""
        if self.g is not None:
            proj_grav = self.g.astype(np.float32)
        return proj_grav, (ang_vel + np.asarray(self.r.gyro_bias, dtype=np.float32)).astype(np.float32)


if __name__ == "__main__":  # self-check of the IMU filter, no simulator needed
    g_w, level, dt, tau = np.array([0.0, 0.0, -9.81]), np.array([0.0, 0.0, -1.0]), 0.0005, 1.0
    assert np.allclose(complementary_gravity(level, np.zeros(3), -g_w, dt, tau), level)
    c, s = np.cos(0.2), np.sin(0.2)
    R = np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]])  # pitched 0.2 rad, standing still
    g = level
    for _ in range(int(8 * tau / dt)):
        g = complementary_gravity(g, np.zeros(3), R.T @ -g_w, dt, tau)
    assert np.allclose(g, R.T @ level, atol=1e-3), g
    g = level  # level, accelerating forward at 3 m/s^2: the filter believes it is pitched by atan(3/9.81)
    for _ in range(int(8 * tau / dt)):
        g = complementary_gravity(g, np.zeros(3), np.array([3.0, 0.0, 0.0]) - g_w, dt, tau)
    assert abs(np.degrees(np.arccos(-g[2])) - np.degrees(np.arctan2(3.0, 9.81))) < 0.1
    print("realism self-check OK")
