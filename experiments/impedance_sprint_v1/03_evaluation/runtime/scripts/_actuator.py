"""Actuator torque-speed model for the sim2sim recorders.

Reproduces mjlab's ``DcMotorActuator`` law bit-for-bit, from
``mjlab/actuator/dc_actuator.py::dc_motor_clip``::

    v_corner = v_nl * (1 + effort_limit / sat)
    v_c      = clamp(dq, -v_corner, +v_corner)
    tau_max  = min( sat * ( 1 - v_c / v_nl),  effort_limit)
    tau_min  = max( sat * (-1 - v_c / v_nl), -effort_limit)
    tau      = clamp(tau_desired, tau_min, tau_max)

The law is asymmetric, so a symmetric magnitude cap cannot express it: at the
no-load speed the motor can still BRAKE at full torque but can no longer DRIVE
at all. The achievable region in (dq, tau) is a parallelogram clipped by
+-effort_limit, not a rectangle.

Everything here is JOINT-side -- the space mjlab clips in. A geared joint such
as the DHAV-1 knee (2:1 after the actuator) reports 2x the motor torque and
half the motor speed.

Past the no-load speed the law above can only brake, and back-EMF forces some
braking even at full drive. That is the optimistic reading of a motor the organizers never characterised above v_nl
(no torque-speed curve exists). ``--overspeed-torque coast`` is the pessimistic
bracket: the driver drops out and applies no torque at all while |dq| > v_nl.
``clamp`` is the opposite bound: full braking (-effort against the motion)
whenever |dq| > v_nl, the hardest a motor could resist the overspeed, so a
gait that only works by exceeding no-load speed shows up as a slower run.
"""

from __future__ import annotations

import argparse

import numpy as np
try:
    from ._measured_motor import NO_LOAD, PLATEAU, p50_limits
except ImportError:  # driver imports helpers directly from scripts/
    from _measured_motor import NO_LOAD, PLATEAU, p50_limits

# Fallback table, mirroring xterra_loco/mjlab/assets/*/‌*_constants.py, used only
# when the checkpoint's deploy.yaml predates the "actuator" block. Keyed by a
# substring of the joint name. Values are JOINT-side (sat, v_nl).
_FALLBACK_DC = {
    # 40 N.m gear-10 leg actuator (dhav1w_constants.py)
    "_hip_joint": (40.0, 19.0315),
    "_thigh_joint": (40.0, 19.0315),
    "_calf_joint": (80.0, 9.5157),  # 2:1 reduction after the motor
    # PLACEHOLDER until the DHAV-1W actuator report lands: 14 N.m stall is
    # measured, the 45 rad/s no-load speed is pinned to the wheel command clip.
    "_wheel_joint": (14.0, 45.0),
}


def add_actuator_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--leg-motor-law", choices=("legacy", "measured_p50"), default="legacy")
    parser.add_argument("--leg-braking-law", choices=("plateau", "mirrored"), default="plateau")
    parser.add_argument(
        "--actuator-model", choices=("auto", "dcmotor", "ideal"), default="auto",
        help="Torque limit law. 'auto' (default) uses the DC motor torque-speed "
             "curve whenever the checkpoint or the fallback table defines one, "
             "else the flat effort cap. 'ideal' forces the flat cap, which is "
             "what runs before 2026-07-23 used -- pass it to reproduce them.")
    parser.add_argument(
        "--actuator-report", action="store_true",
        help="Print the resolved per-joint torque-speed parameters and exit "
             "codes for how each was sourced.")
    parser.add_argument(
        "--overspeed-torque", choices=("brake", "coast", "clamp"), default="brake",
        help="Torque available while a DC-motor joint is above its no-load "
             "speed. 'brake' (default) is the training law: full braking, no "
             "driving. 'coast' models a driver that drops out: zero torque "
             "until the joint is back under no-load speed. 'clamp' brakes at "
             "full effort against the motion above no-load speed.")
    parser.add_argument(
        "--motor-noise-std", type=float, default=0.01,
        help="RMS motor torque disturbance as a fraction of torque capacity "
             "(default 0.01 = 1%%; use 0 to disable).")
    parser.add_argument(
        "--motor-noise-correlation-s", type=float, default=0.02,
        help="First-order correlation time for motor torque noise in seconds "
             "(default 0.02).")


