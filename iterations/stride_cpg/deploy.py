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
import copy
import math
import shutil
from pathlib import Path
from typing import Optional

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

    def __init__(self, mlp: nn.Module, p: CpgParams, dt: float = 0.02, encoder: Optional[nn.Module] = None):
        super().__init__()
        self.mlp = mlp
        # ULT student (ult.py): 15-frame buffer of the 74-value step, transformer -> 32 extra MLP inputs
        self.use_ult = encoder is not None
        self.encoder = encoder if encoder is not None else nn.Identity()
        self.register_buffer("tokens", torch.zeros(1, 15, 74))
        self.register_buffer("fresh_tokens", torch.ones(1, dtype=torch.bool))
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
        self.tokens.zero_()
        self.fresh_tokens.fill_(True)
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

        x = torch.cat([observation, self.history], dim=1)
        if self.use_ult:
            # newest frame of each actor term (term-major, 6 frames): cmd, gyro, gravity, joint pos/vel,
            # previous action, pose command; then the newest heading features and oscillator state
            frame = torch.cat([observation[:, 15:18], observation[:, 33:36], observation[:, 51:54],
                               observation[:, 134:150], observation[:, 230:246], observation[:, 326:342],
                               observation[:, 357:360], observation[:, 370:372], state], dim=1)
            if bool(self.fresh_tokens.item()):
                self.tokens.copy_(frame.unsqueeze(1).repeat(1, 15, 1))
            else:
                self.tokens.copy_(torch.cat([self.tokens[:, 1:], frame.unsqueeze(1)], dim=1))
            self.fresh_tokens.fill_(False)
            z = self.encoder(self.tokens)
            x = torch.cat([x, z], dim=1)
        a = self.mlp(x).reshape(4, 7)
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
    sd = ck["actor_state_dict"]
    mlp = build_mlp(sd, "elu")
    encoder = None
    if "encoder.embed.weight" in sd:                  # ULT actor: keep the student encoder (z only)
        from iterations.stride_cpg.ult import HistoryEncoder

        class Student(nn.Module):
            def __init__(self):
                super().__init__()
                self.enc = HistoryEncoder()

            def forward(self, tokens: torch.Tensor) -> torch.Tensor:
                z, _ = self.enc(tokens)
                return z

        encoder = Student()
        encoder.enc.load_state_dict({k[len("encoder."):]: v for k, v in sd.items() if k.startswith("encoder.")})
        encoder.eval()
    p = CpgParams()
    p.gait = gait
    core = CpgCore(mlp, p, encoder=encoder)
    policy = HeadingActor(core, tau_i=20.0, tau_e=0.5, gate_start=0.3, yaw_rate_blend=1.0)
    return torch.jit.script(policy.eval())


# The run's params/deploy.yaml describes the TRAINING contract (28 CPG actions, 74-value step with the
# heading features and oscillator state, the training IMU model). final.pt moves the heading filter, the
# oscillators and the IK inside the module, so the evaluator sees PR #14's 360-in / 16-out contract.
# derive_contract() makes exactly these edits to the run's own file and nothing else:
OBS_FUNC = {"measured_gyro": "builtin_sensor",                # evaluator reads the raw IMU; training modelled
            "imu_gravity": "projected_gravity",               # its lag and bias around the same quantity
            "target_equivalent_action": "last_action"}       # same values: final.pt outputs these units
INSIDE_MODULE = ("heading_feat", "cpg_state")                 # computed inside final.pt
LEG_SCALE = [0.125, 0.25, 0.25]                               # final.pt's leg outputs: (q_target - default) / scale
POLICY_STATE = {"stateful": True, "kind": "heading_filters_and_cpg_oscillators", "batch_size": 1,
                "call": "one chronological call every 0.02 seconds",
                "reset": "call reset() at episode start; full observation backfill also resets"}


def derive_contract(run_deploy: dict) -> dict:
    """Evaluator deploy.yaml from the run's own params/deploy.yaml (see the comment above)."""
    contract = copy.deepcopy(run_deploy)
    obs = [o for o in contract["observations"] if o["name"] not in INSIDE_MODULE]
    for o in obs:
        o["func"] = OBS_FUNC.get(o["func"], o["func"])
    contract["observations"] = obs
    widths = {"velocity_commands": 3, "base_ang_vel": 3, "projected_gravity": 3, "joint_pos_rel": 16,
              "joint_vel_rel": 16, "last_action": 16, "pose_commands": 3}
    if [o["name"] for o in obs] != list(widths):
        raise ValueError(f"unexpected observation terms {[o['name'] for o in obs]}")
    contract["num_one_step_obs"] = sum(widths.values())          # 60
    for leg in LEGS:
        term = contract["actions"][f"Pos_{leg}"]
        term["kind"] = "position"
        term["scale"] = list(LEG_SCALE)
    contract["policy_state"] = dict(POLICY_STATE)
    return contract


def write_contract(run_params: Path, out: Path):
    """submission/deploy.yaml (derived) and agent.yaml (byte copy) from a run's params/ folder."""
    run_deploy = yaml.safe_load((run_params / "deploy.yaml").read_text())
    (out / "deploy.yaml").write_text(yaml.safe_dump(derive_contract(run_deploy), sort_keys=False))
    shutil.copyfile(run_params / "agent.yaml", out / "agent.yaml")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("checkpoint")
    ap.add_argument("out_dir")
    ap.add_argument("--gait", default="free")
    ap.add_argument("--run-params", help="the run's params/ folder (default: next to the checkpoint)")
    args = ap.parse_args()
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    build(args.checkpoint, args.gait).save(str(out / "final.pt"))
    write_contract(Path(args.run_params) if args.run_params else Path(args.checkpoint).parent / "params", out)
    print("wrote", out / "final.pt", out / "deploy.yaml", out / "agent.yaml")
