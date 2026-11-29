"""Read out G2 runs: per run, safe count, score (mean achieved vx, unsafe = 0), dash metrics; then unsafe cases.

    python3 readout.py <runs dir>
"""
import csv, sys
from pathlib import Path

f = lambda v: float(v) if v not in ("", "None", None) else float("nan")
rows = {}
for s in sorted(Path(sys.argv[1]).glob("*/summary.csv")):
    rows[s.parent.name] = list(csv.DictReader(open(s)))

print(f"{'run':28} {'safe':>6} {'score':>6} {'100m s':>7} {'2s top':>6} {'lat m':>6} {'tilt°':>6} {'calf×':>6} {'COT+':>5}")
for run, rs in rows.items():
    safe = [r["safety_pass"] == "True" for r in rs]
    score = sum(f(r["achieved_vx_mean"]) if ok else 0.0 for r, ok in zip(rs, safe)) / len(rs)
    d = next((r for r in rs if r["scenario_id"].startswith("fullstick_dash_8.5_0kg")), rs[0])
    print(f"{run:28} {sum(safe):>3}/{len(rs):<2} {score:6.2f} {f(d['finish_100m_s']):7.2f} "
          f"{f(d['max_sustained_forward_2s_mps']):6.2f} {f(d['lateral_excursion_m']):6.2f} "
          f"{max(f(r['max_tilt_deg']) for r in rs):6.1f} {max(f(r['calf_no_load_ratio_max']) for r in rs):6.2f} "
          f"{f(d['cot_positive']):5.2f}")
print("\nunsafe cases:")
for run, rs in rows.items():
    for r in rs:
        if r["safety_pass"] != "True":
            print(f"  {run:28} {r['scenario_id']:42} fell_at {r['fell_at_s'] or '-':>6} {r['failure_reasons'][:90]}")
