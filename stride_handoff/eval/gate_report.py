"""Compare stability-gate runs: python gate_report.py <label=out_dir> ... [--cases]

Per policy: safe count, failures (case, reason, time), near-falls (tilt >= 45 deg),
mean / p90 max tilt, peak angular rate, yaw-rate RMSE on yaw maneuvers, calf no-load
ratio, and the 100 m dash times (speed parity). Then breakdowns by terrain, maneuver
and speed (mean max tilt; falls). --cases prints the per-case tilt table side by side.
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

args = [a for a in sys.argv[1:] if not a.startswith("--")]
runs = {}
for a in args:
    label, _, d = a.partition("=")
    d = Path(d or label)
    rows = {}
    for row in csv.DictReader(open(d / "summary.csv")):
        case = next((d / "cases").glob(row["case_id"]))
        mi = json.load(open(case / "analysis" / "mission_metrics.json"))
        name = row["scenario_id"].split("_gate_")[-1]
        parts = name.split("_")
        rows[name] = {
            "terrain": parts[0], "maneuver": "_".join(parts[1:-2]) if "dash100" not in name else "dash100",
            "speed": parts[-2] if "dash100" not in name else "7", "safe": mi["safety_pass"],
            "fail": ",".join(mi.get("failure_reasons") or []), "t_fail": mi.get("first_failure_s"),
            "tilt": mi.get("max_tilt_deg") or 0.0, "rate": mi.get("max_angular_rate_radps") or 0.0,
            "yaw_rmse": mi.get("yaw_rmse_radps") or 0.0, "calf": mi.get("calf_no_load_ratio_max") or 0.0,
            "vx": mi.get("mean_vx_body_mps") or 0.0, "t100": mi.get("finish_100m_s"),
            "lat": mi.get("lateral_excursion_m") or 0.0, "jl": mi.get("joint_limit_violation_max_rad") or 0.0,
        }
    runs[label or d.name] = rows

labels = list(runs)
common = sorted(set.intersection(*(set(r) for r in runs.values())))
print(f"{len(common)} common cases\n")
hdr = f"{'metric':34}" + "".join(f"{l[:14]:>15}" for l in labels)
print(hdr)


def line(name, fn, fmt="{:.2f}"):
    vals = []
    for l in labels:
        try:
            v = fn([runs[l][c] for c in common])
            vals.append(fmt.format(v) if v is not None else "-")
        except (ValueError, ZeroDivisionError):
            vals.append("-")
    print(f"{name:34}" + "".join(f"{v:>15}" for v in vals))


yawm = ("slalom", "s_turn", "slalom_push")
line("safe / cases", lambda R: f"{sum(r['safe'] for r in R)}/{len(R)}", "{}")
line("near-falls (tilt >= 45 deg, safe)", lambda R: sum(r["safe"] and r["tilt"] >= 45 for r in R), "{}")
line("tilt mean / deg", lambda R: np.mean([r["tilt"] for r in R]))
line("tilt p90 / deg", lambda R: np.percentile([r["tilt"] for r in R], 90))
line("peak ang. rate p90 / rad/s", lambda R: np.percentile([r["rate"] for r in R], 90))
line("yaw RMSE on yaw maneuvers", lambda R: np.mean([r["yaw_rmse"] for r in R if r["maneuver"] in yawm]), "{:.3f}")
line("lateral excursion mean / m", lambda R: np.mean([r["lat"] for r in R if r["maneuver"] != "dash100"]))
line("calf ratio p90", lambda R: np.percentile([r["calf"] for r in R], 90), "{:.3f}")
line("calf ratio max", lambda R: max(r["calf"] for r in R), "{:.3f}")
line("joint-limit violation max / rad", lambda R: max(r["jl"] for r in R), "{:.3f}")
line("mean vx, straight cases", lambda R: np.mean([r["vx"] for r in R if r["maneuver"] == "straight"]))
for c in [c for c in common if "dash100" in c]:
    t = [runs[l][c]["t100"] for l in labels]
    print(f"{'t100 ' + c.replace('_dash100', ''):34}" + "".join(f"{(f'{v:.2f}' if v else 'DNF'):>15}" for v in t))

print()
for key in ("terrain", "maneuver", "speed"):
    groups = sorted({runs[labels[0]][c][key] for c in common})
    print(f"by {key}: mean max tilt (falls)")
    for g in groups:
        cs = [c for c in common if runs[labels[0]][c][key] == g]
        cells = []
        for l in labels:
            R = [runs[l][c] for c in cs]
            nf = sum(not r["safe"] for r in R)
            cells.append(f"{np.mean([r['tilt'] for r in R]):5.1f}" + (f" ({nf})" if nf else "    "))
        print(f"  {g:32}" + "".join(f"{x:>15}" for x in cells))
    print()

print("failures:")
for l in labels:
    for c in common:
        r = runs[l][c]
        if not r["safe"]:
            print(f"  {l:14} {c:40} {r['fail']} @ {r['t_fail']}")
print("\nnear-falls (tilt >= 45, safe):")
for l in labels:
    for c in common:
        r = runs[l][c]
        if r["safe"] and r["tilt"] >= 45:
            print(f"  {l:14} {c:40} tilt {r['tilt']:.1f}")
if "--cases" in sys.argv:
    print(f"\n{'case':42}" + "".join(f"{l[:14]:>15}" for l in labels))
    for c in common:
        print(f"{c:42}" + "".join(f"{('X ' if not runs[l][c]['safe'] else '') + format(runs[l][c]['tilt'], '.1f'):>15}" for l in labels))