class MotorResponseNoise:
    """Seeded, low-pass Gaussian torque disturbance applied at the motor output."""

    def __init__(self, n_motors: int, *, std_fraction: float,
                 correlation_s: float, seed: int) -> None:
        self.std_fraction = float(std_fraction)
        self.correlation_s = float(correlation_s)
        if not np.isfinite(self.std_fraction) or not 0.0 <= self.std_fraction <= 1.0:
            raise ValueError("--motor-noise-std must be finite and between 0 and 1")
        if (not np.isfinite(self.correlation_s) or
                (self.std_fraction > 0.0 and self.correlation_s <= 0.0)):
            raise ValueError("--motor-noise-correlation-s must be finite and positive")
        self.rng = np.random.default_rng(int(seed))
        self.state = np.zeros(int(n_motors), dtype=np.float64)

    def apply(self, torque_command, torque_capacity, dt: float) -> np.ndarray:
        """Perturb commanded torque; caller applies asymmetric motor clipping."""
        torque = np.asarray(torque_command, dtype=np.float64)
        if self.std_fraction == 0.0:
            return torque.copy()
        dt = float(dt)
        if not np.isfinite(dt) or dt <= 0.0:
            raise ValueError("motor-noise timestep must be finite and positive")
        decay = float(np.exp(-dt / self.correlation_s))
        innovation_scale = float(np.sqrt(max(0.0, 1.0 - decay * decay)))
        self.state *= decay
        self.state += innovation_scale * self.rng.standard_normal(self.state.shape)
        capacity = np.asarray(torque_capacity, dtype=np.float64)
        return torque + self.std_fraction * capacity * self.state


