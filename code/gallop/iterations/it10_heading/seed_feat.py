"""Seed the heading-feature input columns from the yaw-rate columns.

The actor already responds to the gyro's yaw rate (base_ang_vel z, scale
0.25). Setting each frame's feature columns to that frame's yaw-rate column
times a gain makes the policy treat the low-passed error E as gE * E extra
yaw rate and the integral I as gI * I: a PI loop on top of its own damping.
Features enter the network as SCALE * value (features.py), hence the 0.25 / SCALE.
"""
import argparse
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from iterations.it10_heading.features import SCALE_E, SCALE_I  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("dst")
ap.add_argument("--gE", type=float, default=0.0)
ap.add_argument("--gI", type=float, default=0.0)
ap.add_argument("--hist", type=int, default=6)
ap.add_argument("--add", action="store_true", help="add to the learned feature weights instead of replacing them")
a = ap.parse_args()
ck = torch.load(a.src, map_location="cpu", weights_only=False)
w = ck["actor_state_dict"]["mlp.0.weight"]
assert w.shape[1] == 372, w.shape
for h in range(a.hist):
    angz = 18 + 3 * h + 2
    base_i = w[:, 360 + 2 * h].clone() if a.add else 0.0
    base_e = w[:, 360 + 2 * h + 1].clone() if a.add else 0.0
    w[:, 360 + 2 * h] = base_i + w[:, angz] * 0.25 * a.gI / SCALE_I
    w[:, 360 + 2 * h + 1] = base_e + w[:, angz] * 0.25 * a.gE / SCALE_E
ck.pop("optimizer_state_dict", None)
torch.save(ck, a.dst)
print("seeded", a.dst, "gE", a.gE, "gI", a.gI)
