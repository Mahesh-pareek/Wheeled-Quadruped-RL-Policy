"""Split a final.pt of this layout (CommandRamp > InputClip > router > StrideRetry > Stride v3) into nets/.

  python -I policy/split.py submission/final.pt policy/nets

Writes slow.pt and the 11 Stride v3 networks (stride_{nominal,pose,robust,sprint,recovery}.pt,
stride_sprint_conf_{0,1,2}.pt, stride_grip_{0,1,2}.pt), debug members removed. Then `build.py --check` shows the rebuild acts the same.
"""
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import strip  # noqa: E402


def main():
    m = torch.jit.load(sys.argv[1], map_location="cpu"); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    router = m.inner.m
    t = router.fast.m
    kids = dict(t.named_children())
    parts = {"slow": router.slow, "stride_nominal": t.baseline.nominal, "stride_pose": t.baseline.pose,
             "stride_robust": t.robust, "stride_sprint": t.sprint,
             "stride_recovery": dict(kids["recovery_experts"].named_children())["0"]}
    assert len(dict(kids["recovery_experts"].named_children())) == 1
    for i, (_, c) in enumerate(kids["classifiers"].named_children()):
        parts[f"stride_sprint_conf_{i}"] = c
    for i, (_, c) in enumerate(kids["grip_classifiers"].named_children()):
        parts[f"stride_grip_{i}"] = c
    for k, v in parts.items():
        v.save(str(out / f"{k}_debug.pt")); strip(out / f"{k}_debug.pt", out / f"{k}.pt"); (out / f"{k}_debug.pt").unlink()
    print(f"wrote {len(parts)} networks to {out}")


if __name__ == "__main__":
    main()
