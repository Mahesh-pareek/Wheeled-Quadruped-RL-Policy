"""Write retrained expert weights into a copy of Stride v3's final.pt (stride-tc95; --control added for stride-gallop).

    python -I build_candidate.py <out_dir> [--robust ckpt] [--sprint ckpt] [--recovery ckpt]
                                 [--force_sprint] [--sprint_calib "0,0;7.5,7.5;8,8.5;8.25,9;8.5,9.5"]

Only tensors change: each expert's 4 linear layers (actor_state_dict mlp.{0,2,4,6}) are copied into
its slot of the TorchScript composition. A --sprint checkpoint is assumed trained from the folded warm
start (adapter output scale already inside the weights), so the adapter's scale buffer is set to 1.
--force_sprint (TEST ONLY): traction threshold -> -1 and recovery rejection off, so the sprint expert
engages whenever the command/guards allow, independent of the (not yet retrained) classifier.
--no_sprint (TEST ONLY): sprint never engages, so robust alone drives above 7.5 m/s.
Writes <out_dir>/policy.pt (+ final.pt copy), deploy.yaml, agent.yaml (v3's, unchanged).
"""
import argparse
import shutil
from pathlib import Path

import torch

from iterations.stride_control.policy import add_integral_gain

HERE = Path(__file__).resolve().parent
SRC = HERE / "submission"

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--robust"); ap.add_argument("--sprint"); ap.add_argument("--recovery")
ap.add_argument("--control")                                  # stride-gallop: baseline.nominal, gets v3's integral gain 8
ap.add_argument("--force_sprint", action="store_true")
ap.add_argument("--no_sprint", action="store_true")
ap.add_argument("--sprint_calib")
a = ap.parse_args()

m = torch.jit.load(str(SRC / "final.pt"), map_location="cpu")
mods = dict(m.named_modules())
slots = {"control": "baseline.nominal.core.core", "robust": "robust.core.core", "sprint": "sprint.expert.core.core", "recovery": "recovery_experts.0.core.core"}
with torch.no_grad():
    for name, slot in slots.items():
        ck = getattr(a, name)
        if not ck:
            continue
        ckd = torch.load(ck, map_location="cpu", weights_only=False)
        if name == "control":                                     # same edit export.py made (verified exact on model 239)
            add_integral_gain(ckd, 8.0)
        sd = ckd["actor_state_dict"]
        params = dict(mods[slot].named_parameters())
        for k, v in sd.items():
            if k.startswith("mlp."):
                p = params[k[4:]]
                if p.shape == v.shape:
                    p.copy_(v)
                else:                                             # 4 Dec: wider nets (STRIDE_HIDDEN): swap the storage
                    assert p.dim() == v.dim(), (name, k, p.shape, v.shape)
                    p.set_(v.clone().contiguous())
        print(f"[cand] {name} <- {ck}")
    if a.sprint:
        m.sprint.scale.fill_(1.0)
    if a.sprint_calib:
        knots = torch.tensor([[float(x) for x in kv.split(",")] for kv in a.sprint_calib.split(";")])
        assert knots.shape == m.sprint.command_calibration.shape, knots.shape
        m.sprint.command_calibration.copy_(knots)
        print("[cand] sprint calibration", knots.tolist())
if a.force_sprint:
    m.threshold = -1.0
    m.recovery_confidence_threshold = 0.0
    print("[cand] TEST: sprint gate forced open, recovery rejection off")
if a.no_sprint:
    m.threshold = 2.0   # TEST ONLY: sprint never engages, robust drives above 7.5 m/s
    print("[cand] TEST: sprint disabled")
out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
m.save(str(out / "policy.pt")); shutil.copy(out / "policy.pt", out / "final.pt")
for f in ("deploy.yaml", "agent.yaml"):
    shutil.copy(SRC / f, out / f)
r = torch.jit.load(str(out / "policy.pt"))
r.reset(); print("[cand] loads, action", tuple(r(torch.zeros(1, 360)).shape), "threshold", r.threshold)
