"""Round trip: extracting the shipped baseline and sprint actors and swapping them back gives an identical policy output."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import torch

R = Path(__file__).resolve().parents[2]
BUILD = R / "risk_fixes/build"
sys.path.insert(0, str(BUILD))
from swap import traction

with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    PKG = d / "pkg"
    PKG.mkdir()
    shutil.copy(R / "submission/final.pt", PKG / "policy.pt")
    m = torch.jit.load(str(PKG / "policy.pt"))
    t = traction(m)
    for name, core in (("b", t.baseline.nominal.core.core), ("s", t.sprint.expert.core.core)):
        sd = {f"mlp.{k}": v.detach().clone() for k, v in core.named_parameters()}
        torch.save({"actor_state_dict": sd}, d / f"{name}.pt")
    subprocess.run([sys.executable, "-I", str(BUILD / "swap.py"), str(PKG), str(d / "out"),
                    "--sprint", str(d / "s.pt"), "--baseline", str(d / "b.pt")], check=True)
    a, b = torch.jit.load(str(PKG / "policy.pt")), torch.jit.load(str(d / "out/policy.pt"))
    torch.manual_seed(0)
    for _ in range(3):
        x = torch.randn(1, 360) * 0.3
        assert torch.equal(a(x), b(x))
print("swap round trip ok")
