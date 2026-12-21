"""Put one of our legs-only gallop actors into Stride v3's composition (stride-gallop).

    python build_gallop.py <out_dir> <gallop model_N.pt> [--slots nominal,robust,sprint] [--mirror 0.0]

Same deploy contract (joints, action scales, PD gains, obs terms/scales all identical; checked), so only
tensors change. Our actor takes the 360 obs; Stride's slots take 372 (+12 heading-filter inputs), which
get zero weights. Mirror averaging in the replaced slots is set to --mirror (default 0: a transverse
gallop has a lead leg; averaging with its mirror forces each pair half a stride apart).
The sprint adapter is made neutral (output scale 1, identity command calibration), and the
confidence-based switch to the 3 m/s recovery actor is turned off (the sprint classifier was trained
on Stride's gait). Kept from Stride: gate, pose actor, recovery after a push/disturbance.
"""
import argparse
import shutil
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
SRC = HERE / "submission"
SLOTS = {"nominal": "baseline.nominal.core", "robust": "robust.core",
         "sprint": "sprint.expert.core", "recovery": "recovery_experts.0.core", "pose": "baseline.pose.core"}

ap = argparse.ArgumentParser()
ap.add_argument("out"); ap.add_argument("gallop")
ap.add_argument("--slots", default="nominal,robust,sprint")
ap.add_argument("--mirror", type=float, default=0.0)
a = ap.parse_args()

sd = torch.load(a.gallop, map_location="cpu", weights_only=False)["actor_state_dict"]
m = torch.jit.load(str(SRC / "final.pt"), map_location="cpu")
mods = dict(m.named_modules())
with torch.no_grad():
    for name in a.slots.split(","):
        refl = mods[SLOTS[name]]
        params = dict(mods[SLOTS[name] + ".core"].named_parameters())
        for k, v in sd.items():
            if not k.startswith("mlp."):
                continue
            p = params[k[4:]]
            if k == "mlp.0.weight":                          # 360 obs columns; heading-filter columns -> 0
                assert v.shape == (p.shape[0], 360) and p.shape[1] == 372, (p.shape, v.shape)
                p.zero_(); p[:, :360].copy_(v)
            else:
                assert p.shape == v.shape, (name, k, p.shape, v.shape)
                p.copy_(v)
        refl.weight = a.mirror
        print(f"[gallop] {name} <- {a.gallop} (mirror {a.mirror})")
    if "sprint" in a.slots.split(","):
        m.sprint.scale.fill_(1.0)
        k = m.sprint.command_calibration
        k.copy_(torch.stack([k[:, 0], k[:, 0]], dim=1))     # identity: internal request = command
        print("[gallop] sprint adapter neutral, calibration", k.tolist())
m.recovery_confidence_threshold = 0.0                        # no confidence-based hand-over to recovery
out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
m.save(str(out / "policy.pt")); shutil.copy(out / "policy.pt", out / "final.pt")
for f in ("deploy.yaml", "agent.yaml"):
    shutil.copy(SRC / f, out / f)
r = torch.jit.load(str(out / "policy.pt")); r.reset()
print("[gallop] loads, action", tuple(r(torch.zeros(1, 360)).shape))
