"""Rebuild PR #14's submitted policy from its raw checkpoints with this codebase's
exporter and composer, and check it equals PR #14's final.pt (lineage/stride_control_v3/submission/) exactly.

    python scripts/stride_rmaid/check_parity.py
"""
import sys
import tempfile
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "scripts" / "stride_control", ROOT / "scripts" / "stride_rmaid"):
    sys.path.insert(0, str(p))
from export import export  # noqa: E402
from compose import compose  # noqa: E402

L = ROOT / "lineage"
DRIVERS = {  # slot: (raw checkpoint, params, gain, tau_i) as packed in PR #14's bundle
    "control": ("stride_control_v2/control_training/model_239.pt", "stride_control_v2/control_training/params", 8.0, 4.0),
    "robust": ("stride_control_v2/terrain_training/model_100.pt", "stride_control_v2/terrain_training/params", 0.0, 20.0),
    "sprint": ("stride_control_v3/selected_sprint/model_400.pt", "stride_control_v3/selected_sprint/params", 0.0, 20.0),
    "recovery": ("stride_control_v3/selected_recovery/model_200.pt", "stride_control_v3/selected_recovery/params", 0.0, 20.0),
}

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    slots = {slot: export(L / ckpt, L / params, tmp / slot, symmetry=0.5, gain=gain, tau_i=tau,
                          yaw_rate_blend=1.0).parent for slot, (ckpt, params, gain, tau) in DRIVERS.items()}
    rebuilt = torch.jit.load(str(compose(ROOT / "lineage/stride_control_v3/submission", slots, tmp / "rebuilt")))
    shipped = torch.jit.load(str(ROOT / "lineage/stride_control_v3/submission" / "final.pt"))
    generator = torch.Generator().manual_seed(11)
    worst = 0.0
    with torch.inference_mode():
        for i in range(400):
            if i % 100 == 0:
                shipped.reset(); rebuilt.reset()
            obs = torch.randn(1, 360, generator=generator)
            if i % 3 == 0:
                obs[:, :18:3] = 8.5
                obs[:, 1:18:3] = 0.0
                obs[:, 36:54] = torch.tensor([0.0, 0.0, -1.0]).repeat(6)
            worst = max(worst, float((shipped(obs) - rebuilt(obs)).abs().max()))
print(f"max |shipped - rebuilt| over 400 calls: {worst}")
sys.exit(0 if worst == 0.0 else 1)
