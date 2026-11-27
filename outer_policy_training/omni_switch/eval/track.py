"""Commanded vs achieved vx/vy/wz per case, steady window (after 2.5 s, or 5 s for turn-at-speed), from a backtester run."""
import csv, sys, glob
for O in sys.argv[1:]:
    print("==", O.split("/")[-1])
    for s, d in zip(csv.DictReader(open(O + "/summary.csv")), sorted(glob.glob(O + "/cases/*"))):
        R = list(csv.DictReader(open(d + "/analysis/timeseries_policy.csv")))
        t0 = 5.0 if "yaw_at" in s["scenario_id"] else 2.5
        w = [r for r in R if t0 <= float(r["t"]) < 7.0]; m = lambda k: sum(float(r[k]) for r in w) / max(len(w), 1)
        print(f"{s['scenario_id']:18s} safe {s['safety_pass'][0]} tilt {float(s['max_tilt_deg'] or 0):5.1f} | cmd {m('cmd_vx'):+.2f} {m('cmd_vy'):+.2f} {m('cmd_wz'):+.2f} | got {m('v_x'):+.2f} {m('v_y'):+.2f} {m('w_z'):+.2f} {s['failure_reasons'][:30]}")
