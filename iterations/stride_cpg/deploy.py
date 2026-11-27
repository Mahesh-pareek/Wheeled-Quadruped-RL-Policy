"""Package a stride-cpg actor as a TorchScript policy behind PR #14/#17's 360-in / 16-out contract.

The evaluator (scripts/sim2sim_mujoco_dhav1w.py) feeds the 360-value observation (60 per frame x 6,
term-major, oldest first) and reads 16 joint actions: legs as (q_target - default) / scale, wheels raw.
Everything the CPG actor needs beyond that lives inside the module:
  heading features (12)   PR #14's HeadingActor, same filter as the training term
  cpg_state history (72)  the four oscillators (cos theta, sin theta, r) x 6 frames
and the oscillator update + analytic IK that turn the 28 raw actions into joint targets.

  python -m iterations.stride_cpg.deploy CHECKPOINT OUT_DIR [--gait transverse] [--template deploy.yaml]
"""
import argparse
import math
import shutil
from pathlib import Path

import torch
import yaml
from torch import nn

from iterations.stride_control.policy import HeadingActor, build_mlp
from iterations.stride_cpg import cpg as _cpg
from iterations.stride_cpg.cpg import H0, L_CALF, L_THIGH, D_LAT, Q_HI, Q_LO, Q_STAND, X0, CpgParams

GAITS = getattr(_cpg, "GAITS", {})          # stride-cpg/version-1's cpg.py predates coupled gaits

LEGS = ("FL", "FR", "RL", "RR")


class CpgCore(nn.Module):
    """372 inputs (360 contract + 12 heading) -> 16 deploy actions, with the oscillators as state."""

    def __init__(self, mlp: nn.Module, p: CpgParams, dt: float = 0.02):
        super().__init__()
        self.mlp = mlp
        self.dt = float(dt)
        self.dstep, self.fmax, self.gc, self.gp = float(p.dstep), float(p.fmax), float(p.gc), float(p.gp)
        self.alpha = float(1.0 - math.exp(-dt / p.tau_r))
        self.dz_lo, self.dz_hi = float(p.dz_lo), float(p.dz_hi)
        self.res_move = float(getattr(p, "res_move", -1.0))      # gait-gate settings; absent / -1 = off
        self.mu_floor = float(getattr(p, "mu_floor", -1.0))
        self.v_gait = float(getattr(p, "v_gait", 3.5))
        gait = getattr(p, "gait", "free")
        self.coupling = float(p.coupling) if gait in GAITS else 0.0
        self.coupled = gait in GAITS
        offsets = [2 * math.pi * GAITS[gait][l] for l in LEGS] if self.coupled else [0.0, math.pi, math.pi, 0.0]
        self.register_buffer("offsets", torch.tensor(offsets))
        self.register_buffer("side", torch.tensor([1.0, -1.0, 1.0, -1.0]))
        self.register_buffer("res_lim", torch.tensor([p.res_hip, p.res_leg, p.res_leg]))
        self.register_buffer("res_gain", torch.tensor([0.05, 0.25, 0.25]))
        self.register_buffer("q_lo", Q_LO * 0.95)
        self.register_buffer("q_hi", Q_HI * 0.95)
        self.register_buffer("default", torch.tensor(Q_STAND))
        self.register_buffer("scale", torch.tensor([0.125, 0.25, 0.25]))
        self.register_buffer("r", torch.zeros(4))
        self.register_buffer("theta", torch.tensor(offsets))
        self.register_buffer("history", torch.zeros(1, 72))
        self.register_buffer("started", torch.zeros(1, dtype=torch.bool))
        self.h0, self.x0, self.d_lat = float(H0), float(X0), float(D_LAT)
        self.l1, self.l2 = float(L_THIGH), float(L_CALF)

    @torch.jit.export
    def reset(self):
        self.r.zero_()
        self.theta.copy_(self.offsets)
        self.history.zero_()
        self.started.zero_()

    def _state(self) -> torch.Tensor:
        return torch.stack([torch.cos(self.theta), torch.sin(self.theta), self.r], dim=-1).reshape(1, 12)

    def _ik(self, x: torch.Tensor, y: torch.Tensor, z: torch.Tensor) -> torch.Tensor:
        d = self.side * self.d_lat
        lp = torch.sqrt((y * y + z * z - d * d).clamp(min=1e-6))
        q1 = torch.atan2(z, y) - torch.atan2(-lp, d)
        q1 = torch.atan2(torch.sin(q1), torch.cos(q1))
        r2 = x * x + lp * lp
        cos3 = ((r2 - self.l1 ** 2 - self.l2 ** 2) / (2 * self.l1 * self.l2)).clamp(-1.0, 1.0)
        q3 = -torch.acos(cos3)
        q2 = torch.atan2(-x, lp) - torch.atan2(self.l2 * torch.sin(q3), self.l1 + self.l2 * torch.cos(q3))
        return torch.stack([q1, q2, q3], dim=-1)

    def forward(self, observation: torch.Tensor) -> torch.Tensor:
        backfilled = True
        offset = 0
        for width in [3, 3, 3, 16, 16, 16, 3]:
            block = observation[:, offset:offset + width * 6].reshape(6, width)
            backfilled = backfilled and bool(torch.all(block == block[-1:]))
            offset += width * 6
        if backfilled or not bool(self.started.item()):
            self.reset()
        state = self._state()
        if bool(self.started.item()):
            self.history.copy_(torch.cat([self.history[:, 12:], state], dim=1))
        else:
            self.history.copy_(state.repeat(1, 6))
        self.started.fill_(True)

        a = self.mlp(torch.cat([observation, self.history], dim=1)).reshape(4, 7)
        mu = (0.5 + 0.5 * a[:, 0]).clamp(0.0, 1.0)
        f = (self.fmax * (0.5 + 0.5 * a[:, 1])).clamp(0.0, self.fmax)
        dz = (0.05 * a[:, 2]).clamp(self.dz_lo, self.dz_hi)
        res = torch.max(torch.min(self.res_gain * a[:, 3:6], self.res_lim), -self.res_lim)
        cmd = observation[:, 15:18]                 # newest frame of the velocity command
        if self.res_move >= 0.0 and float(torch.linalg.vector_norm(cmd[0, :2])) > 0.5:
            lim = torch.stack([self.res_lim[0], self.res_lim[0] * 0.0 + self.res_move, self.res_lim[0] * 0.0 + self.res_move])
            res = torch.max(torch.min(res, lim), -lim)
        if self.mu_floor >= 0.0 and float(cmd[0, 0]) > self.v_gait:
            mu = mu.clamp(min=self.mu_floor)
        r = self.r + self.alpha * (mu - self.r)
        omega = 2 * math.pi * f
        if self.coupled:
            # Training updates the legs one at a time (FL, FR, RL, RR): each leg's coupling sees the
            # already-advanced phases of the legs before it. Same order here.
            theta = self.theta.clone()
            for i in range(4):
                pull = self.coupling * torch.sin(theta - theta[i] + self.offsets[i] - self.offsets).sum()
                theta[i] = torch.remainder(theta[i] + (omega[i] + pull) * self.dt, 2 * math.pi)
        else:
            theta = torch.remainder(self.theta + omega * self.dt, 2 * math.pi)
        self.r.copy_(r)
        self.theta.copy_(theta)
        s = torch.sin(theta)
        lift = torch.where(s > 0, self.gc * s, self.gp * s) * (r / 0.2).clamp(max=1.0)
        x = self.x0 - self.dstep * r * torch.cos(theta)
        y = self.side * self.d_lat
        z = -(self.h0 - dz) + lift
        q = self._ik(x, y, z) + res
        q = torch.max(torch.min(q, self.q_hi), self.q_lo)
        legs = (q - self.default) / self.scale
        return torch.cat([legs, a[:, 6:7]], dim=1).reshape(1, 16)


