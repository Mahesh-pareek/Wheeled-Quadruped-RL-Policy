"""AllGaits-style CPG leg action for DHAV-1W (arXiv 2411.04787, adapted for wheels).

Each leg owns one oscillator: amplitude r (first-order towards the commanded mu)
and phase theta (advanced by the commanded frequency). The oscillator draws a
foot (wheel-axle) path in the hip frame; analytic IK turns it into hip / thigh /
calf targets, and the policy may add small bounded joint residuals.

Per-leg policy action (6 values, then the leg's wheel keeps its own velocity term):
    a0 -> mu    in [0, 1]     stride amplitude fraction (0 = feet planted, pure rolling)
    a1 -> f     in [0, FMAX]  stride frequency [Hz]
    a2 -> dz    in [DZ_LO, DZ_HI]  leg-length offset [m] (+ = shorter leg / lower body)
    a3..a5 -> dq (hip, thigh, calf) residuals: 0.05/0.25/0.25 x a, bounded +-0.08 (hip) /
              +-0.6 (thigh, calf). The leg residual must be large: with Kp 40 the stance sags
              ~0.4 rad under the robot's weight and the policy has to pre-load against it.

Foot path in the hip frame (x forward, z up; y fixed under the shoulder):
    x = X0 - DSTEP * r * cos(theta)
    z = -(H0 - dz) + lift,   lift = GC*sin(theta) (swing) or GP*sin(theta) (stance),
                             scaled by min(r / 0.2, 1) so r = 0 never lifts a foot.
Stance (sin < 0) moves the foot backwards, which pushes the body forwards.

The fixed lateral position keeps every wheel vertically under its shoulder; only
the bounded hip residual can splay a leg.
"""
from __future__ import annotations

import math
import os
from dataclasses import dataclass

import torch

from mjlab.envs.mdp.actions.actions import BaseAction, BaseActionCfg
from mjlab.managers.action_manager import ActionTermCfg  # noqa: F401  (re-export for cfg typing)

# ---- DHAV-1W leg geometry (xmls/dhav1w.xml) -------------------------------------------
L_THIGH = 0.25                    # thigh joint -> calf joint
L_CALF = 0.22088353               # calf joint -> wheel axle (straight down in the calf frame)
D_LAT = 0.09815 + 0.04596966      # hip-abduction axis -> axle, lateral, at zero abduction
HIP_POS = {"FL": (0.2235, 0.0535), "FR": (0.2235, -0.0535),
           "RL": (-0.2235, 0.0535), "RR": (-0.2235, -0.0535)}
SIDE = {"FL": 1.0, "FR": -1.0, "RL": 1.0, "RR": -1.0}

# Joint limits from the XML (hip / thigh / calf), soft factor 0.9 applied around the middle.
Q_LO = torch.tensor([-0.8378, -1.7169, -2.80])
Q_HI = torch.tensor([0.8378, 2.5758, -0.86])

# Nominal stance: thigh 0.65, calf -1.44 (the front legs' original default); rear legs now match.
Q_STAND = (0.0, 0.65, -1.44)


def _env_float(name, default):
    return float(os.environ.get(name, default))


@dataclass
class CpgParams:
    dstep: float = _env_float("STRIDE_CPG_DSTEP", "0.16")     # half-stroke [m]
    fmax: float = _env_float("STRIDE_CPG_FMAX", "5.0")        # [Hz]
    gc: float = _env_float("STRIDE_CPG_GC", "0.04")           # swing clearance [m]
    gp: float = _env_float("STRIDE_CPG_GP", "0.01")           # stance penetration [m]
    tau_r: float = _env_float("STRIDE_CPG_TAU", "0.05")       # amplitude time constant [s]
    dz_lo: float = -0.06
    dz_hi: float = 0.14
    res_hip: float = _env_float("STRIDE_CPG_RES_HIP", "0.08")
    res_leg: float = _env_float("STRIDE_CPG_RES_LEG", "0.6")
    gait: str = os.environ.get("STRIDE_CPG_GAIT", "free")          # free | transverse | rotary | bound
    coupling: float = _env_float("STRIDE_CPG_COUPLING", "5.0")    # Kuramoto gain [rad/s per neighbour]
    # Gait gate (gallop-cpg v2). Off unless set (< 0):
    res_move: float = _env_float("STRIDE_CPG_RES_MOVE", "-1")    # thigh/calf residual cap while moving [rad]
    mu_floor: float = _env_float("STRIDE_CPG_MU_FLOOR", "-1")    # minimum stride amplitude above v_gait
    v_gait: float = _env_float("STRIDE_CPG_V_GAIT", "3.5")       # [m/s] command where the gait must run


