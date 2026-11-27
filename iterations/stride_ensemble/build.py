"""Command-routed ensemble of three frozen deploy policies (360 in / 16 out each) as one TorchScript final.pt.

    python -m iterations.stride_ensemble.build --forward <final.pt> --lateral <final.pt> --spin <final.pt> --out <dir>

Experts (ensemble v1, 28 Nov 2026):
  forward  stride-cpg/version-1 sprint actor   (fast, safe forward motion)
  lateral  stride-locked-gate_v2 (team iteration, 26 Nov) lk_free model_2950    (best sideways tracking)
  spin     stride-locked-bench_v2 (team iteration, 26 Nov) bk_free model_2850   (turning in place, trained on the
           measured motor curve with a penalty above 90 % of it)

Router (command only, newest frame of the observation; hysteresis so it does not flicker):
  enter LATERAL  |vx| < 1.0 and |vy| >= 0.15          leave when |vy| < 0.08 or |vx| > 1.3
  enter SPIN     |vx| < 1.0 and |wz| >= 0.30 and |vy| < 0.15     leave when |wz| < 0.15 or |vx| > 1.3 or |vy| >= 0.15
  otherwise FORWARD (also standing still: stride v1 stands best)
Hand-over: expert weights move linearly to the chosen expert over FADE_S (0.2 s); the output is the weighted mix of
the experts' joint targets (in the ensemble's action units, which is linear in the targets).

Contracts: all three use the same observation terms, scales, history and action scales; only the default joint pose
differs (rear thigh / calf 0.65 / -1.44 for stride-cpg, 0.87 / -1.37528 for stride-locked). Each expert therefore sees the
observation re-expressed in its own defaults (joint_pos_rel and last_action columns of all six frames) and its action
is converted back to the ensemble's defaults. Every expert is called every step, so each keeps its internal state
(heading filters, CPG oscillators) current and a hand-over needs no warm-up.
"""
import argparse
import json
import shutil
from pathlib import Path

import torch
import yaml
from torch import nn

FWD, LAT, SPIN = 0, 1, 2
JP0, ACT0, W, FRAMES = 54, 246, 16, 6


class Ensemble(nn.Module):
    def __init__(self, experts, defaults, ens_default, scale, fade_s=0.2, dt=0.02):
        super().__init__()
        self.forward_expert, self.lateral_expert, self.spin_expert = experts
        # per expert: d_ens - d_k (joint units) and its action-unit equivalent (d_ens - d_k) / scale
        dq = torch.stack([ens_default - d for d in defaults])                       # [3, 16]
        self.register_buffer("dq", dq)
        self.register_buffer("da", dq / scale)
        self.step = float(dt / fade_s)
        self.register_buffer("weights", torch.tensor([1.0, 0.0, 0.0]))
        self.register_buffer("mode", torch.zeros(1, dtype=torch.long))
        self.register_buffer("started", torch.zeros(1, dtype=torch.bool))

    @torch.jit.export
    def reset(self):
        self.forward_expert.reset()
        self.lateral_expert.reset()
        self.spin_expert.reset()
        self.weights.copy_(torch.tensor([1.0, 0.0, 0.0]))
        self.mode.zero_()
        self.started.zero_()

    def _to_expert(self, obs: torch.Tensor, k: int) -> torch.Tensor:
        if not bool(torch.any(self.dq[k] != 0)):
            return obs
        o = obs.clone()
        for f in range(6):                                # joint_pos_rel block at 54, last_action at 246, 16 wide
            o[:, 54 + 16 * f:70 + 16 * f] += self.dq[k]
            o[:, 246 + 16 * f:262 + 16 * f] += self.da[k]
        return o

    def _route(self, cmd: torch.Tensor) -> int:
        # modes: 0 forward, 1 lateral, 2 spin
        vx, vy, wz = abs(float(cmd[0])), abs(float(cmd[1])), abs(float(cmd[2]))
        m = int(self.mode.item())
        if m == 1 and (vy < 0.08 or vx > 1.3):
            m = 0
        if m == 2 and (wz < 0.15 or vx > 1.3 or vy >= 0.15):
            m = 0
        if m == 0 and vx < 1.0:
            if vy >= 0.15:
                m = 1
            elif wz >= 0.30:
                m = 2
        return m

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        backfilled = True
        offset = 0
        for width in [3, 3, 3, 16, 16, 16, 3]:
            block = obs[:, offset:offset + width * 6].reshape(6, width)
            backfilled = backfilled and bool(torch.all(block == block[-1:]))
            offset += width * 6
        if backfilled or not bool(self.started.item()):
            self.weights.copy_(torch.tensor([1.0, 0.0, 0.0]))
            self.mode.zero_()
        cmd = obs[0, 15:18]                              # newest frame of the velocity command
        m = self._route(cmd)
        if not bool(self.started.item()):
            self.weights.zero_()
            self.weights[m] = 1.0
        self.mode.fill_(m)
        target = torch.zeros(3)
        target[m] = 1.0
        w = self.weights + torch.clamp(target - self.weights, -self.step, self.step)
        w = w / w.sum()
        self.weights.copy_(w)
        self.started.fill_(True)
        a0 = self.forward_expert(self._to_expert(obs, 0)) - self.da[0]
        a1 = self.lateral_expert(self._to_expert(obs, 1)) - self.da[1]
        a2 = self.spin_expert(self._to_expert(obs, 2)) - self.da[2]
        return w[0] * a0 + w[1] * a1 + w[2] * a2


