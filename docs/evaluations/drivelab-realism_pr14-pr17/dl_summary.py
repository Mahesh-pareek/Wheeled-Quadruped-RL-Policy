"""Markdown tables from dl_runs/<tag>/<label>/<run>/metrics.json. usage: dl_summary.py <dl_runs dir>"""
import glob, json, sys
from pathlib import Path

root = Path(sys.argv[1])
ORDER = ["flat_ideal", "flat_realistic", "flat_delay5", "flat_delay10", "flat_delay20", "flat_imu1", "flat_imu03",
         "flat_gbias01", "flat_gbias03", "flat_coast", "flat_osclamp", "flat_tclamp", "flat_implicit",
         "field_ideal", "field_realistic", "flat5kg_ideal", "flat5kg_realistic", "push250_ideal", "push250_realistic"]
f = lambda x, n=2: "–" if x is None else f"{x:.{n}f}"
for tag in sorted(p.name for p in root.iterdir() if p.is_dir()):
    print(f"\n#### {tag}\n| run | end | 100 m [s] | V_max | V_avg | lateral [m] | heading [°] | max tilt [°] | min ε_self [mm] | calf ω / no-load | calf past stop [rad] |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for label in ORDER:
        ms = glob.glob(str(root / tag / label / "*" / "metrics.json"))
        if not ms:
            continue
        r = json.load(open(ms[0])); s, m = r["summary"], r["meta"]
        calf = [v for k, v in s["joints"].items() if "calf" in k]
        eps = s.get("epsilon", {}).get("min_eps_self_m")
        past = min(c["min_margin_to_hard_stop_rad"] for c in calf)
        end = m["end_reason"].replace("fall (tilt >= 70 deg)", "**fall**")
        print(f"| {label} | {end} | {f(s['time_to_finish_s'])} | {f(s['v_max_mps'])} | {f(s['v_avg_mps'])} | "
              f"{f(s['drift']['lateral_at_end_m'], 1)} | {f(s['drift']['heading_change_deg'], 1)} | "
              f"{f(s['stability']['max_tilt_deg'], 0)} | {f(None if eps is None else 1000 * eps, 0)} | "
              f"{f(max(c['omega_max_frac_of_no_load'] for c in calf))} | {f(-past if past < 0 else 0.0, 3)} |")
