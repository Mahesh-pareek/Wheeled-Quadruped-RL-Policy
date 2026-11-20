"""Closest same-side front-to-rear wheel distance per dash (wheels touch below 17.2 cm: radius 0.086 m).

Forward kinematics on the logged joint angles: wheel_x = hip_x - 0.25 sin(thigh) - 0.22088 sin(thigh + calf),
hips at +-0.2235 m (dhav1w.xml). Ignores the small sideways hip angle, so values are good to about +-5 mm.

Usage: python3 -I wheel_clearance.py LABEL=<folder> [LABEL=<folder> ...]
  each folder is searched recursively for streams/policy.csv (one per dash), e.g.
  IDH=analysis/rmaid/diagnose/team_more_seeds/IDH  IDH_ng2=analysis/rmaid/diagnose/team_newgate/IDH_ng2
"""
import csv
import math
import statistics as st
import sys
from pathlib import Path


def wx(hx, thigh, calf):
    return hx - 0.25 * math.sin(thigh) - 0.22088 * math.sin(thigh + calf)


for arg in sys.argv[1:]:
    label, folder = arg.split("=", 1)
    closest = []
    for f in sorted(Path(folder).rglob("streams/policy.csv")):
        gap = 9.0
        with f.open() as stream:
            for r in csv.DictReader(stream):
                q = [float(r[f"q_{j}"]) for j in range(16)]
                left = wx(.2235, q[1], q[2]) - wx(-.2235, q[9], q[10])
                right = wx(.2235, q[5], q[6]) - wx(-.2235, q[13], q[14])
                gap = min(gap, left, right)
        closest.append(gap)
    if closest:
        print(f"{label:10s} dashes {len(closest):3d}  median {100 * st.median(closest):.1f} cm  "
              f"worst {100 * min(closest):.1f} cm  below 17.2 cm: {sum(c < .172 for c in closest)}")
    else:
        print(f"{label:10s} no streams/policy.csv found under {folder}")
