"""One line per package from its PR #22 read-outs in results/<tag>__{real,hard,ideal}/summary.csv:
  python3 -I compare.py <tag> ...        e.g. pr27_ffae78d rfc_s3b6
score = mean vx over the 21 cases with unsafe cases counted as 0, then safe cases; flat100m / v2s from the ideal flat dash."""
import csv
import os
import sys

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")


def rows(tag, su):
    p = f"{D}/{tag}__{su}/summary.csv"
    return list(csv.DictReader(open(p))) if os.path.exists(p) else []


def score(R):
    if not R:
        return "   -          "
    safe = [r["safety_pass"] == "True" for r in R]
    return f"{sum(float(r['achieved_vx_mean'] or 0) * s for r, s in zip(R, safe)) / len(R):4.2f} {sum(safe):2d}/{len(R)}"


for t in sys.argv[1:]:
    I = rows(t, "ideal"); flat = next((r for r in I if r["scenario_id"] == "fullstick_dash_8.5_0kg__realistic"), None)
    fails = [r["scenario_id"][13:][:22] + ":" + r["failure_reasons"][2:-2][:16] for su in ("real", "hard") for r in rows(t, su) if r["safety_pass"] != "True"]
    print(f"{t:16s} real {score(rows(t, 'real'))}  hard {score(rows(t, 'hard'))}  ideal {score(I)}  "
          f"flat100m {float(flat['finish_100m_s'] or 'nan') if flat else float('nan'):5.2f}s v2s {float(flat['max_sustained_forward_2s_mps']) if flat else 0:4.2f}  "
          f"fails {fails}")
