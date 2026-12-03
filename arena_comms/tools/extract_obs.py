"""Per case: save the policy-rate observation stream (newest 60-d frame per step, from streams/policy.csv), the true
forward speed (timeseries_policy v_x), and the payload label to analysis/obs50.npz. Run before raw CSVs are pruned.
    python -I extract_obs.py <suite_out_dir>"""
import csv, glob, json, os, sys
import numpy as np
n = 0
for c in sorted(glob.glob(os.path.join(sys.argv[1], "cases/*/"))):
    ps = os.path.join(c, "streams/policy.csv"); tp = os.path.join(c, "analysis/timeseries_policy.csv")
    if not (os.path.exists(ps) and os.path.exists(tp)):
        continue
    with open(ps) as f:
        hdr = next(csv.reader(f))
    cols = [i for i, h in enumerate(hdr) if h.startswith("obs_") or h in ("cmd_vx", "cmd_vy", "cmd_vyaw", "reset")]
    A = np.genfromtxt(ps, delimiter=",", skip_header=1, usecols=cols, dtype=np.float32)
    names = [hdr[i] for i in cols]
    T = np.genfromtxt(tp, delimiter=",", names=True)
    sc = json.load(open(os.path.join(c, "scenario.json")))
    rz = sc.get("randomization", {}).get("randomized", {}); s = sc["scenario"]
    lab = {k: float(s.get(k, rz.get(k, 0.0)) or 0.0) for k in ("payload_kg", "payload_com_x", "payload_com_y", "payload_com_z")}
    m = min(len(A), len(T))
    # physics-rate wheel speed (timeseries_sim.csv), reduced to the policy step: peak |dq| over the 4 wheels and the share of
    # (sample x wheel) above 35 rad/s in each step window (pc-a, 4 Dec: wheel-cap comparisons on the same metric as pc-b / pc-d)
    wx = {}
    ts = os.path.join(c, "analysis/timeseries_sim.csv")
    if os.path.exists(ts):
        with open(ts) as f:
            sh = next(csv.reader(f))
        wc = [sh.index(f"dq_{l}_wheel_joint") for l in ("FL", "FR", "RL", "RR") if f"dq_{l}_wheel_joint" in sh]
        if len(wc) == 4:
            Wd = np.abs(np.genfromtxt(ts, delimiter=",", skip_header=1, usecols=[0] + wc, dtype=np.float64))
            ts_t, wd = Wd[:, 0], Wd[:, 1:]
            edges = np.searchsorted(ts_t, T["t"][:m].astype(np.float64), side="right")
            starts = np.r_[0, edges[:-1]]
            wmax = np.zeros(m, np.float32); wfrac = np.zeros(m, np.float32)
            for i, (a, b) in enumerate(zip(starts, edges)):
                if b > a:
                    seg = wd[a:b]; wmax[i] = seg.max(); wfrac[i] = (seg > 35.0).mean()
            wx = dict(wheel_max=wmax, wheel_frac35=wfrac, wheel_peak_run=np.float32(wd.max()), wheel_frac35_run=np.float32((wd > 35.0).mean()))
    np.savez_compressed(os.path.join(c, "analysis/obs50.npz"), obs=A[:m], names=np.array(names), vx=T["v_x"][:m].astype(np.float32), **wx,
                        t=T["t"][:m].astype(np.float32), scenario=sc["scenario_id"], label=json.dumps(lab),
                        fell=os.path.exists(os.path.join(c, "analysis/mission_events.jsonl")))
    n += 1
print(f"extract_obs: {n} cases")
