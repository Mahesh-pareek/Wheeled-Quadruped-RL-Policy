"""Proposed final v1 = PR #35's tree with the 3 sprint-confidence classifiers replaced by a constant 1.

    python -I build_final_v1.py <PR-35 tree> <out dir>
Gate: max action difference vs PR #35's submission/final.pt over build.py's 3,072-step sweep must be 0.
"""
import sys
from pathlib import Path

import torch
import yaml

tree, out = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(tree / "policy"))
import build as B  # noqa: E402  (PR #35's policy/build.py: strip, sweep)
from tree import build  # noqa: E402
from blocks import StrideV3  # noqa: E402


class One(torch.nn.Module):
    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        return torch.ones(obs.shape[0], 1)

    @torch.jit.export
    def reset(self):
        pass


m = build(tree / "policy/nets", yaml.safe_load(open(tree / "submission/deploy.yaml")))
s = [x for x in m.modules() if isinstance(x, StrideV3)]
assert len(s) == 1
s[0].classifiers = torch.nn.ModuleList([One()])
out.mkdir(parents=True, exist_ok=True)
raw = out / "final_raw.pt"
torch.jit.script(m).save(str(raw))
B.strip(raw, out / "final.pt")
raw.unlink()
d = B.sweep(torch.jit.load(str(out / "final.pt")), torch.jit.load(str(tree / "submission/final.pt")))
n = sum(p.numel() for p in torch.jit.load(str(out / "final.pt")).parameters())
print(f"final_v1: {n:,} parameters; max action difference vs PR #35 final.pt over 3,072 stateful steps: {d}")
assert d == 0.0