def build(checkpoint: str, gait: str):
    ck = torch.load(checkpoint, map_location="cpu", weights_only=False)
    mlp = build_mlp(ck["actor_state_dict"], "elu")
    p = CpgParams()
    p.gait = gait
    core = CpgCore(mlp, p)
    policy = HeadingActor(core, tau_i=20.0, tau_e=0.5, gate_start=0.3, yaw_rate_blend=1.0)
    return torch.jit.script(policy.eval())


def deploy_yaml(template: Path) -> dict:
    contract = yaml.safe_load(template.read_text())
    default = []
    for _ in LEGS:
        default += [float(v) for v in Q_STAND] + [0.0]
    contract["default_joint_pos"] = default
    for leg in LEGS:
        contract["actions"][f"Vel_{leg}"]["scale"] = [10.0]       # training wheel action scale
    # PR #17's router-specific sections do not describe this policy
    for key in ("policy_state", "conditional_command_limits", "pose_gate", "traction_gate", "sprint_adapter",
                "composition_note", "experimental_command_envelope"):
        contract.pop(key, None)
    contract["twist_command"] = {"lin_vel_x": [-0.5, 9.5], "lin_vel_y": [-0.5, 0.5], "ang_vel_z": [-1.0, 1.0]}
    contract["pose_command"]["height_range"] = [-0.12, 0.03]
    contract["pose_command"]["pitch_range"] = [-0.05, 0.05]
    contract["pose_command"]["roll_range"] = [-0.12, 0.12]
    contract["policy_state"] = {
        "stateful": True, "kind": "heading_filters_and_cpg_oscillators", "batch_size": 1,
        "call": "one chronological call every 0.02 seconds",
        "reset": "call reset() at episode start; full observation backfill also resets"}
    return contract


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("checkpoint")
    ap.add_argument("out_dir")
    ap.add_argument("--gait", default="free")
    ap.add_argument("--template", required=True, help="PR #17 deploy.yaml to copy the contract from")
    args = ap.parse_args()
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    build(args.checkpoint, args.gait).save(str(out / "final.pt"))
    (out / "deploy.yaml").write_text(yaml.safe_dump(deploy_yaml(Path(args.template)), sort_keys=False))
    agent = Path(args.template).with_name("agent.yaml")
    if agent.exists():
        shutil.copy2(agent, out / "agent.yaml")
    print("wrote", out / "final.pt", out / "deploy.yaml")
