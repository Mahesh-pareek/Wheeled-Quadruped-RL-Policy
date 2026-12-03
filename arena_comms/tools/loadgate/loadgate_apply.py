"""Apply load-gate detector v1 (loadgate_v1.json) to extracted runs and report per-run first-flag times.

Usage: python loadgate_apply.py <results_dir>/LG_loadgate [stride] [min_t_s] [settle_steps] [threshold_add]
Evaluates the 100-step window at every `stride` steps (default 1, as a per-step controller would) while the command
has been constant and >= 4 m/s over the whole window; latches at the first window whose score exceeds the threshold.
Runs are grouped by payload (kg) and base command; group B are unloaded disturbance runs (false-flag check).
"""
import glob, json, os, sys, numpy as np
spec = json.load(open(os.environ.get("LOADGATE_SPEC", os.path.join(os.path.dirname(os.path.abspath(__file__)), "loadgate_v1.json"))))
FEATS = list(spec["weights"].keys())[:-1] if "bias" in spec["weights"] else list(spec["weights"].keys())
CMDS = np.array(spec["cmd_table"]); base = np.array([spec["base"][f] for f in FEATS]).T; sd = np.array([spec["sd"][f] for f in FEATS]).T
w = np.array([spec["weights"][f] for f in FEATS]); bias = spec["weights"].get("bias", spec.get("bias", 0.0)); thr = spec["threshold"]; Wn = spec["window_steps"]
TH, CA, WH, CV = [26, 30, 34, 38], [11, 15, 19, 23], [28, 32, 36, 40], [27, 31, 35, 39]
def feats(o):
    th = o[:, TH] * 20; ca = o[:, CA]; wh = o[:, WH] * 20; cv = o[:, CV] * 20
    return np.array([(th > 0).mean(), ca.mean(), (ca > 0).mean(), wh.std(axis=0).mean(), np.sqrt((th ** 2).mean()),
                     np.sqrt((cv ** 2).mean()), o[:, 6].mean(), np.sqrt(((o[:, 4] * 4) ** 2).mean())])
def score(f, c):
    b = np.array([np.interp(c, CMDS, base[:, j]) for j in range(len(FEATS))]); s = np.array([np.interp(c, CMDS, sd[:, j]) for j in range(len(FEATS))])
    return float(((f - b) / s) @ w + bias)
d = sys.argv[1]; stride = int(sys.argv[2]) if len(sys.argv) > 2 else 1; min_t = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0; settle = int(sys.argv[4]) if len(sys.argv) > 4 else 0; thr += float(sys.argv[5]) if len(sys.argv) > 5 else 0.0
R = []
for f in sorted(glob.glob(f"{d}/cases/*/analysis/obs50.npz")):
    z = np.load(f); names = list(z["names"]); o = z["obs"][:, [names.index(f"obs_{i}") for i in range(60)]]
    cmd = z["obs"][:, names.index("cmd_vx")]; t = z["t"]; sid = str(z["scenario"]); L = json.loads(str(z["label"]))
    first = None; smax = -1e9
    for e in range(Wn, len(o), stride):
        c = cmd[max(0, e - Wn - settle):e]
        if t[e] < min_t or e - Wn - settle < 0 or c.max() - c.min() > 1e-6 or c[0] < 3.99: continue
        s = score(feats(o[e - Wn:e]), c[0]); smax = max(smax, s)
        if s > thr: first = float(t[e]); break
    os.environ.get("LG_DUMP") and print("RUN", os.path.basename(os.path.dirname(os.path.dirname(f))), first, round(smax - thr, 2))
    R.append(dict(sid=sid, grp="B" if sid.startswith("B_") else "A", kg=L["payload_kg"], cmd=L.get("cmd_vx", float(cmd[0])), first=first, margin=smax - thr))
print(f"runs {len(R)}  threshold {thr}  stride {stride}  min_t {min_t}  settle {settle} steps")
neg = [r for r in R if r["kg"] == 0]; fp = [r for r in neg if r["first"] is not None]
print(f"unloaded runs ever flagged: {len(fp)}/{len(neg)} {sorted(r['sid'] for r in fp)}")
print(f"closest unloaded margin: {max(r['margin'] for r in neg):+.2f}")
for k in sorted(set(r["kg"] for r in R if r["kg"] > 0)):
    rs = [r for r in R if r["kg"] == k]; fl = [r["first"] for r in rs if r["first"] is not None]
    print(f"{k} kg: flagged {len(fl)}/{len(rs)}  first flag t median {np.median(fl) if fl else float('nan'):.1f}s p90 {np.percentile(fl, 90) if fl else float('nan'):.1f}s")
    for c in sorted(set(r["cmd"] for r in rs)):
        rc = [r for r in rs if r["cmd"] == c]; print(f"   cmd {c}: {sum(r['first'] is not None for r in rc)}/{len(rc)}")