# Phase offsets (fraction of a stride cycle) each coupled gait locks to; FL leads.
GAITS = {
    "transverse": {"FL": 0.0, "FR": 0.1, "RL": 0.5, "RR": 0.6},
    "rotary": {"FL": 0.0, "FR": 0.1, "RR": 0.5, "RL": 0.6},
    "bound": {"FL": 0.0, "FR": 0.0, "RL": 0.5, "RR": 0.5},
}


def leg_fk(q: torch.Tensor, side: float) -> torch.Tensor:
    """Axle position in the hip-abduction frame for joints q (..., 3)."""
    q1, q2, q3 = q.unbind(-1)
    x = -L_THIGH * torch.sin(q2) - L_CALF * torch.sin(q2 + q3)
    lp = L_THIGH * torch.cos(q2) + L_CALF * torch.cos(q2 + q3)   # leg length below the plane origin
    d = side * D_LAT
    y = d * torch.cos(q1) - (-lp) * torch.sin(q1)
    z = d * torch.sin(q1) + (-lp) * torch.cos(q1)
    return torch.stack([x, y, z], dim=-1)


def leg_ik(p: torch.Tensor, side: float) -> torch.Tensor:
    """Joint angles (hip, thigh, calf) reaching axle position p (..., 3); knee-backward branch."""
    x, y, z = p.unbind(-1)
    d = side * D_LAT
    lp = torch.sqrt((y * y + z * z - d * d).clamp(min=1e-6))
    q1 = torch.atan2(z, y) - torch.atan2(-lp, torch.full_like(lp, d))
    q1 = torch.atan2(torch.sin(q1), torch.cos(q1))
    r2 = x * x + lp * lp
    cos3 = ((r2 - L_THIGH ** 2 - L_CALF ** 2) / (2 * L_THIGH * L_CALF)).clamp(-1.0, 1.0)
    q3 = -torch.acos(cos3)
    q2 = torch.atan2(-x, lp) - torch.atan2(L_CALF * torch.sin(q3), L_THIGH + L_CALF * torch.cos(q3))
    return torch.stack([q1, q2, q3], dim=-1)


H0 = float(-leg_fk(torch.tensor(Q_STAND), 1.0)[2])   # nominal axle depth below the hip (~0.354 m)
X0 = 0.0                                             # axle directly under the shoulder


def map_action(a: torch.Tensor, p: CpgParams):
    """Raw policy action (N, 6) -> mu, f [Hz], dz [m], residual (N, 3)."""
    mu = (0.5 + 0.5 * a[:, 0]).clamp(0.0, 1.0)
    f = (p.fmax * (0.5 + 0.5 * a[:, 1])).clamp(0.0, p.fmax)
    dz = (0.05 * a[:, 2]).clamp(p.dz_lo, p.dz_hi)
    lim = torch.tensor([p.res_hip, p.res_leg, p.res_leg], device=a.device)
    gain = torch.tensor([0.05, 0.25, 0.25], device=a.device)   # PR #14 thigh/calf action scale
    res = (gain * a[:, 3:6]).clamp(-lim, lim)
    return mu, f, dz, res


def foot_target(r, theta, dz, p: CpgParams, side: float):
    s = torch.sin(theta)
    lift = torch.where(s > 0, p.gc * s, p.gp * s) * (r / 0.2).clamp(max=1.0)
    x = X0 - p.dstep * r * torch.cos(theta)
    y = torch.full_like(x, side * D_LAT)
    z = -(H0 - dz) + lift
    return torch.stack([x, y, z], dim=-1)


@dataclass(kw_only=True)
class CpgLegActionCfg(BaseActionCfg):
    leg: str = "FL"
    params: CpgParams | None = None

    def __post_init__(self):
        from mjlab.envs.mdp.actions.actions import TransmissionType
        self.transmission_type = TransmissionType.JOINT

    def build(self, env):
        return CpgLegAction(self, env)


