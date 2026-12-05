"""Hardware-realism pieces for the sim-to-sim driver: delays and an IMU attitude filter.

Everything here is off by default, so a run without these flags is bit-identical to
the driver without this module.

* ``TargetDelay``  -- actuator delay in SECONDS (not physics steps), separately for
  the leg (position) and wheel (velocity) joints. The PD law at physics time t uses
  the targets the policy produced at or before ``t - delay``. Training's mjlab delay is
  counted in physics steps (1-4 steps = 5-20 ms at 5 ms); expressing it in seconds
  keeps it the same when the solver timestep changes.
* ``SensorDelay`` -- the policy observes joint encoders, gyro and attitude as they
  were ``obs_delay_s`` ago (bus / filter latency). Command and last action are not
  delayed: the robot's own computer knows them immediately.
* ``MahonyAttitude`` -- projected gravity from a complementary (Mahony) filter fed by
  the simulated IMU (gyro + accelerometer at the ``imu`` site) instead of the
  simulator's true orientation. On hardware the attitude is an estimate; under hard
  acceleration and trotting impacts the accelerometer no longer points along
  gravity and the estimate tilts.
"""

from __future__ import annotations

import argparse
from collections import deque

import numpy as np

INTEGRATORS = {
    "rk4": "mjINT_RK4",
    "implicitfast": "mjINT_IMPLICITFAST",
    "implicit": "mjINT_IMPLICIT",
    "euler": "mjINT_EULER",
}


SOLVERS = {"newton": "mjSOL_NEWTON", "cg": "mjSOL_CG", "pgs": "mjSOL_PGS"}


def add_realism_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--solver", choices=("mjcf", *SOLVERS), default="mjcf",
        help="MuJoCo constraint solver. 'mjcf' keeps the scene's own (Newton, MuJoCo's "
             "default, as the organisers run). CG converges to the same convex solution "
             "and measured ~1.9x faster per step on this robot; verify before relying on it.")
    parser.add_argument(
        "--integrator", choices=("mjcf", *INTEGRATORS), default="mjcf",
        help="MuJoCo integrator. 'mjcf' (default) keeps the scene's own setting "
             "(RK4 in dhav1w.xml, as the organisers' evaluator runs); mjlab "
             "training uses implicitfast.")
    parser.add_argument(
        "--solver-iterations", type=int, default=None,
        help="Override MuJoCo solver iterations (scene default: 100; mjlab training: 10).")
    parser.add_argument(
        "--ls-iterations", type=int, default=None,
        help="Override line-search iterations (scene default: 50; mjlab training: 20).")
    parser.add_argument(
        "--soil-scale", type=float, default=1.0,
        help="Soft-ground scenes only: multiply the soil's pressure-sinkage moduli and "
             "cohesion (below 1 = softer, deeper sinkage). See scripts/_media.py.")
    parser.add_argument(
        "--rolling-scale", type=float, default=1.0,
        help="Multiply the terrain's rolling-resistance coefficient (third friction "
             "value) by this; 1 keeps the scene's value.")
    parser.add_argument(
        "--action-delay-s", type=float, default=0.0,
        help="Leg (position-target) actuator delay in seconds; 0 disables. "
             "Training's mjlab delay is 1-4 physics steps = 5-20 ms at 5 ms.")
    parser.add_argument(
        "--wheel-action-delay-s", type=float, default=0.0,
        help="Wheel (velocity-target) actuator delay in seconds; 0 disables.")
    parser.add_argument(
        "--obs-delay-s", type=float, default=0.0,
        help="Age of the encoder / gyro / attitude readings the policy sees, in "
             "seconds; 0 disables. Command and last action are never delayed.")
    parser.add_argument(
        "--attitude-estimator", choices=("truth", "mahony"), default="truth",
        help="Source of the projected-gravity observation: the simulator's true "
             "orientation (default) or a Mahony filter on the simulated IMU.")
    parser.add_argument(
        "--mahony-kp", type=float, default=0.5,
        help="Mahony accelerometer correction gain (rad/s per unit error).")
    parser.add_argument(
        "--mahony-ki", type=float, default=0.0,
        help="Mahony integral gain (gyro-bias estimate); 0 disables.")
    parser.add_argument(
        "--accel-noise-std", type=float, default=0.0,
        help="White noise added to the simulated accelerometer, m/s^2 per axis.")