class ActuatorModel:
    """Per-joint torque clipping, vectorised over the policy joint order."""

    def __init__(self, joint_names, effort_limit, deploy_cfg, args) -> None:
        n = len(joint_names)
        self.names = list(joint_names)
        self.leg_motor_law = getattr(args, "leg_motor_law", "legacy")
        self.leg_braking_law = getattr(args, "leg_braking_law", "plateau")
        if self.leg_motor_law not in ("legacy", "measured_p50"):
            raise ValueError("Unknown leg motor law")
        if self.leg_braking_law not in ("plateau", "mirrored"):
            raise ValueError("Unknown leg braking law")
        if self.leg_motor_law == "measured_p50" and args.actuator_model == "ideal":
            raise ValueError("Measured leg law cannot be combined with ideal actuators")
        self.measured = np.array([self.leg_motor_law == "measured_p50" and
            any(tag in name for tag in ("_hip_joint", "_thigh_joint", "_calf_joint"))
            for name in self.names], dtype=bool)
        self.reduction = np.array([2.0 if "_calf_joint" in name else 1.0 for name in self.names])
        self.measured_capacity_scale = 1.0
        self.effort = np.asarray(effort_limit, dtype=np.float64).copy()
        self.sat = np.full(n, np.nan)
        self.v_nl = np.full(n, np.nan)
        self.source = ["none"] * n
        self.overspeed = getattr(args, "overspeed_torque", "brake")
        if self.overspeed not in ("brake", "coast", "clamp"):
            raise ValueError(f"--overspeed-torque must be brake/coast/clamp, got {self.overspeed!r}")

        block = (deploy_cfg or {}).get("actuator") or {}
        d_kind = block.get("kind") or []
        d_sat = block.get("saturation_effort") or []
        d_vnl = block.get("velocity_limit") or []

        for i, jn in enumerate(self.names):
            if args.actuator_model == "ideal":
                continue
            # 1. the checkpoint's own descriptor
            if (i < len(d_kind) and d_kind[i] == "dc_motor"
                    and i < len(d_sat) and d_sat[i] is not None
                    and i < len(d_vnl) and d_vnl[i] is not None):
                self.sat[i], self.v_nl[i] = float(d_sat[i]), float(d_vnl[i])
                self.source[i] = "deploy.yaml"
                continue
            # 2. fallback table
            for key, (s, v) in _FALLBACK_DC.items():
                if key in jn:
                    self.sat[i], self.v_nl[i] = s, v
                    self.source[i] = "fallback"
                    break

        self.active = np.isfinite(self.sat) & np.isfinite(self.v_nl)
        self.effort[self.measured] = PLATEAU * self.reduction[self.measured]
        self.v_nl[self.measured] = NO_LOAD / self.reduction[self.measured]
        for i in np.flatnonzero(self.measured):
            self.source[i] = "21-Nov measured P50 motoring; assumed braking"
        # Corner speed where the sloped curve meets the continuous cap.
        with np.errstate(invalid="ignore", divide="ignore"):
            self.v_corner = np.where(
                self.active, self.v_nl * (1.0 + self.effort / self.sat), np.inf)

    @property
    def any_dc(self) -> bool:
        return bool(self.active.any())

    def limits(self, dq):
        """(tau_min, tau_max) for the current joint velocities."""
        dq = np.asarray(dq, dtype=np.float64)
        hi = self.effort.copy()
        lo = -self.effort.copy()
        if self.any_dc:
            a = self.active & ~self.measured
            v_c = np.clip(dq[a], -self.v_corner[a], self.v_corner[a])
            top = self.sat[a] * (1.0 - v_c / self.v_nl[a])
            bot = self.sat[a] * (-1.0 - v_c / self.v_nl[a])
            hi[a] = np.minimum(top, self.effort[a])
            lo[a] = np.maximum(bot, -self.effort[a])
            if self.overspeed in ("coast", "clamp"):
                over = a & (np.abs(dq) > self.v_nl)
                brake = 0.0 if self.overspeed == "coast" else -np.sign(dq[over]) * self.effort[over]
                hi[over] = brake
                lo[over] = brake
        if self.measured.any():
            a = self.measured
            lo[a], hi[a] = p50_limits(dq[a], self.reduction[a], self.measured_capacity_scale,
                                      self.leg_braking_law)
        return lo, hi

    def clip(self, tau_desired, dq):
        """Apply the torque-speed limit. Returns (tau_applied, tau_min, tau_max)."""
        lo, hi = self.limits(dq)
        return np.clip(np.asarray(tau_desired, dtype=np.float64), lo, hi), lo, hi

    def scale_capacity(self, scale: float) -> None:
        """Scale torque capacity while preserving each motor's no-load speed."""
        scale = float(scale)
        if not np.isfinite(scale) or scale <= 0.0:
            raise ValueError(f"actuator capacity scale must be positive, got {scale!r}")
        self.effort *= scale
        self.measured_capacity_scale *= scale
        self.sat[self.active] *= scale
        with np.errstate(invalid="ignore", divide="ignore"):
            self.v_corner = np.where(
                self.active, self.v_nl * (1.0 + self.effort / self.sat), np.inf)

    def describe(self) -> str:
        if not self.any_dc:
            return ("[INFO] Actuator model: ideal PD (flat effort cap), "
                    "no torque-speed droop.")
        srcs = sorted({s for s in self.source if s != "none"})
        lines = [f"[INFO] Actuator model: DC motor torque-speed curve "
                 f"({'+'.join(srcs)}); per-joint JOINT-side parameters:"]
        if self.measured.any():
            lines.append(f"         Legs: exact P50 quadratic, 24.3 rad/s cutoff; knee 2:1; "
                         f"braking={self.leg_braking_law} (unmeasured assumption). Wheels: legacy law.")
        # Collapse identical rows, naming every joint they cover.
        groups: dict[tuple, list[str]] = {}
        for i, jn in enumerate(self.names):
            if self.measured[i]:
                continue
            key = (round(float(self.effort[i]), 3), round(float(self.sat[i]), 3),
                   round(float(self.v_nl[i]), 4), self.source[i])
            groups.setdefault(key, []).append(jn)
        for (eff, sat, v_nl, src), members in groups.items():
            # Strip the leg prefix: FL/FR/RL/RR_hip_joint -> hip
            kinds = sorted({m.split("_", 1)[1].replace("_joint", "") for m in members})
            label = "/".join(kinds) + f" x{len(members)}"
            if np.isfinite(sat):
                v_corner = v_nl * (1.0 + eff / sat)
                lines.append(
                    f"         {label:<20s} tau_lim={eff:5.1f} N.m  sat={sat:5.1f}  "
                    f"v_nl={v_nl:6.2f} rad/s  v_corner={v_corner:6.2f}  [{src}]")
            else:
                lines.append(
                    f"         {label:<20s} tau_lim={eff:5.1f} N.m  (flat cap, no curve)")
        if self.overspeed == "coast":
            lines.append("         Overspeed: COAST (zero torque above no-load speed).")
        elif self.overspeed == "clamp":
            lines.append("         Overspeed: CLAMP (full braking above no-load speed).")
        if "fallback" in srcs:
            lines.append("         NOTE: this checkpoint's deploy.yaml predates the "
                         "'actuator' block; parameters came from the built-in table. "
                         "Re-export to embed them.")
        return "\n".join(lines)
