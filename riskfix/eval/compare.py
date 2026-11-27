"""One line per policy from the PR #22 read-outs: python3 -I compare.py <tag> ...   (cl_runs/<tag>__{real,hard,ideal,risk};
pr27 falls back to ../pr22/runs/pr27_ffae78d__{real,hard,ideal21}). score = mean vx over the 21 cases, unsafe = 0."""
import csv, os, sys
D = os.path.dirname(os.path.abspath(__file__))


def rows(tag, su):
    for p in (f"{D}/cl_runs/{tag}__{su}/summary.csv", f"{D}/../pr22/runs/pr27_ffae78d__{'ideal21' if su == 'ideal' else su}/summary.csv"):
        if os.path.exists(p) and (tag == "pr27" or "cl_runs" in p):
            return list(csv.DictReader(open(p)))
    return []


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
