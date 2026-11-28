"""Split Stride v3's released TorchScript mixture into its 11 networks, or join them back.

  python -I policy/split_stride.py split <stride v3 policy.pt> policy/nets
  python -I policy/split_stride.py join  policy/nets <out policy.pt>

split writes nets/stride_{nominal,pose,robust,sprint,recovery}.pt, nets/stride_sprint_conf_{0,1,2}.pt and
nets/stride_grip_{0,1,2}.pt (the five actors keep heading-filter state and have reset(); the six classifiers are stateless), and checks that blocks.StrideV3 over them gives
the released mixture's actions exactly over 4,800 stateful steps. join rebuilds the mixture from those files (same
actions as the released file; the archive bytes differ).
"""
import sys
from pathlib import Path

import torch

P = Path(__file__).resolve().parent
sys.path.insert(0, str(P))
from blocks import PoseControl, StrideV3  # noqa: E402
from tree import SETTINGS  # noqa: E402


def join(nets: Path) -> torch.jit.ScriptModule:
    L = lambda n: torch.jit.load(str(nets / f"stride_{n}.pt"), map_location="cpu")
    base = PoseControl(L("nominal"), L("pose"), **SETTINGS["pose_control"])
    m = StrideV3(base, L("robust"), L("sprint"), L("recovery"), [L(f"sprint_conf_{i}") for i in range(3)],
                 [L(f"grip_{i}") for i in range(3)], **SETTINGS["stride"])
    return torch.jit.script(m.eval())


def check(a, b) -> float:
    g = torch.Generator().manual_seed(0); worst = 0.0
    for ep in range(8):
        a.reset(); b.reset()
        vx, vy, wz = 9.0 * ep / 7, (0.5 if ep % 3 == 1 else 0.0), (0.5 if ep % 4 == 2 else 0.0)
        for t in range(600):
            x = 0.05 * torch.randn(1, 360, generator=g)
            for k in range(6):
                x[0, 3 * k:3 * k + 3] = torch.tensor([vx, vy, wz]); x[0, 36 + 3 * k + 2] = -1.0
                x[0, 342 + 3 * k] = -0.05 if ep == 5 else 0.0
            if ep in (2, 6) and 300 <= t < 306: x[0, 33:36] = 2.0
            worst = max(worst, float((a(x) - b(x)).abs().max()))
    return worst


def main():
    mode, src, dst = sys.argv[1:4]
    if mode == "split":
        m = torch.jit.load(src, map_location="cpu"); out = Path(dst); out.mkdir(parents=True, exist_ok=True)
        kids = dict(m.named_children())
        parts = {"nominal": m.baseline.nominal, "pose": m.baseline.pose, "robust": m.robust, "sprint": m.sprint,
                 "recovery": dict(kids["recovery_experts"].named_children())["0"]}
        for i, (_, c) in enumerate(kids["classifiers"].named_children()):
            parts[f"sprint_conf_{i}"] = c
        for i, (_, c) in enumerate(kids["grip_classifiers"].named_children()):
            parts[f"grip_{i}"] = c
        for k, v in parts.items():
            v.save(str(out / f"stride_{k}.pt"))
        print(f"wrote {len(parts)} networks; joined vs released over 4,800 stateful steps: max diff "
              f"{check(join(out), torch.jit.load(src)):.3g}")
    else:
        join(Path(src)).save(dst)
        print("wrote", dst)


if __name__ == "__main__":
    main()
