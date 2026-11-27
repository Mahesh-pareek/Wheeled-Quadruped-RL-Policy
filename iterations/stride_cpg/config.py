"""Switches for the realistic-sensing environment and the gravity estimator.

Every switch is an environment variable, like PR #14's ``STRIDE_*`` settings, so
each stage's recorded environment fully describes how it was trained.

Realistic sensing (XT_REAL=1), sampled once per episode for every robot:
    XT_REAL_IDEAL_FRAC   0.15        fraction of robots with ideal attitude (no IMU filter lag)
    XT_REAL_TAU          0.2,1.5     complementary-filter time constant range [s] (DriveLab: 0.3, 1.0)
    XT_REAL_GBIAS_Z      0.005       residual yaw-gyro bias after the standstill calibration [rad/s]
    XT_REAL_GBIAS_XY     0.003       residual roll/pitch-gyro bias [rad/s]
    XT_REAL_DELAY_MS     25          command latency, held for the whole episode, uniform in [0, this]
    XT_REAL_KP           0.9,1.1     leg PD stiffness scale (UAN paper, arXiv 2502.10894, Table II)
    XT_REAL_KD           0.5,1.5     leg PD damping scale (same source)
    XT_REAL_EFFORT       0.9,1.1     leg and wheel torque-limit scale (same source)
    XT_REAL_PAYLOAD_KG   12          rigid top payload up to this mass (organisers: >= 10 kg, COM +-7 cm, +14 cm)
    XT_REAL_PAYLOAD_ZERO 0.2         fraction of episodes without payload
    XT_REAL_TERRAIN      0|1         grass-field tiles: flat, rough and bumps, grass friction

Gravity estimator:
    XT_EST_MODE          off | pretrain | frozen
    XT_EST_PATH          estimator checkpoint (frozen mode)
    XT_EST_FRAMES        50          history window [policy frames] (1 s at 50 Hz)
    XT_EST_LR            1e-3        pretraining optimiser
    XT_EST_EPOCHS        4
    XT_EST_MINIBATCHES   8
"""
import os


def _pair(name, default):
    text = os.environ.get(name, default)
    low, high = (float(x) for x in text.split(","))
    if low > high:
        raise ValueError(f"{name}: {low} > {high}")
    return low, high


REAL = os.environ.get("XT_REAL", "0") == "1"
IDEAL_FRAC = float(os.environ.get("XT_REAL_IDEAL_FRAC", "0.15"))
TAU = _pair("XT_REAL_TAU", "0.2,1.5")
GBIAS_Z = float(os.environ.get("XT_REAL_GBIAS_Z", "0.005"))
GBIAS_XY = float(os.environ.get("XT_REAL_GBIAS_XY", "0.003"))
DELAY_MS = float(os.environ.get("XT_REAL_DELAY_MS", "25"))
KP = _pair("XT_REAL_KP", "0.9,1.1")
KD = _pair("XT_REAL_KD", "0.5,1.5")
EFFORT = _pair("XT_REAL_EFFORT", "0.9,1.1")
PAYLOAD_KG = float(os.environ.get("XT_REAL_PAYLOAD_KG", "12"))
PAYLOAD_ZERO = float(os.environ.get("XT_REAL_PAYLOAD_ZERO", "0.2"))
TERRAIN = os.environ.get("XT_REAL_TERRAIN", "0") == "1"

EST_MODE = os.environ.get("XT_EST_MODE", "off")
if EST_MODE not in ("off", "pretrain", "frozen"):
    raise ValueError(f"XT_EST_MODE must be off, pretrain or frozen, got {EST_MODE!r}")
EST_PATH = os.environ.get("XT_EST_PATH", "")
EST_FRAMES = int(os.environ.get("XT_EST_FRAMES", "50"))
EST_LR = float(os.environ.get("XT_EST_LR", "1e-3"))
EST_EPOCHS = int(os.environ.get("XT_EST_EPOCHS", "4"))
EST_MINIBATCHES = int(os.environ.get("XT_EST_MINIBATCHES", "8"))
if EST_MODE == "frozen" and not EST_PATH:
    raise ValueError("XT_EST_MODE=frozen needs XT_EST_PATH")


def describe():
    return dict(real=REAL, ideal_frac=IDEAL_FRAC, tau=TAU, gbias_z=GBIAS_Z, gbias_xy=GBIAS_XY,
                delay_ms=DELAY_MS, kp=KP, kd=KD, effort=EFFORT, payload_kg=PAYLOAD_KG,
                payload_zero=PAYLOAD_ZERO, terrain=TERRAIN, est_mode=EST_MODE, est_path=EST_PATH,
                est_frames=EST_FRAMES, est_lr=EST_LR)
