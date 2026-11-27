"""Round trip: extracting PR #27's baseline and sprint and swapping them back gives an identical policy output."""
import subprocess, sys, tempfile
from pathlib import Path

import torch

R = Path(__file__).resolve().parents[2]
PKG = R / "results/pr_evaluations/pr27_stride-hwfaith-v1_ffae78d/pkg"
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    m = torch.jit.load(str(PKG / "policy.pt"))
    sys.path.insert(0, str(Path(__file__).parent))
    from swap import traction
    t = traction(m)
    for name, core in (("b", t.baseline.nominal.core.core), ("s", t.sprint.expert.core.core)):
        sd = {f"mlp.{k}": v.detach().clone() for k, v in core.named_parameters()}
        torch.save({"actor_state_dict": sd}, d / f"{name}.pt")
    subprocess.run([sys.executable, "-I", str(Path(__file__).parent / "swap.py"), str(PKG), str(d / "out"),
                    "--sprint", str(d / "s.pt"), "--baseline", str(d / "b.pt")], check=True)
    a, b = torch.jit.load(str(PKG / "policy.pt")), torch.jit.load(str(d / "out/policy.pt"))
    torch.manual_seed(0)
    for _ in range(3):
        x = torch.randn(1, 360) * 0.3
        assert torch.equal(a(x), b(x))
print("swap round trip ok")
