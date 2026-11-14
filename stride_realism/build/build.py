"""Build this PR's final.pt from PR #17's: swap in the realism-trained sprint actor and lower the sprint-confidence gate.

    python -I stride_realism/build/build.py <pr17_final.pt> <model_N.pt> <out_dir> <gate>      # shipped: gate 0.7

1. Sprint actor: the rsl_rl actor tensors mlp.{0,2,4,6} of the training checkpoint replace
   m.fast.m.sprint.expert.core.core.{0,2,4,6} (the same 4-layer MLP; PR #14's selected_sprint model_400 sits there in
   PR #17). The sprint adapter (command calibration, calf/thigh gains), the other 4 actors and every wrapper are kept.
2. Gate: TractionPolicy.threshold 0.9 -> <gate> and recovery_confidence_threshold 0.35 -> 0. Under realistic sensing
   (Mahony attitude, sensor noise, 5 ms delay) PR #17's sprint-confidence classifiers rarely pass 0.9, so the sprint
   never engages and the 3 m/s recovery route holds the robot whenever the request is above 7 m/s. At 0.7 the sprint
   engages under realistic sensing, while the classifiers still reject it on rubble (at 0 they do not; see README).
   The tilt / body-rate / orientation-innovation guard is unchanged.
3. TorchScript *.debug_pkl members are dropped (they record local paths), as in PR #17's build.
Prints the max action difference against the unmodified file with the sprint actor and gate restored (must be 0).
"""
import sys
import zipfile
from pathlib import Path

import torch

src, ckpt, out, thr = sys.argv[1], sys.argv[2], Path(sys.argv[3]), float(sys.argv[4])
assert 0.0 <= thr <= 0.9, thr
out.mkdir(parents=True, exist_ok=True)
m = torch.jit.load(src)
gate = m.m.fast.m
core = dict(gate.sprint.expert.core.core.named_parameters())
sd = torch.load(ckpt, map_location="cpu", weights_only=False)["actor_state_dict"]
old = {k: v.clone() for k, v in core.items()}
with torch.no_grad():
    for i in (0, 2, 4, 6):
        for t in ("weight", "bias"):
            assert core[f"{i}.{t}"].shape == sd[f"mlp.{i}.{t}"].shape, (i, t)
            core[f"{i}.{t}"].copy_(sd[f"mlp.{i}.{t}"])
gate.threshold = thr
gate.recovery_confidence_threshold = 0.0
tmp = out / "policy_debug.pt"
torch.jit.save(m, str(tmp))
with zipfile.ZipFile(tmp) as zi, zipfile.ZipFile(out / "final.pt", "w", zipfile.ZIP_STORED) as zo:
    for info in zi.infolist():
        if not info.filename.endswith(".debug_pkl"):
            zo.writestr(info, zi.read(info.filename), compress_type=zipfile.ZIP_STORED)
tmp.unlink()

# self-check: undo both changes on the built file; it must act exactly like PR #17's
a, b = torch.jit.load(src), torch.jit.load(str(out / "final.pt"))
bg = b.m.fast.m
assert bg.threshold == thr and bg.recovery_confidence_threshold == 0.0
with torch.no_grad():
    for k, v in bg.sprint.expert.core.core.named_parameters():
        assert torch.equal(v, sd[f"mlp.{k}"]), k
        v.copy_(old[k])
gate_thr = (float(a.m.fast.m.threshold), float(a.m.fast.m.recovery_confidence_threshold))
bg.threshold, bg.recovery_confidence_threshold = gate_thr
torch.manual_seed(1)
worst = 0.0
for ep in range(4):
    a.reset(); b.reset()
    for t in range(256):
        x = torch.randn(1, 360) * 0.5
        x[:, 0:18:3] = 8.5  # full forward command: the sprint path is live
        with torch.no_grad():
            worst = max(worst, (a(x) - b(x)).abs().max().item())
print(f"built {out / 'final.pt'}; restored copy vs PR #17: max abs action diff {worst} (gate {gate_thr})")
assert worst == 0.0
