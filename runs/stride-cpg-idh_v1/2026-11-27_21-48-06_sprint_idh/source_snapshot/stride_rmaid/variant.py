"""Which of the four variants this process trains, and the method constants.

Every switch is an environment variable so PR #14's stage scripts, which pass
settings through ``STRIDE_*`` variables, keep working unchanged.

    XT_VARIANT   K     PR #14 code path exactly (control: same chain, nothing new)
                 RMA   + Rapid Motor Adaptation (Kumar et al. 2021)
                 IDH   + Intrinsic Dynamics Head (Arora & Ratha 2026)
                 BOTH  + RMA + Intrinsic Dynamics Head
"""
import os

VARIANT = os.environ.get("XT_VARIANT", "K").upper()
if VARIANT not in ("K", "RMA", "IDH", "BOTH"):
    raise ValueError(f"XT_VARIANT must be K, RMA, IDH or BOTH, got {VARIANT!r}")
RMA = VARIANT in ("RMA", "BOTH")
IDH = VARIANT in ("IDH", "BOTH")
AUGMENTED = RMA or IDH

# ---- RMA ---------------------------------------------------------------------
# Extrinsics z (paper: 8). The encoder mu maps the env facts e to z; the
# adaptation module phi estimates z from the last HIST policy frames.
Z_DIM = int(os.environ.get("XT_RMA_Z", "8"))
# Paper: 50 steps at 100 Hz = 0.5 s. At the 50 Hz policy rate 0.5 s is 25 frames.
HIST = int(os.environ.get("XT_RMA_HIST", "25"))
# "policy": phase 1, the actor reads z = mu(e) (simulator truth) and phi is
# regressed onto mu(e) alongside PPO. "adapt": phase 2, the actor and mu are
# frozen, the robot drives with z_hat = phi(history) and only phi trains (DAgger).
PHASE = os.environ.get("XT_RMA_PHASE", "policy")
if PHASE not in ("policy", "adapt"):
    raise ValueError("XT_RMA_PHASE must be policy or adapt")
# Weight of the concurrent phi regression in phase 1 (gradient reaches phi only).
ADAPT_COEF = float(os.environ.get("XT_RMA_ADAPT_COEF", "1.0"))
# Phase 2 optimiser (paper: Adam, lr 5e-4, 4 mini-batches).
ADAPT_LR = float(os.environ.get("XT_RMA_ADAPT_LR", "5e-4"))
ADAPT_EPOCHS = int(os.environ.get("XT_RMA_ADAPT_EPOCHS", "4"))
ADAPT_MINIBATCHES = int(os.environ.get("XT_RMA_ADAPT_MINIBATCHES", "4"))

# ---- Intrinsic Dynamics Head ------------------------------------------------
# Targets are the torques the simulator applied, averaged over the control
# step's physics substeps and divided by each joint's effort limit
# (hip/thigh 40, calf 80, wheel 14 N m), so all 16 joints weigh alike.
# alpha: weight of the head's regression loss inside the PPO loss (paper 3e-4 on
# raw N m^2; kept small on purpose so the head stays a slow learner). 0 = the
# paper's "w/o Aux" variant (head never trained, reward is the only signal).
IDH_ALPHA = float(os.environ.get("XT_IDH_ALPHA", "3e-3"))
# The dynamics reward r = w * mean_j (tau_applied - tau_pred)^2 * dt (w < 0).
# PR #14's stages have very different reward scales (progress weight 0.75 to
# 10), so w is set per stage: after IDH_CALIB_ITERS iterations with w = 0 (the
# head learns), w is fixed so the penalty is IDH_RHO of the mean |reward| per
# step. The paper's rule: "adjust w based on the dynamics-loss range ... too
# small has no effect, too large hurts the task". Set XT_IDH_W to fix w instead.
IDH_RHO = float(os.environ.get("XT_IDH_RHO", "0.05"))
IDH_CALIB_ITERS = int(os.environ.get("XT_IDH_CALIB_ITERS", "10"))
# While w is being calibrated the head trains with this larger weight so that w is
# set against a head that already predicts torques reasonably, not a random one.
# After calibration the paper's small alpha takes over (the head stays a slow learner).
IDH_WARM_ALPHA = float(os.environ.get("XT_IDH_WARM_ALPHA", "0.1"))
IDH_W = os.environ.get("XT_IDH_W")
IDH_W = None if IDH_W in (None, "") else float(IDH_W)
EFFORT = {"hip": 40.0, "thigh": 40.0, "calf": 80.0, "wheel": 14.0}


def describe():
    return dict(variant=VARIANT, rma=RMA, idh=IDH, z_dim=Z_DIM, hist=HIST, phase=PHASE,
                adapt_coef=ADAPT_COEF, adapt_lr=ADAPT_LR, idh_alpha=IDH_ALPHA, idh_rho=IDH_RHO,
                idh_calib_iters=IDH_CALIB_ITERS, idh_warm_alpha=IDH_WARM_ALPHA, idh_w=IDH_W)