def validate_realism_args(args) -> None:
    if not np.isfinite(args.soil_scale) or args.soil_scale <= 0:
        raise ValueError("--soil-scale must be finite and positive")
    if not np.isfinite(args.rolling_scale) or args.rolling_scale < 0:
        raise ValueError("--rolling-scale must be finite and non-negative")
    for name in ("action_delay_s", "wheel_action_delay_s", "obs_delay_s",
                 "mahony_kp", "mahony_ki", "accel_noise_std"):
        value = float(getattr(args, name))
        if not np.isfinite(value) or value < 0:
            raise ValueError(f"--{name.replace('_', '-')} must be finite and non-negative")
    for name in ("action_delay_s", "wheel_action_delay_s", "obs_delay_s"):
        if float(getattr(args, name)) > 0.5:
            raise ValueError(f"--{name.replace('_', '-')} above 0.5 s is not a latency")


def apply_integrator(model, name: str) -> None:
    if name == "mjcf":
        return
    import mujoco
    model.opt.integrator = getattr(mujoco.mjtIntegrator, INTEGRATORS[name])


def apply_solver(model, name: str, iterations=None, ls_iterations=None) -> None:
    if iterations is not None:
        model.opt.iterations = int(iterations)
    if ls_iterations is not None:
        model.opt.ls_iterations = int(ls_iterations)
    if name == "mjcf":
        return
    import mujoco
    model.opt.solver = getattr(mujoco.mjtSolver, SOLVERS[name])


def solver_name(model) -> str:
    import mujoco
    value = int(model.opt.solver)
    for name, enum in SOLVERS.items():
        if int(getattr(mujoco.mjtSolver, enum)) == value:
            return name
    return str(value)


def integrator_name(model) -> str:
    import mujoco
    value = int(model.opt.integrator)
    for name, enum in INTEGRATORS.items():
        if int(getattr(mujoco.mjtIntegrator, enum)) == value:
            return name
    return str(value)


class TargetDelay:
    """Per-joint zero-order-hold target delay, in seconds.

    ``push`` is called once per policy tick with the new targets; ``current``
    is called every physics step and returns, per joint, the newest targets
    whose release time ``t_push + delay_j`` has passed. Before the first push
    is released, the initial targets hold.
    """

    def __init__(self, delays_s, initial_targets) -> None:
        self.delays = np.asarray(delays_s, dtype=np.float64)
        self.initial = np.asarray(initial_targets, dtype=np.float64).copy()
        if self.delays.shape != self.initial.shape:
            raise ValueError("one delay per joint is required")
        self.entries: deque[tuple[float, np.ndarray]] = deque()
        self.active = bool(np.any(self.delays > 0))

    def push(self, time_s: float, targets) -> None:
        self.entries.append((float(time_s), np.asarray(targets, dtype=np.float64).copy()))

    def current(self, time_s: float, fallback) -> np.ndarray:
        """Targets in force at ``time_s``; ``fallback`` is the undelayed vector."""
        if not self.active:
            return np.asarray(fallback, dtype=np.float64)
        eps = 1e-9
        out = self.initial.copy()
        # Newest-first scan; entries are in push order.
        resolved = np.zeros(out.shape, dtype=bool)
        for t_push, values in reversed(self.entries):
            released = (~resolved) & (t_push + self.delays <= time_s + eps)
            out[released] = values[released]
            resolved |= released
            if resolved.all():
                break
        # Drop entries older than the newest one every joint has released.
        max_delay = float(self.delays.max())
        while len(self.entries) > 1 and self.entries[1][0] + max_delay <= time_s + eps:
            self.entries.popleft()
        return out