class CpgLegAction(BaseAction):
    """One leg: oscillator + IK + residual -> joint position targets."""

    def __init__(self, cfg: CpgLegActionCfg, env):
        super().__init__(cfg=cfg, env=env)
        if self._num_targets != 3:
            raise ValueError("CPG leg action needs exactly hip, thigh, calf")
        self.p = cfg.params or CpgParams()
        self.side = SIDE[cfg.leg]
        self.dt = float(env.step_dt)
        self._action_dim = 6
        n = self.num_envs
        self._raw_actions = torch.zeros(n, 6, device=self.device)
        self.r = torch.zeros(n, device=self.device)
        self.res = torch.zeros(n, 3, device=self.device)
        self.theta = 2 * math.pi * torch.rand(n, device=self.device)
        self.q_target = self._entity.data.default_joint_pos[:, self._target_ids].clone()
        self.q_lo = Q_LO.to(self.device) * 0.95
        self.q_hi = Q_HI.to(self.device) * 0.95
        self.default = self._entity.data.default_joint_pos[:, self._target_ids].clone()
        # Coupled gait: legs register in a shared table; offsets in radians.
        self.leg = cfg.leg
        self.offsets = None
        if self.p.gait != "free":
            if self.p.gait not in GAITS:
                raise ValueError(f"Unknown STRIDE_CPG_GAIT {self.p.gait}")
            self.offsets = {k: 2 * math.pi * v for k, v in GAITS[self.p.gait].items()}
            shared = getattr(env, "_cpg_shared", None)
            if shared is None:
                shared = {"legs": {}, "base": 2 * math.pi * torch.rand(n, device=self.device)}
                env._cpg_shared = shared
            shared["legs"][cfg.leg] = self
            self.shared = shared
            self.theta = torch.remainder(shared["base"] + self.offsets[cfg.leg], 2 * math.pi)

    def _coupling(self) -> torch.Tensor:
        """Kuramoto pull towards the gait's phase offsets: K * sum_j sin(th_j - th_i + off_i - off_j)."""
        total = torch.zeros_like(self.theta)
        for leg, other in self.shared["legs"].items():
            if other is self:
                continue
            total = total + torch.sin(other.theta - self.theta + self.offsets[self.leg] - self.offsets[leg])
        return self.p.coupling * total

    @property
    def action_dim(self) -> int:
        return 6

    def process_actions(self, actions: torch.Tensor):
        self._raw_actions[:] = actions
        mu, f, dz, res = map_action(actions, self.p)
        if self.p.res_move >= 0.0 or self.p.mu_floor >= 0.0:
            cmd = self._env.command_manager.get_command("twist")
            if self.p.res_move >= 0.0:
                # big residuals only for standing / slow (rear-leg sag fix); a moving leg follows the oscillator
                moving = (torch.linalg.vector_norm(cmd[:, :2], dim=1) > 0.5).unsqueeze(1)
                lim = torch.tensor([self.p.res_hip, self.p.res_move, self.p.res_move], device=res.device)
                res = torch.where(moving, torch.max(torch.min(res, lim), -lim), res)
            if self.p.mu_floor >= 0.0:
                mu = torch.where(cmd[:, 0] > self.p.v_gait, mu.clamp(min=self.p.mu_floor), mu)
        self.res = res
        alpha = 1.0 - math.exp(-self.dt / self.p.tau_r)
        self.r = self.r + alpha * (mu - self.r)
        omega = 2 * math.pi * f
        if self.offsets is not None:
            omega = omega + self._coupling()
        self.theta = torch.remainder(self.theta + omega * self.dt, 2 * math.pi)
        q = leg_ik(foot_target(self.r, self.theta, dz, self.p, self.side), self.side) + res
        self.q_target = torch.max(torch.min(q, self.q_hi), self.q_lo)
        self._processed_actions = self.q_target

    def apply_actions(self) -> None:
        encoder_bias = self._entity.data.encoder_bias[:, self._target_ids]
        self._entity.set_joint_position_target(self.q_target - encoder_bias, joint_ids=self._target_ids)

    def reset(self, env_ids=None) -> None:
        if env_ids is None:
            env_ids = slice(None)
        self._raw_actions[env_ids] = 0.0
        self.r[env_ids] = 0.0
        k = self.theta[env_ids].numel()
        if self.offsets is None:
            self.theta[env_ids] = 2 * math.pi * torch.rand(k, device=self.device)
        else:
            # first leg reset this step draws the common phase; every leg starts on the gait pattern
            if self.leg == "FL":
                self.shared["base"][env_ids] = 2 * math.pi * torch.rand(k, device=self.device)
            self.theta[env_ids] = torch.remainder(self.shared["base"][env_ids] + self.offsets[self.leg], 2 * math.pi)
        self.q_target[env_ids] = self.default[env_ids]

    def state(self) -> torch.Tensor:
        """(N, 3): cos theta, sin theta, r."""
        return torch.stack([torch.cos(self.theta), torch.sin(self.theta), self.r], dim=-1)
