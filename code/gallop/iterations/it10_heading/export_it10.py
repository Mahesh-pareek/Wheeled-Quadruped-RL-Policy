"""Export an it10 checkpoint as a deploy-contract TorchScript policy.

    python iterations/it10_heading/export_it10.py <model_N.pt> <out_dir> [--sym 0.5]

Writes <out_dir>/policy.pt (360-d input, 16 actions, scripted) and
<out_dir>/params/{deploy,agent}.yaml. The input contract is the stock one:
heading features, if the checkpoint has them, are computed inside the module
(features.HeadingWrapper), so deploy.yaml drops the training-only
``heading_feat`` entry and keeps num_one_step_obs = 60.

--sym a: a(x) = (1 - a) pi(x) + a M pi(M x), exact mirror equivariance at
a = 0.5. M flips the heading features too (they are yaw quantities).
"""

import argparse
import shutil
import sys
from pathlib import Path

import torch
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from rsl_rl.modules import MLP  # noqa: E402

from iterations.it10_heading.features import HeadingWrapper  # noqa: E402

TERMS = [("cmd", 3), ("angv", 3), ("grav", 3), ("jpos", 16), ("jvel", 16), ("act", 16), ("pose", 3)]
FRAME = {"cmd": ([0, 1, 2], [1., -1., -1.]), "angv": ([0, 1, 2], [-1., 1., -1.]),
         "grav": ([0, 1, 2], [1., -1., 1.]), "pose": ([0, 1, 2], [1., 1., -1.]),
         "feat": ([0, 1], [-1., -1.])}
LEG_SWAP = (1, 0, 3, 2)


def joint_map():
    perm = [4 * LEG_SWAP[leg] + j for leg in range(4) for j in range(4)]
    sign = [-1.0 if j == 0 else 1.0 for _ in range(4) for j in range(4)]
    return perm, sign


def obs_maps(with_feat, hist=6):
    terms = TERMS + ([("feat", 2)] if with_feat else [])
    perm, sign, start = [], [], 0
    for name, w in terms:
        fp, fs = FRAME.get(name, joint_map())
        for h in range(hist):
            b = start + h * w
            perm += [b + p for p in fp]
            sign += fs
        start += w * hist
    return torch.tensor(perm), torch.tensor(sign)


class SymMLP(torch.nn.Module):
    def __init__(self, mlp, with_feat, alpha):
        super().__init__()
        self.mlp = mlp
        op, os_ = obs_maps(with_feat)
        ap, as_ = joint_map()
        self.register_buffer("op", op)
        self.register_buffer("osign", os_)
        self.register_buffer("ap", torch.tensor(ap))
        self.register_buffer("asign", torch.tensor(as_))
        self.alpha = float(alpha)

    def forward(self, x):
        a = self.mlp(x)
        am = self.mlp(x[:, self.op] * self.osign)[:, self.ap] * self.asign
        return (1.0 - self.alpha) * a + self.alpha * am


class Plain(torch.nn.Module):
    def __init__(self, mlp):
        super().__init__()
        self.mlp = mlp

    def forward(self, x):
        return self.mlp(x)


def build(ckpt, sym=0.0, tau_i=4.0, tau_e=0.5, gate_v0=0.0):
    sd = torch.load(ckpt, map_location="cpu", weights_only=False)["actor_state_dict"]
    head = {k[4:]: v for k, v in sd.items() if k.startswith("mlp.")}
    in_dim = head["0.weight"].shape[1]
    hidden = tuple(head[f"{i}.weight"].shape[0] for i in (0, 2, 4))
    mlp = MLP(in_dim, 16, hidden, "elu")
    mlp.load_state_dict(head, strict=True)
    mlp.eval()
    with_feat = in_dim == 372
    assert in_dim in (360, 372), in_dim
    core = SymMLP(mlp, with_feat, sym) if sym else mlp
    module = HeadingWrapper(core, tau_i=tau_i, tau_e=tau_e, gate_v0=gate_v0) if with_feat else Plain(core)
    for p in module.parameters():
        p.requires_grad_(False)
    return torch.jit.script(module.eval()), with_feat


def clean_deploy(src_params, dst_params, with_feat=False):
    dst_params.mkdir(parents=True, exist_ok=True)
    d = yaml.safe_load(open(src_params / "deploy.yaml"))
    d["observations"] = [o for o in d["observations"] if o.get("name") != "heading_feat"]
    d["num_one_step_obs"] = 60
    if with_feat:
        # export_final.py's contract: hidden state must be declared here.
        d["policy_state"] = {
            "stateful": True,
            "kind": "heading_integrator",
            "call": "exactly once per 50 Hz control step, in order, batch size 1",
            "reset": "automatic on the first call and whenever the observation history "
                     "is backfilled (episode start); policy.reset() also resets it",
            "state": "leaky integral (tau 4 s) and low-pass (tau 0.5 s) of measured "
                     "yaw rate minus commanded yaw rate, plus their 6-frame history",
        }
    yaml.safe_dump(d, open(dst_params / "deploy.yaml", "w"), sort_keys=False)
    if (src_params / "agent.yaml").exists():
        shutil.copy(src_params / "agent.yaml", dst_params / "agent.yaml")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("ckpt")
    ap.add_argument("out_dir")
    ap.add_argument("--sym", type=float, default=0.0)
    ap.add_argument("--params", help="params/ dir (default: next to ckpt)")
    ap.add_argument("--tau_i", type=float, default=4.0, help="must match the run's XT10_TAU_I")
    ap.add_argument("--tau_e", type=float, default=0.5, help="must match the run's XT10_TAU_E")
    ap.add_argument("--gate_v0", type=float, default=0.0, help="must match the run's XT10_GATE_V0")
    a = ap.parse_args()
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    mod, with_feat = build(a.ckpt, a.sym, a.tau_i, a.tau_e, a.gate_v0)
    x = torch.zeros(1, 360)
    with torch.no_grad():
        y = mod(x)
    assert y.shape == (1, 16)
    if with_feat:
        mod.reset()  # ship with clean integrator state (the test call above set it)
    mod.save(str(out / "policy.pt"))
    params = Path(a.params) if a.params else Path(a.ckpt).parent / "params"
    clean_deploy(params, out / "params", with_feat)
    print(f"[export] {out/'policy.pt'} feat={with_feat} sym={a.sym}")