class SensorDelay:
    """Ring of physics-step sensor snapshots; ``read`` returns the one ``delay_s`` old."""

    def __init__(self, delay_s: float) -> None:
        self.delay = float(delay_s)
        self.active = self.delay > 0
        self.samples: deque[tuple[float, dict]] = deque()

    def record(self, time_s: float, snapshot: dict) -> None:
        if not self.active:
            return
        self.samples.append((float(time_s), snapshot))
        horizon = float(time_s) - self.delay - 1e-9
        # Keep one sample at or before the horizon so read() always has an answer.
        while len(self.samples) > 1 and self.samples[1][0] <= horizon:
            self.samples.popleft()

    def read(self, time_s: float, current: dict) -> dict:
        if not self.active or not self.samples:
            return current
        horizon = float(time_s) - self.delay + 1e-9
        chosen = None
        for t, snap in self.samples:
            if t <= horizon:
                chosen = snap
            else:
                break
        return chosen if chosen is not None else self.samples[0][1]


def _quat_mul(a, b):
    aw, ax, ay, az = a
    bw, bx, by, bz = b
    return np.array([
        aw * bw - ax * bx - ay * by - az * bz,
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
    ])


def _rot_from_quat(q):
    w, x, y, z = q
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
        [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
        [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)],
    ])


class MahonyAttitude:
    """Mahony complementary filter on body-frame gyro + accelerometer.

    State ``q`` is world<-body (w, x, y, z). The accelerometer measures specific
    force, which points UP in the world when the body is not accelerating, so the
    filter pulls its estimated body-frame up vector toward the measured one.
    Yaw is unobservable here and irrelevant: only projected gravity is used.
    """

    def __init__(self, q0, kp: float, ki: float) -> None:
        self.q = np.asarray(q0, dtype=np.float64) / np.linalg.norm(q0)
        self.kp = float(kp)
        self.ki = float(ki)
        self.bias = np.zeros(3)
        self.err_int = np.zeros(3)

    def update(self, gyro_body, accel_body, dt: float) -> None:
        omega = np.asarray(gyro_body, dtype=np.float64)
        accel = np.asarray(accel_body, dtype=np.float64)
        norm = float(np.linalg.norm(accel))
        correction = np.zeros(3)
        if norm > 1e-6 and np.isfinite(norm):
            up_meas = accel / norm
            up_est = _rot_from_quat(self.q).T @ np.array([0.0, 0.0, 1.0])
            err = np.cross(up_meas, up_est)
            if self.ki > 0:
                self.err_int += err * dt
            correction = self.kp * err + self.ki * self.err_int
        rate = omega + correction
        dq = 0.5 * _quat_mul(self.q, np.array([0.0, *rate]))
        q = self.q + dq * float(dt)
        self.q = q / np.linalg.norm(q)

    def projected_gravity(self) -> np.ndarray:
        return (_rot_from_quat(self.q).T @ np.array([0.0, 0.0, -1.0])).astype(np.float32)


def find_accelerometer(model):
    """(adr, dim) of the IMU accelerometer, or None when the scene has none."""
    import mujoco
    for name in ("imu_lin_acc", "linear_acceleration"):
        sid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_SENSOR, name)
        if sid >= 0:
            return int(model.sensor_adr[sid]), int(model.sensor_dim[sid])
    return None


def tilt_error_deg(true_proj_grav, est_proj_grav) -> float:
    a = np.asarray(true_proj_grav, dtype=np.float64)
    b = np.asarray(est_proj_grav, dtype=np.float64)
    c = float(np.dot(a, b) / max(np.linalg.norm(a) * np.linalg.norm(b), 1e-12))
    return float(np.degrees(np.arccos(np.clip(c, -1.0, 1.0))))