def build(forward, lateral, spin, out: Path, fade_s=0.2, names=("forward", "lateral", "spin")):
    paths = [Path(forward), Path(lateral), Path(spin)]
    contracts = [yaml.safe_load(p.with_name("deploy.yaml").read_text()) for p in paths]
    ens = contracts[0]
    for c in contracts[1:]:
        for key in ("history_layout", "history_size", "num_one_step_obs"):
            if c[key] != ens[key]:
                raise ValueError(f"contract mismatch in {key}")
        if [o["name"] for o in c["observations"]] != [o["name"] for o in ens["observations"]]:
            raise ValueError("observation terms differ")
        for n, a in c["actions"].items():
            if a.get("scale") != ens["actions"][n].get("scale"):
                raise ValueError(f"action scale differs for {n}")
    scale = torch.tensor([s for n in ("FL", "FR", "RL", "RR") for s in
                          ens["actions"][f"Pos_{n}"]["scale"] + ens["actions"][f"Vel_{n}"]["scale"]], dtype=torch.float32)
    defaults = [torch.tensor(c["default_joint_pos"], dtype=torch.float32) for c in contracts]
    for d in defaults:
        d[3::4] = 0.0                                    # wheels are velocity joints: no offset
    experts = [torch.jit.load(str(p)) for p in paths]
    module = Ensemble(experts, defaults, defaults[0], scale, fade_s=fade_s)
    scripted = torch.jit.script(module.eval())
    out.mkdir(parents=True, exist_ok=True)
    scripted.save(str(out / "final.pt"))
    contract = dict(ens)
    contract["policy_state"] = {"stateful": True, "kind": "command_routed_ensemble", "batch_size": 1,
                                "call": "one chronological call every 0.02 seconds",
                                "reset": "call reset() at episode start; full observation backfill also resets",
                                "experts": {"forward": names[0], "lateral": names[1], "spin": names[2]},
                                "router": {"lateral": "|vx|<1.0 and |vy|>=0.15 (leave |vy|<0.08 or |vx|>1.3)",
                                           "spin": "|vx|<1.0 and |wz|>=0.30 and |vy|<0.15 (leave |wz|<0.15, |vx|>1.3 or |vy|>=0.15)",
                                           "forward": "otherwise"},
                                "fade_s": fade_s}
    (out / "deploy.yaml").write_text(yaml.safe_dump(contract, sort_keys=False))
    shutil.copy2(paths[0].with_name("agent.yaml"), out / "agent.yaml")
    (out / "ensemble.json").write_text(json.dumps({"experts": dict(zip(("forward", "lateral", "spin"), names)),
                                                   "expert_sha256": [__import__("hashlib").sha256(p.read_bytes()).hexdigest() for p in paths],
                                                   "fade_s": fade_s,
                                                   "default_offsets": [d.tolist() for d in defaults]}, indent=1))
    return out / "final.pt"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--forward", required=True)
    ap.add_argument("--lateral", required=True)
    ap.add_argument("--spin", required=True)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--fade-s", type=float, default=0.2)
    ap.add_argument("--names", default="stride-cpg/version-1,stride-locked-gate_v2,stride-locked-bench_v2")
    a = ap.parse_args()
    print(build(a.forward, a.lateral, a.spin, a.out, a.fade_s, tuple(a.names.split(","))))
