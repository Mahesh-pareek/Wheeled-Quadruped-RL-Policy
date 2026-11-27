"""Put retrained Stride actors into a PR #17-style package (PR #27's hwf_v1: CommandRamp > InputClip > router).
usage: swap.py <src_pkg> <out_pkg> [--sprint model_N.pt] [--baseline model_N.pt]
--sprint replaces fast.m.sprint.expert (as swap_sprint.py), --baseline replaces fast.m.baseline.nominal (the actor that
drives requests between ~0.65 m/s and the sprint hand-off at 6-7 m/s). Everything else (gates, ramp, clip) is kept."""
import argparse
import shutil
from pathlib import Path

import torch


def traction(m):
    while not hasattr(m, "fast"):
        m = m.inner if hasattr(m, "inner") else m.m
    return m.fast.m


def put(core, ckpt):
    sd = torch.load(ckpt, map_location="cpu", weights_only=False)["actor_state_dict"]
    params = dict(core.named_parameters())
    with torch.no_grad():
        for i in (0, 2, 4, 6):
            for t in ("weight", "bias"):
                params[f"{i}.{t}"].copy_(sd[f"mlp.{i}.{t}"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("src", type=Path); p.add_argument("out", type=Path)
    p.add_argument("--sprint"); p.add_argument("--baseline")
    a = p.parse_args()
    m = torch.jit.load(str(a.src / "policy.pt"))
    t = traction(m)
    if a.sprint:
        put(t.sprint.expert.core.core, a.sprint)
    if a.baseline:
        put(t.baseline.nominal.core.core, a.baseline)
    a.out.mkdir(parents=True, exist_ok=False)
    torch.jit.save(m, str(a.out / "policy.pt"))
    for f in ("deploy.yaml", "agent.yaml"):
        if (a.src / f).exists():
            shutil.copy(a.src / f, a.out / f)
    print("ok", a.out)
